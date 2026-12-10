/**
 * Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
 *
 * qcos is licensed under Mulan PSL v2.
 * You can use this software according to the terms and conditions
 * of the Mulan PSL v2.
 * You may obtain a copy of Mulan PSL v2 at:
 *         http://license.coscl.org.cn/MulanPSL2
 * THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
 *     WITHOUT WARRANTIES OF ANY KIND,
 * EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
 * MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
 * See the Mulan PSL v2 for more details.
 */

const DEFAULT_OPENAI_URL = 'https://api.openai.com/v1'
const DEFAULT_ANTHROPIC_URL = 'https://api.anthropic.com'
const ANTHROPIC_REASONING_BUDGETS = {
  low: 1024,
  medium: 2048,
  high: 4096
}

function normalizeReasoningEffort(value) {
  return ['low', 'medium', 'high'].includes(value) ? value : ''
}

function normalizeBaseUrl(value) {
  return (value || '').trim().replace(/\/+$/, '')
}

function getEndpoint(provider, baseUrl) {
  const normalized = normalizeBaseUrl(baseUrl)
  if (provider === 'anthropic') {
    const base = normalized || DEFAULT_ANTHROPIC_URL
    if (base.endsWith('/messages')) return base
    if (base.endsWith('/v1')) return `${base}/messages`
    return `${base}/v1/messages`
  }
  const base = normalized || DEFAULT_OPENAI_URL
  return base.endsWith('/chat/completions')
    ? base
    : `${base}/chat/completions`
}

function toDataUrl(attachment) {
  if (attachment.data?.startsWith('data:')) return attachment.data
  const mediaType = attachment.media_type || 'image/png'
  return `data:${mediaType};base64,${attachment.data || ''}`
}

function buildUserContent(message, attachments, provider) {
  if (!attachments?.length) return message
  const content = []
  if (message) {
    content.push({ type: 'text', text: message })
  }
  for (const attachment of attachments) {
    if (provider === 'anthropic') {
      content.push({
        type: 'image',
        source: {
          type: 'base64',
          media_type: attachment.media_type || 'image/png',
          data: attachment.data || ''
        }
      })
    } else {
      content.push({
        type: 'image_url',
        image_url: { url: toDataUrl(attachment) }
      })
    }
  }
  return content
}

function requiresQcosJobExecution(message) {
  const text = message || ''
  const hasAction = /提交|执行|运行|submit|execute|run/i.test(text)
  const hasTarget = /作业|线路|电路|qasm|job|circuit|quantum/i.test(text)
  const isExcluded = /不要提交|不提交|无需提交|不用提交|不要执行|不执行|不要运行|如何提交|怎么提交|提交步骤|提交方法|do not submit|don't submit|how to submit/i.test(text)
  return hasAction && hasTarget && !isExcluded
}

function buildMessages(provider, history, message, attachments) {
  const messages = []
  for (const item of history || []) {
    if (!['user', 'assistant'].includes(item.role)) continue
    if (item.role === 'assistant') {
      if (item.content) {
        messages.push({ role: 'assistant', content: item.content })
      }
      continue
    }
    const content = buildUserContent(
      item.content || '',
      item.attachments || [],
      provider
    )
    if (item.content || item.attachments?.length) {
      messages.push({ role: 'user', content })
    }
  }
  messages.push({
    role: 'user',
    content: buildUserContent(message, attachments, provider)
  })
  return messages
}

function mapOpenAIUsage(usage) {
  if (!usage) return null
  return {
    input_tokens: usage.prompt_tokens || 0,
    output_tokens: usage.completion_tokens || 0,
    total_tokens: usage.total_tokens || 0,
    context_tokens: (usage.prompt_tokens || 0) + (usage.completion_tokens || 0)
  }
}

function readOpenAIContent(data) {
  const delta = data.choices?.[0]?.delta || {}
  const content = typeof delta.content === 'string'
    ? delta.content
    : (delta.content || []).map(part => part.text || '').join('')
  return {
    content,
    thinking: delta.reasoning_content || delta.reasoning || ''
  }
}

async function readErrorDetail(response) {
  try {
    const text = await response.text()
    if (!text) return ''
    try {
      const data = JSON.parse(text)
      return data.error?.message || data.error || data.message ||
        data.detail || text.slice(0, 500)
    } catch {
      return text.slice(0, 500)
    }
  } catch {
    return ''
  }
}

async function fetchDirect({ url, headers, body, signal }) {
  let response
  try {
    response = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(body),
      signal
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error(
      '浏览器无法直连模型服务，请检查服务地址、跨域(CORS)配置及HTTPS混合内容限制'
    )
  }
  if (!response.ok) {
    const detail = await readErrorDetail(response)
    throw new Error(
      detail || `模型服务返回 HTTP ${response.status}: ${response.statusText}`
    )
  }
  return response
}

async function readEventStream(response, onEvent) {
  if (!response.body) throw new Error('模型服务未返回可读取的响应流')
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  const processBuffer = () => {
    const normalized = buffer.replace(/\r\n/g, '\n')
    const events = normalized.split('\n\n')
    buffer = events.pop() || ''
    for (const rawEvent of events) {
      const lines = rawEvent.split('\n')
      let eventType = ''
      const dataLines = []
      for (const line of lines) {
        if (line.startsWith('event:')) {
          eventType = line.slice(6).trim()
        } else if (line.startsWith('data:')) {
          dataLines.push(line.slice(5).trimStart())
        }
      }
      if (dataLines.length) {
        onEvent({ event: eventType, data: dataLines.join('\n') })
      }
    }
  }

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    processBuffer()
  }
  buffer += decoder.decode()
  if (buffer.trim()) {
    buffer += '\n\n'
    processBuffer()
  }
}

function isEventStream(response) {
  return response.headers.get('content-type')?.includes('text/event-stream')
}

async function consumeOpenAI(response, callbacks) {
  let usage = null
  if (!isEventStream(response)) {
    const data = await response.json()
    const message = data.choices?.[0]?.message || {}
    if (message.reasoning_content || message.reasoning) {
      callbacks.onThinking?.(
        message.reasoning_content || message.reasoning
      )
    }
    const content = typeof message.content === 'string'
      ? message.content
      : (message.content || []).map(part => part.text || '').join('')
    if (content) callbacks.onChunk?.(content)
    callbacks.onDone?.(undefined, mapOpenAIUsage(data.usage))
    return
  }

  await readEventStream(response, ({ data: rawData }) => {
    if (rawData === '[DONE]') return
    const data = JSON.parse(rawData)
    if (data.error) {
      throw new Error(data.error.message || data.error || '模型服务流式响应错误')
    }
    const { content, thinking } = readOpenAIContent(data)
    if (thinking) callbacks.onThinking?.(thinking)
    if (content) callbacks.onChunk?.(content)
    if (data.usage) usage = data.usage
  })
  callbacks.onDone?.(undefined, mapOpenAIUsage(usage))
}

async function consumeAnthropic(response, callbacks) {
  let inputTokens = 0
  let outputTokens = 0
  let hasUsage = false

  if (!isEventStream(response)) {
    const data = await response.json()
    for (const block of data.content || []) {
      if (block.type === 'text' && block.text) {
        callbacks.onChunk?.(block.text)
      } else if (block.type === 'thinking' && block.thinking) {
        callbacks.onThinking?.(block.thinking)
      }
    }
    const usage = data.usage
      ? {
        input_tokens: data.usage.input_tokens || 0,
        output_tokens: data.usage.output_tokens || 0,
        total_tokens:
          (data.usage.input_tokens || 0) + (data.usage.output_tokens || 0),
        context_tokens:
          (data.usage.input_tokens || 0) + (data.usage.output_tokens || 0)
      }
      : null
    callbacks.onDone?.(undefined, usage)
    return
  }

  await readEventStream(response, ({ event, data: rawData }) => {
    const data = JSON.parse(rawData)
    const eventType = event || data.type
    if (eventType === 'error' || data.type === 'error') {
      throw new Error(data.error?.message || 'Anthropic流式响应错误')
    }
    if (eventType === 'message_start') {
      inputTokens = data.message?.usage?.input_tokens || 0
      hasUsage = true
    } else if (eventType === 'content_block_delta') {
      if (data.delta?.type === 'text_delta' && data.delta.text) {
        callbacks.onChunk?.(data.delta.text)
      } else if (data.delta?.type === 'thinking_delta') {
        callbacks.onThinking?.(data.delta.thinking || '')
      }
    } else if (eventType === 'message_delta') {
      outputTokens = data.usage?.output_tokens || outputTokens
      hasUsage = true
    }
  })
  const usage = hasUsage
    ? {
      input_tokens: inputTokens,
      output_tokens: outputTokens,
      total_tokens: inputTokens + outputTokens,
      context_tokens: inputTokens + outputTokens
    }
    : null
  callbacks.onDone?.(undefined, usage)
}

/**
 * Stream a custom model directly from the browser.
 *
 * No QCOS URL, token, session API or backend proxy is used here. The
 * configured provider receives the request directly from the browser.
 */
export async function streamCustomChat({
  customModel,
  history = [],
  message,
  attachments = [],
  signal,
  onChunk,
  onThinking,
  onDone,
  onError
}) {
  const callbacks = { onChunk, onThinking, onDone }
  try {
    if (requiresQcosJobExecution(message)) {
      throw new Error(
        '自定义模型使用浏览器直连，不具备 QCOS MCP 工具，无法真实提交或执行作业。' +
        '请切换到内置视觉模型后重试；也可以先仅要求解析 QASM，不要要求提交。'
      )
    }
    if (!customModel?.provider || !customModel.model) {
      throw new Error('自定义模型配置不完整')
    }
    const provider = customModel.provider
    if (!['openai_compatible', 'openai', 'anthropic'].includes(provider)) {
      throw new Error(`不支持的自定义模型提供商：${provider}`)
    }
    const reasoningEffort = normalizeReasoningEffort(
      customModel.reasoning_effort
    )
    const thinkingBudget = ANTHROPIC_REASONING_BUDGETS[reasoningEffort]
    const messages = buildMessages(
      provider,
      history,
      message,
      attachments
    )
    const url = getEndpoint(provider, customModel.base_url)

    if (provider === 'anthropic') {
      const response = await fetchDirect({
        url,
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': customModel.api_key || '',
          'anthropic-version': '2023-06-01',
          'anthropic-dangerous-direct-browser-access': 'true'
        },
        body: {
          model: customModel.model,
          max_tokens: thinkingBudget
            ? Math.max(4096, thinkingBudget + 1024)
            : 4096,
          messages,
          stream: true,
          ...(thinkingBudget
            ? {
              thinking: { type: 'enabled', budget_tokens: thinkingBudget }
            }
            : {})
        },
        signal
      })
      await consumeAnthropic(response, callbacks)
      return
    }

    const headers = { 'Content-Type': 'application/json' }
    if (customModel.api_key) {
      headers.Authorization = `Bearer ${customModel.api_key}`
    }
    const response = await fetchDirect({
      url,
      headers,
      body: {
        model: customModel.model,
        messages,
        stream: true,
        ...(reasoningEffort ? { reasoning_effort: reasoningEffort } : {})
      },
      signal
    })
    await consumeOpenAI(response, callbacks)
  } catch (error) {
    if (error.name !== 'AbortError') onError?.(error)
  }
}
