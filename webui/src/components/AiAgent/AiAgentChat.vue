<!--
  Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.

  qcos is licensed under Mulan PSL v2.
  You can use this software according to the terms and conditions
  of the Mulan PSL v2.
  You may obtain a copy of Mulan PSL v2 at:
          http://license.coscl.org.cn/MulanPSL2
  THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
      WITHOUT WARRANTIES OF ANY KIND,
  EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
  MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
  See the Mulan PSL v2 for more details.
-->

<template>
  <div
    ref="chatRootRef"
    class="ai-agent-chat"
    @dragenter="onDragEnter"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
    @copy.capture="onShadowCopy"
  >
    <!-- Drag-over overlay: visible while a file is being dragged
         over the chat area. -->
    <div v-if="isDragOver" class="ai-agent-drag-overlay">
      <div class="drag-overlay-content">
        <ImageIcon size="32" />
        <span>松开以添加图片到当前消息</span>
      </div>
    </div>
    <!-- Main column: messages + input. -->
    <div class="ai-agent-main">
    <!-- Messages area: TDesign Chat list. Renders bubbles, avatars,
         streaming skeleton, and reasoning UI out of the box. We feed
         it a derived `chatData` array mapped from the aiAgent store. -->
    <div class="ai-agent-messages">
      <!-- Floating edge toggle for the session-history panel. Lives
           INSIDE .ai-agent-messages so `top:50%` tracks the messages
           area (not the full panel including the input below), which
           matches how the global sidebar toggle centers itself. -->
      <t-tooltip
        :content="showSessionList ? '收起会话历史' : '展开会话历史'"
        placement="right"
      >
        <button
          type="button"
          class="ai-agent-edge-toggle"
          :class="{ 'is-open': showSessionList }"
          :aria-label="showSessionList ? '收起会话历史' : '展开会话历史'"
          @click="onToggleSessionList"
        >
          <ChevronLeftIcon v-if="showSessionList" />
          <ChevronRightIcon v-else />
        </button>
      </t-tooltip>
      <div v-if="chatData.length === 0" class="ai-agent-empty">
        <t-empty description="开始对话吧">
          <template #image>
            <AiAgentAnimatedAvatar state="idle" :size="96" />
          </template>
        </t-empty>
      </div>
      <!-- Let <t-chat-list> render bubbles itself. We feed it typed
           content blocks (markdown / text / image), so no #content
           slot is needed - TDesign picks the right renderer per block.
           Pending is disabled because it replaces the whole bubble with
           a skeleton; chatData supplies the waiting text beside the
           avatar instead. -->
      <t-chat-list
        v-else
        ref="chatListRef"
        :data="chatData"
        :text-loading="false"
        :clear-history="false"
        animation="skeleton"
        layout="both"
      >
        <template #avatar="{ item, index }">
          <AiAgentAnimatedAvatar
            v-if="item.role === 'assistant'"
            :state="getAssistantAvatarState(item, index)"
          />
          <img
            v-else
            :src="item.avatar"
            class="ai-agent-user-avatar"
            alt="我的头像"
          >
        </template>
        <template #name="{ item }">
          <span v-if="item.role === 'assistant'" class="assistant-message-name">
            量子AI智能体
            <span
              class="assistant-message-model"
              style="margin-left: 2px; font-size: 0.85em; font-weight: 400; opacity: 0.72"
            >({{ getMessageModelName(item) }})</span>
          </span>
          <span v-else>{{ item.name }}</span>
        </template>
        <!-- Per-message action bar (Cherry Studio style):
             copy / retry (assistant only) / delete + token usage.
             Subtle grey icons that highlight on hover. -->
        <template #actions="{ item }">
          <details
            v-if="item.role === 'assistant' && item._raw?.toolCalls?.length"
            class="mcp-tool-trace"
            @click.stop
          >
            <summary class="mcp-tool-trace-summary">
              <span>MCP 工具调用</span>
              <t-tag size="small" variant="light">
                {{ item._raw.toolCalls.length }} 次
              </t-tag>
            </summary>
            <div class="mcp-tool-list">
              <details
                v-for="call in item._raw.toolCalls"
                :key="call.id"
                class="mcp-tool-item"
                :class="`is-${call.status}`"
                :open="call.status === 'running'"
              >
                <summary class="mcp-tool-summary">
                  <span class="mcp-tool-status-dot" :class="`is-${call.status}`" />
                  <code class="mcp-tool-name">{{ call.tool }}</code>
                  <t-tag
                    size="small"
                    variant="light"
                    :theme="toolStatusTheme(call.status)"
                  >
                    {{ toolStatusText(call.status) }}
                  </t-tag>
                  <span class="mcp-tool-duration">
                    {{ formatToolDuration(call) }}
                  </span>
                </summary>
                <div class="mcp-tool-details">
                  <div class="mcp-tool-call-id">调用 ID：{{ call.id }}</div>
                  <div class="mcp-tool-section-title">调用参数</div>
                  <pre class="mcp-tool-payload">{{ formatToolPayload(call.args) }}</pre>
                  <template v-if="call.result !== null && call.result !== undefined">
                    <div class="mcp-tool-section-title">返回结果</div>
                    <pre class="mcp-tool-payload">{{ formatToolPayload(call.result) }}</pre>
                  </template>
                  <div v-else-if="call.error" class="mcp-tool-error">
                    {{ call.error }}
                  </div>
                </div>
              </details>
            </div>
          </details>
          <!-- Two-container layout: left = icon buttons, right =
               duration + token chip. The outer flex uses
               justify-content: space-between so the right block is
               pinned to the far edge regardless of the icon count. -->
          <div
            v-if="!(waitingForResponse && item._raw?.thinking)"
            class="message-actions"
            :class="`is-${item.role}`"
          >
            <div class="message-actions-left">
              <t-tooltip content="复制" placement="top">
                <t-button
                  size="small"
                  variant="text"
                  shape="square"
                  class="action-btn"
                  @click="onCopyMessage(item)"
                >
                  <template #icon><CopyIcon /></template>
                </t-button>
              </t-tooltip>
              <t-tooltip v-if="item.role === 'assistant'" content="重新生成" placement="top">
                <t-button
                  size="small"
                  variant="text"
                  shape="square"
                  class="action-btn"
                  :disabled="streaming || historyMutating"
                  @click="onRetryMessage(item)"
                >
                  <template #icon><RefreshIcon /></template>
                </t-button>
              </t-tooltip>
              <t-tooltip v-if="item.role === 'user'" content="修改问题" placement="top">
                <t-button
                  size="small"
                  variant="text"
                  shape="square"
                  class="action-btn"
                  :disabled="streaming || historyMutating"
                  @click="onEditMessage(item)"
                >
                  <template #icon><EditIcon /></template>
                </t-button>
              </t-tooltip>
              <t-tooltip content="删除" placement="top">
                <t-button
                  size="small"
                  variant="text"
                  shape="square"
                  class="action-btn action-btn-danger"
                  :disabled="streaming || historyMutating"
                  @click="onDeleteMessage(item)"
                >
                  <template #icon><DeleteIcon /></template>
                </t-button>
              </t-tooltip>
            </div>
             <!-- Center placeholder: reserves three icon-button slots so the
                  action bar has a consistent left/center/right layout even
                  when a role lacks some actions (e.g. user messages have no
                  retry). Keeps the right-side token/duration pinned to
                  the far edge without floating. -->
            <div class="message-actions-center" aria-hidden="true">
              <span class="action-btn-placeholder" />
              <span class="action-btn-placeholder" />
              <span class="action-btn-placeholder" />
            </div>
            <div class="message-actions-right">
              <!-- Duration chip: the WHOLE tooltip is v-if'd out when no
                   timing metadata exists. Previously only the inner span
                   was conditional, which left an empty tooltip trigger
                   behind; that orphan trigger overlapped the neighbouring
                   token chip and fired its "耗时" popup on token hover. -->
              <t-tooltip v-if="getMessageDurationText(item)" placement="top">
                <template #content>
                  <div class="duration-tooltip">
                    <div>本回答思考与生成耗时: {{ getMessageDurationText(item) }}</div>
                  </div>
                </template>
                <span class="message-duration">
                  {{ getMessageDurationText(item) }}
                </span>
              </t-tooltip>
              <t-tooltip placement="top">
                <template #content>
                  <div class="token-usage-tooltip">
                    <template v-if="item.role === 'assistant'">
                      <div>输入 token（用户问题 + 上下文）: {{ formatTokens(getMessageInputTokens(item)) }}</div>
                      <div>输出 token（AI 回答）: {{ formatTokens(getMessageOutputTokens(item)) }}</div>
                    </template>
                    <template v-else>
                      <div>本次提问的输入 token: {{ formatTokens(getMessageInputTokens(item)) }}</div>
                    </template>
                  </div>
                </template>
                <span class="message-token-usage">
                  <template v-if="item.role === 'assistant'">
                    ↑ {{ formatTokens(getMessageInputTokens(item)) }}
                    ↓ {{ formatTokens(getMessageOutputTokens(item)) }}
                  </template>
                  <template v-else>
                    ↑ {{ formatTokens(getMessageInputTokens(item)) }}
                  </template>
                </span>
              </t-tooltip>
            </div>
          </div>
        </template>
      </t-chat-list>
      <!-- Custom scroll controls: stack "回到顶部" + "回到底部"
           on the right edge of the messages area. TDesign only
           ships a built-in to-bottom button; we add a twin for
           to-top so the user can jump in either direction. -->
      <div class="ai-agent-scroll-controls">
        <t-tooltip content="回到顶部" placement="left">
          <t-button
            size="small"
            variant="outline"
            shape="square"
            class="scroll-ctrl-btn"
            @click="scrollToTop"
          >
            <template #icon><ArrowUpIcon /></template>
          </t-button>
        </t-tooltip>
        <t-tooltip content="回到底部" placement="left">
          <t-button
            size="small"
            variant="outline"
            shape="square"
            class="scroll-ctrl-btn"
            @click="scrollToBottom"
          >
            <template #icon><ArrowDownIcon /></template>
          </t-button>
        </t-tooltip>
      </div>
    </div>

    <!-- Queued messages (grey box): shown while a previous stream is
         still in flight and the user has typed additional messages.
         Each row is individually cancellable via its delete icon. -->
    <div v-if="messageQueue.length > 0" class="ai-agent-queue">
      <div class="ai-agent-queue-header">
        <span class="queue-header-label">队列消息 ({{ messageQueue.length }})</span>
      </div>
      <div
        v-for="m in messageQueue"
        :key="m.id"
        class="ai-agent-queue-item"
      >
        <span class="queue-item-text">{{ m.text }}</span>
        <span
          class="queue-item-delete"
          @click="store.removeQueuedMessage(m.id)"
        >
          <DeleteIcon size="14" />
        </span>
      </div>
    </div>

    <!-- Pending image attachments preview -->
    <div v-if="pendingAttachments.length > 0" class="ai-agent-attachments">
      <div
        v-for="(att, idx) in pendingAttachments"
        :key="idx"
        class="attachment-preview"
      >
        <t-image
          :src="`data:${att.media_type};base64,${att.data}`"
          fit="cover"
          class="attachment-image"
        />
        <span class="attachment-remove" @click="removeAttachment(idx)">
          <CloseIcon size="14" />
        </span>
      </div>
    </div>

    <!-- Single AI disclaimer fixed between the message list and input. -->
    <div class="ai-agent-disclaimer">
      本回答由AI生成，仅供参考
    </div>

    <!-- Input area: text input on top, toolbar at bottom (like Cherry Studio) -->
    <div class="ai-agent-input-area">
      <t-textarea
        v-model="draft"
        placeholder="输入消息... (Ctrl+Enter 发送)"
        :autosize="{ minRows: 3, maxRows: 12 }"
        class="ai-agent-textarea"
        :maxcharacter="MAX_MESSAGE_CHARS"
        :on-keydown="onKeydown"
        :on-paste="onPaste"
      />
      <div
        class="ai-agent-input-toolbar"
        :class="{ 'is-draggable': store.displayMode === 'floating' && !store.floatingFullscreen }"
        @mousedown="startFloatingDrag"
      >
        <div class="toolbar-left">
          <!-- RAG toggle as icon button. Disabled (with explanatory
               tooltip) when the backend embedding service is not
               configured. -->
          <t-tooltip
            :content="customModelSelected
              ? '自定义模型由浏览器直连，不使用QCOS知识库'
              : (embeddingEnabled
                ? (enableRag ? '关闭知识库检索' : '启用知识库检索')
                : '知识库检索能力未启动')"
            placement="top"
          >
            <t-button
              size="small"
              variant="text"
              shape="square"
              :class="{ 'is-active': enableRag && ragAvailable, 'is-disabled': !ragAvailable }"
              :disabled="!ragAvailable"
              @click="toggleRag"
            >
              <template #icon><BookIcon /></template>
            </t-button>
          </t-tooltip>
          <!-- Image upload as icon button. Disabled when the CURRENT
               model has no vision support (the LLM would silently
               drop the attachment without analysing it). -->
          <t-tooltip
            :content="visionEnabled
              ? '粘贴 / 拖拽 / 点击上传图片'
              : '当前模型不具备图片分析功能'"
            placement="top"
          >
            <t-button
              size="small"
              variant="text"
              shape="square"
              :disabled="!visionEnabled"
              @click="triggerFileInput"
            >
              <template #icon><ImageIcon /></template>
            </t-button>
          </t-tooltip>
          <!-- Clear current session as icon button. Uses a t-dialog
               (instead of t-popconfirm) so the confirmation is
               guaranteed to fire even when the button is rendered
               inside a tooltip / popper nesting context that breaks
               popconfirm's trigger wiring. -->
          <t-tooltip content="清空当前会话" placement="top">
            <t-button
              size="small"
              variant="text"
              shape="square"
              @click="showClearConfirm = true"
            >
              <template #icon><ClearIcon /></template>
            </t-button>
          </t-tooltip>
          <!-- Model selector, right after the clear-session button.
               Disabled on legacy servers (no /v1/ai/models) where
               chat simply uses the server-side default. Opens on
               CLICK (not hover); the selection applies to subsequent
               messages only - queued messages keep their own model
               snapshot. -->
          <t-dropdown
            class="model-dropdown"
            :options="modelOptions"
            :max-column-width="480"
            :disabled="!store.modelSelectionAvailable"
            trigger="click"
            placement="top-left"
            :popup-props="{
              overlayClassName: 'model-dropdown-popup',
              overlayInnerStyle: {
                width: 'max-content',
                maxWidth: '480px'
              }
            }"
            @click="onModelSelect"
          >
            <t-button
              size="small"
              variant="text"
              class="model-selector"
              :disabled="!store.modelSelectionAvailable"
            >
              <template #icon><CpuIcon /></template>
              <t-tooltip
                :content="currentModelTooltip"
                placement="top"
              >
                <span class="model-name">{{ currentModelDisplayName }}</span>
              </t-tooltip>
              <ChevronDownIcon class="model-chevron" />
            </t-button>
          </t-dropdown>
          <!-- Per-model reasoning override for subsequent messages.
                Uses the same wide-popup treatment as the model
                dropdown so longer option labels stay fully visible. -->
          <t-dropdown
            class="reasoning-effort-dropdown"
            :options="reasoningEffortOptions"
            :max-column-width="480"
            trigger="click"
            placement="top-left"
            :popup-props="{
              overlayClassName: 'reasoning-effort-dropdown-popup',
              overlayInnerStyle: {
                width: 'max-content',
                maxWidth: '480px'
              }
            }"
            @click="onReasoningEffortSelect"
          >
            <t-button
              size="small"
              variant="text"
              class="reasoning-effort-selector"
              title="动态设置当前模型的推理强度，仅影响后续消息"
              aria-label="推理强度"
            >
              <span>推理强度·{{ currentReasoningEffortLabel }}</span>
              <ChevronDownIcon class="model-chevron" />
            </t-button>
          </t-dropdown>
          <!-- Queued-send indicator: visible only while messages are
               waiting in the store's sequential send queue. -->
          <t-tooltip content="排队中的消息会按顺序在 AI 回答完成后发送" placement="top">
            <t-tag
              v-if="messageQueue.length > 0"
              size="small"
              theme="warning"
              variant="light"
              class="queue-indicator"
            >
              队列 {{ messageQueue.length }}
            </t-tag>
          </t-tooltip>
        </div>
        <!-- Middle container: context-window donut + token stats.
             Sits between the left button group and the right
             stop/send buttons so the readout is the visual anchor
             of the toolbar. -->
        <div class="toolbar-center">
          <t-tooltip placement="top">
            <template #content>
              <div class="token-usage-tooltip">
                <div>会话累计输入 Tokens: {{ tokenUsage.inputTokens }}</div>
                <div>会话累计输出 Tokens: {{ tokenUsage.outputTokens }}</div>
                <div>最近一轮上下文 Tokens: {{ currentContextTokens ?? '未知' }}</div>
                <div>上下文窗口: {{ effectiveContextWindow || '未知' }}</div>
                <div>最近一轮占比: {{ hasContextPercentage ? `${contextUsedPercent}%` : '未知' }}</div>
              </div>
            </template>
            <span class="token-usage-donut">
              <svg
                class="donut-svg"
                viewBox="0 0 32 32"
                role="img"
                :aria-label="hasContextPercentage ? `最近一轮上下文已用 ${contextUsedPercent}%` : '最近一轮上下文占比未知'"
              >
                <circle
                  class="donut-track"
                  cx="16" cy="16" r="14"
                  fill="none"
                  stroke-width="4"
                />
                <circle
                  class="donut-fill"
                  cx="16" cy="16" r="14"
                  fill="none"
                  stroke-width="4"
                  stroke-linecap="round"
                  :stroke-dasharray="`${donutArc} 87.96`"
                  transform="rotate(-90 16 16)"
                />
                <text
                  class="donut-text"
                  x="16" y="19"
                  text-anchor="middle"
                >
                  {{ hasContextPercentage ? `${contextUsedPercent}%` : '--' }}
                </text>
              </svg>
              <span class="donut-numbers">
                {{ hasContextUsage ? formatTokens(currentContextTokens) : '未知' }}
                <span class="donut-divider">/</span>
                {{ hasContextWindow ? formatTokens(effectiveContextWindow) : '未知' }}
              </span>
            </span>
          </t-tooltip>
        </div>
        <div class="toolbar-right">
          <!-- Stop button ALWAYS occupies its slot; while idle it is only
                made invisible (visibility, not v-if) so the context
                donut in .toolbar-center never shifts when a run starts
                or ends (per UX feedback the readout must stay put).
                Hidden elements receive no pointer events, so the
                tooltip cannot fire and handleStop cannot be hit. -->
          <t-tooltip content="停止生成" placement="top">
            <t-button
              size="small"
              theme="danger"
              shape="square"
              aria-label="停止生成"
              :style="{ visibility: streaming ? 'visible' : 'hidden' }"
              @click="handleStop"
            >
              <template #icon><StopIcon /></template>
            </t-button>
          </t-tooltip>
          <!-- Send button: always available. While streaming the new
               message is appended to the store's send queue and
               delivered FIFO. -->
          <t-tooltip content="发送消息（Ctrl+Enter）" placement="top">
            <t-button
              size="small"
              theme="primary"
              shape="square"
              aria-label="发送消息"
              :disabled="historyMutating || (!draft && pendingAttachments.length === 0)"
              @click="onSend"
            >
              <template #icon><SendIcon /></template>
            </t-button>
          </t-tooltip>
        </div>
      </div>
      <input
        ref="fileInputRef"
        type="file"
        accept="image/*"
        multiple
        style="display: none"
        @change="onFileSelect"
      >

      <!-- Edit a historical user question and regenerate its branch. -->
      <t-dialog
        v-model:visible="showEditDialog"
        header="修改问题并重新生成"
        :confirm-btn="{ content: '重新生成', loading: editingSubmitting }"
        cancel-btn="取消"
        @confirm="onConfirmEdit"
        @close="onEditDialogClose"
      >
        <div class="edit-question-tip">
          将删除此问题及其后续回答，并以修改后的问题重新生成。
        </div>
        <div
          v-if="editingMessage?.attachments?.length"
          class="edit-question-attachments"
        >
          已保留原问题中的 {{ editingMessage.attachments.length }} 张图片
        </div>
        <t-textarea
          v-model="editingText"
          placeholder="请输入修改后的问题"
          :autosize="{ minRows: 4, maxRows: 12 }"
        />
      </t-dialog>

      <!-- Confirmation dialog for "clear current session". Using a
           t-dialog (rather than popconfirm) because the button lives
           inside the chat toolbar where a popconfirm's trigger has
           proven unreliable. -->
      <t-dialog
        v-model:visible="showClearConfirm"
        header="清空当前会话"
        :confirm-btn="{ content: '清空', theme: 'danger' }"
        cancel-btn="取消"
        @confirm="onConfirmClear"
      >
        确定清空当前会话的全部消息吗？此操作不可恢复。
      </t-dialog>
    </div>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, inject, nextTick, onMounted, onUnmounted, watch, h } from 'vue'
import { MessagePlugin, Tooltip as TTooltip } from 'tdesign-vue-next'
import { CloseIcon, ImageIcon, CopyIcon, EditIcon, BookIcon, SendIcon, StopIcon, ClearIcon, ChevronLeftIcon, ChevronRightIcon, ChevronDownIcon, DeleteIcon, RefreshIcon, ArrowUpIcon, ArrowDownIcon, CpuIcon } from 'tdesign-icons-vue-next'
import { useAiAgentStore } from '@/store/modules/aiAgent'
import { useUserStore } from '@/store/modules/user'
import { useComponentsStore } from '@/store/modules/components'
import { compressImage } from '@/utils/imageCompress'
import { enableAiAgentVisualPanZoom } from './visualPanZoom'
import AiAgentAnimatedAvatar from './AiAgentAnimatedAvatar.vue'
// Default avatars shown in the chat bubbles. The user avatar comes
// from the user store (falls back to the bundled default if the user
// hasn't uploaded one). The original static robot SVG stays unchanged
// as the assistant fallback; the avatar slot renders the animated twin.
import defaultUserAvatar from '@/assets/avatar/default_avatar.png'
import aiRobotSvgRaw from '@/icons/svg/ai-robot.svg?raw'

const AI_AVATAR_SVG = 'data:image/svg+xml;utf8,' + encodeURIComponent(aiRobotSvgRaw)
const REASONING_EFFORT_OPTIONS = [
  { value: '', label: '默认' },
  { value: 'low', label: '低' },
  { value: 'medium', label: '中' },
  { value: 'high', label: '高' }
]

const store = useAiAgentStore()
const userStore = useUserStore()
const componentsStore = useComponentsStore()

// Resolved once per session: the user avatar shown next to user bubbles.
const userAvatar = computed(() => userStore.avatar || defaultUserAvatar)

const fileInputRef = ref(null)
const chatRootRef = ref(null)
// Per-message character cap for the question input. TDesign textarea
// renders the "current/max" counter at the bottom-right automatically
// once `maxcharacter` is set. 8000 chars bounds each individual question;
// the actual context capacity is configured per model with CONTEXT_WINDOW.
const MAX_MESSAGE_CHARS = 8000
const draft = ref('')
// Controls the visibility of the "clear current session" t-dialog.
const showClearConfirm = ref(false)
// State for editing a historical user question in a dialog.
const showEditDialog = ref(false)
const editingMessage = ref(null)
const editingText = ref('')
const editingSubmitting = ref(false)

// Input history for up/down arrow navigation
const inputHistory = ref([])
const historyIndex = ref(-1)
const draftBackup = ref('')

const streaming = computed(() => store.streaming)
const historyMutating = computed(() => store.historyMutating)
const waitingForResponse = computed(() => store.waitingForResponse)

// Elapsed-time display next to "思考中" while a request is in flight.
// A 100ms interval ticks a reactive ref; the computed below formats it
// as "X.Xs" (or "Xm Ys" for runs over a minute). The store writes
// `startedAt` onto the assistant placeholder when the send begins, so
// we can derive elapsed time without waiting for the backend.
const _thinkingTick = ref(0)
const _thinkingTimer = ref(null)

const _thinkingStartedAt = computed(() => {
  const last = store.messages[store.messages.length - 1]
  return last && last.role === 'assistant' ? last.startedAt : null
})

const thinkingElapsedText = computed(() => {
  // Touch _thinkingTick so the computed re-evaluates on every tick.
  void _thinkingTick.value
  const startedAt = _thinkingStartedAt.value
  if (!startedAt) return ''
  const sec = (Date.now() - startedAt) / 1000
  if (sec < 60) return `${sec.toFixed(1)}s`
  const m = Math.floor(sec / 60)
  return `${m}m ${Math.round(sec % 60)}s`
})

const waitingText = computed(() => {
  // Cycle through one to three dots without introducing HTML into the
  // markdown renderer used by the assistant bubble.
  const dotCount = (Math.floor(_thinkingTick.value / 5) % 3) + 1
  const dots = '.'.repeat(dotCount)
  return `💡 思考中（用时 ${thinkingElapsedText.value}）${dots}`
})

function _startThinkingTimer() {
  if (_thinkingTimer.value) return
  _thinkingTimer.value = setInterval(() => {
    _thinkingTick.value += 1
  }, 100)
}

function _stopThinkingTimer() {
  if (_thinkingTimer.value) {
    clearInterval(_thinkingTimer.value)
    _thinkingTimer.value = null
  }
}

watch(
  () => store.waitingForResponse,
  (waiting) => {
    if (waiting) {
      _startThinkingTimer()
    } else {
      _stopThinkingTimer()
    }
  },
  { immediate: true }
)

let _visualPanZoomCleanup = null

onMounted(() => {
  if (store.waitingForResponse) _startThinkingTimer()
  _initActionbarSync()
  const messagesHost = chatRootRef.value?.querySelector('.ai-agent-messages')
  _visualPanZoomCleanup = enableAiAgentVisualPanZoom(messagesHost)
})

onUnmounted(() => {
  _stopThinkingTimer()
  _teardownActionbarSync()
  _visualPanZoomCleanup?.()
  _visualPanZoomCleanup = null
})

/*
 * Actionbar width synchronisation.
 *
 * Each message row is a <t-chat-item> web component (omi, OPEN shadow
 * root). Its shadow tree lays out the bubble
 * (.t-chat__item__content--base, sized fit-content) and, as a sibling,
 * the <slot name="actionbar"> whose assigned node is our light-DOM
 * div[slot="actionbar"]. CSS alone cannot size a light-DOM element to
 * a shadow-DOM sibling, so we measure the bubble and write its pixel
 * width onto the actionbar element:
 *
 *   - ResizeObserver on every bubble keeps the width in sync while
 *     the answer streams in (the bubble grows with its content).
 *   - MutationObserver on the messages host AND on each item's shadow
 *     root re-runs the scan when rows are added/removed or when the
 *     pending -> rendered transition creates the bubble element.
 */
const _bubbleBarMap = new WeakMap()
const _observedShadows = new WeakSet()
let _actionbarRO = null
let _actionbarMO = null
let _actionbarSyncScheduled = false

function _updateActionbarWidth(bubble, bar) {
  const bubbleWidth = bubble.getBoundingClientRect().width
  const actions = bar.matches('.message-actions')
    ? bar
    : bar.querySelector('.message-actions')
  // A short user bubble can be narrower than its action row, clipping
  // the right-hand token chip. Expand only user action bars to fit
  // their content; assistant bars keep tracking the answer bubble.
  const contentWidth = actions?.classList.contains('is-user')
    ? actions.scrollWidth
    : 0
  bar.style.width = `${Math.max(bubbleWidth, contentWidth)}px`
}

function _syncActionbarWidths() {
  const host = document.querySelector('.ai-agent-messages')
  if (!host) return
  host.querySelectorAll('t-chat-item').forEach(item => {
    // Watch the shadow tree too: the bubble is created only after the
    // pending (loading) state ends, which is invisible to light-DOM
    // mutation observers.
    if (item.shadowRoot && !_observedShadows.has(item.shadowRoot)) {
      _observedShadows.add(item.shadowRoot)
      _actionbarMO?.observe(item.shadowRoot, { childList: true, subtree: true })
    }
    const bubble = item.shadowRoot?.querySelector('.t-chat__item__content--base')
    const bar = item.querySelector('[slot="actionbar"]')
    if (!bubble || !bar) return
    _bubbleBarMap.set(bubble, bar)
    _updateActionbarWidth(bubble, bar)
    _actionbarRO?.observe(bubble)
  })
}

function _scheduleActionbarSync() {
  if (_actionbarSyncScheduled) return
  _actionbarSyncScheduled = true
  // Batch bursts of mutations/streaming frames into one scan.
  requestAnimationFrame(() => {
    _actionbarSyncScheduled = false
    _syncActionbarWidths()
  })
}

function _initActionbarSync() {
  _actionbarRO = new ResizeObserver(entries => {
    for (const entry of entries) {
      const bar = _bubbleBarMap.get(entry.target)
      if (bar) {
        _updateActionbarWidth(entry.target, bar)
      }
    }
  })
  _actionbarMO = new MutationObserver(_scheduleActionbarSync)
  const host = document.querySelector('.ai-agent-messages')
  if (host) {
    _actionbarMO.observe(host, { childList: true, subtree: true })
  }
  _syncActionbarWidths()
}

function _teardownActionbarSync() {
  _actionbarRO?.disconnect()
  _actionbarMO?.disconnect()
  _actionbarRO = null
  _actionbarMO = null
}

const pendingAttachments = computed(() => store.pendingAttachments)
const messageQueue = computed(() => store.messageQueue)
const embeddingEnabled = computed(() => componentsStore.embeddingEnabled)
const customModelSelected = computed(
  () => store.currentModel?.source === 'custom'
)
const ragAvailable = computed(
  () => embeddingEnabled.value && !customModelSelected.value
)
// Cumulative token counters across the current session. Fed by the
// backend's `usage` payload on every RUN_FINISHED event.
const tokenUsage = computed(() => store.tokenUsage)
// Keep the computed for backwards compatibility with any external
// callers; the chip itself is now always rendered so this flag is
// no longer consulted from the template.
const hasTokenUsage = computed(() => store.messages.length > 0)

// Tokens occupied by the latest provider response, including its actual
// prompt history and generated output. It is never a session-wide sum.
const currentContextTokens = computed(
  () => tokenUsage.value.contextTokens
)
const hasContextUsage = computed(
  () => Number.isFinite(tokenUsage.value.contextTokens)
    && tokenUsage.value.contextTokens >= 0
)

// The selected model's explicit metadata is authoritative. The latest
// response is a fallback for legacy model-list responses; zero means unknown.
const effectiveContextWindow = computed(() => {
  const model = store.currentModel
  return Number(
    model?.context_window
    || model?.customConfig?.context_window
    || tokenUsage.value.contextWindow
    || 0
  )
})
const hasContextWindow = computed(() => effectiveContextWindow.value > 0)
const hasContextPercentage = computed(
  () => hasContextWindow.value && hasContextUsage.value
)

// Latest-response context occupancy, clamped to [0, 100].
const contextUsedPercent = computed(() => {
  if (!hasContextPercentage.value) return 0
  const win = effectiveContextWindow.value
  const pct = (currentContextTokens.value / win) * 100
  // Round to integer for display; clamp at 100 so the ring never
  // overflows visually even when the actual usage exceeds the
  // reported window.
  return Math.min(100, Math.max(0, Math.round(pct)))
})

// SVG arc length for the donut's filled portion. Circumference of
// r=14 is 2πr ≈ 87.96 - we multiply by the percentage to get the
// visible arc.
const donutArc = computed(() => ((contextUsedPercent.value / 100) * 87.96).toFixed(2))
/**
 * Format a token count for the status bar. Uses the `k` / `M` suffixes
 * (per UX spec) so the context-window readout stays compact and
 * consistent - e.g. 128k for a 128k-token window, 1M for a
 * million-token window, 92.4k for 92,400 tokens consumed. Values
 * below 1000 are shown verbatim.
 */
function formatTokens(n) {
  if (!n || n <= 0) return '0'
  if (n < 1000) return String(n)
  if (n >= 1000000) {
    return (n / 1000000).toFixed(1).replace(/\.0$/, '') + 'M'
  }
  return (n / 1000).toFixed(1).replace(/\.0$/, '') + 'k'
}
// Vision support is per model: once the model list is loaded, the
// CURRENTLY selected model decides whether images may be attached.
// On legacy servers (no model list) the backend `is_vision_enabled()`
// flag exposed via /version's `components.vision` field stays
// authoritative.
const visionEnabled = computed(() => {
  const perModel = store.currentModelSupportsVision
  if (perModel !== null && perModel !== undefined) return perModel
  return componentsStore.visionEnabled
})

// ===== Model selector =====
function formatModelLabel(model) {
  return model.source === 'custom' ? `${model.display_name} (自定义)` : model.display_name
}

function formatModelTooltip(model) {
  if (model.source === 'custom') {
    const endpoint = model.customConfig.base_url || '服务商默认地址'
    return `浏览器直连：${endpoint} (${model.model})`
  }
  return `${model.id} (${model.model})`
}

const currentModelDisplayName = computed(() => {
  if (!store.modelSelectionAvailable) return '默认模型'
  const model = store.currentModel
  return model ? formatModelLabel(model) : '默认模型'
})

const currentModelTooltip = computed(() => {
  if (!store.modelSelectionAvailable) return '使用服务端默认模型'
  const model = store.currentModel
  if (!model) return '使用服务端默认模型'
  return formatModelTooltip(model)
})

// Resolve the model that produced each answer so historical messages do
// not change their label when the user selects another model.
function getMessageModelName(item) {
  const raw = item?._raw || {}
  const matched = store.allModels.find(model =>
    (raw.modelId && model.id === raw.modelId) ||
    (raw.model && (model.model === raw.model || model.display_name === raw.model))
  )
  return raw.modelName || matched?.display_name || raw.model || store.currentModel?.display_name || '默认模型'
}

// Dropdown items show the display name and source. Custom models owned
// by the current browser user are returned first by the store getter.
const modelOptions = computed(() => store.allModels.map(m => ({
  content: () => h(
    TTooltip,
    {
      content: formatModelTooltip(m),
      placement: 'right',
      showArrow: false
    },
    {
      default: () => h(
        'span',
        { class: 'model-option-label' },
        formatModelLabel(m)
      )
    }
  ),
  value: m.id,
  // Mark the active entry in the menu.
  active: m.id === (store.selectedModelId || store.defaultModelId)
})))

watch(
  () => store.allModels.map(model => model.id),
  modelIds => {
    const selectedId = store.selectedModelId || store.defaultModelId
    if (selectedId && !modelIds.includes(selectedId)) {
      store.setSelectedModel(store.defaultModelId || modelIds[0])
    }
  },
  { immediate: true }
)

function onModelSelect(item) {
  // TDesign Dropdown passes the clicked option object; tolerate a
  // plain value too so a shape mismatch can never silently reset the
  // selection back to the default model.
  store.setSelectedModel(item?.value ?? item)
}

const currentReasoningEffort = computed(() => store.currentReasoningEffort)
const currentReasoningEffortLabel = computed(() => {
  return REASONING_EFFORT_OPTIONS.find(
    option => option.value === currentReasoningEffort.value
  )?.label || '默认'
})
const reasoningEffortOptions = computed(() => REASONING_EFFORT_OPTIONS.map(
  option => ({
    content: option.value === ''
      ? '默认（跟随模型配置）'
      : `${option.label}（${option.value}）`,
    value: option.value,
    active: option.value === currentReasoningEffort.value
  })
))

function onReasoningEffortSelect(item) {
  store.setReasoningEffort(item?.value ?? '')
}

const enableRag = computed({
  get: () => store.enableRag && ragAvailable.value,
  set: v => store.setEnableRag(v)
})

// Inject the session-list toggle from the parent AiAgentContainer so
// the toolbar history button can open the panel without prop drilling.
const showSessionList = inject('showSessionList', ref(false))

// Drag starter injected by AiAgentContainer: lets the input toolbar
// (status bar below the textarea) move the whole floating panel, same
// as dragging the floating header. No-op default keeps the chat usable
// standalone; the container itself guards drawer mode / fullscreen.
const startFloatingDrag = inject('startFloatingDrag', () => {})

/**
 * Toggle the session-history panel. Bound to the History icon in the
 * left activity bar; clicking again collapses the panel.
 */
function onToggleSessionList() {
  showSessionList.value = !showSessionList.value
}

/**
 * The chat list normally renders `store.chatItems`, which the store
 * maintains imperatively alongside `messages`. Each item keeps stable
 * object identity across SSE chunks (and its content blocks keep stable
 * references too), which is what TDesign Chat's internal typewriter
 * animation needs to recognise deltas. Only the waiting placeholder is
 * replaced with a derived bubble so its timer can update in the view.
 *
 * We register a meta-resolver on the store so it can call back
 * into this view for user-specific data (name, avatar, formatted
 * datetime) without introducing a circular dependency on Pinia.
 */
store._chatItemMetaResolver = (m) => {
  const isAssistant = m.role === 'assistant'
  return {
    name: isAssistant ? '量子AI智能体' : (userStore.name || '我'),
    avatar: isAssistant ? AI_AVATAR_SVG : userAvatar.value,
    datetime: m.createdAt ? formatDatetime(m.createdAt) : ''
  }
}

const chatData = computed(() => {
  const items = store.chatItems
  if (!waitingForResponse.value || items.length === 0) return items
  const last = items[items.length - 1]
  if (last.role !== 'assistant') return items
  const waitingItem = {
    ...last,
    status: '',
    content: [{ type: 'markdown', data: waitingText.value }]
  }
  return [...items.slice(0, -1), waitingItem]
})

// Only the active assistant row changes expression. Historical answers
// settle into the subtle idle animation instead of all talking at once.
function getAssistantAvatarState(item, index) {
  if (index !== chatData.value.length - 1) return 'idle'
  if (waitingForResponse.value || item?._raw?.thinking) return 'thinking'
  if (item?._raw?.streaming) return 'speaking'
  return 'idle'
}

function formatDatetime(unixSeconds) {
  // Prefix the time with MM/DD (e.g. "11/06 14:32") for intraday
  // messages, and "YYYY-MM-DD HH:MM" for older ones. The month/day
  // prefix keeps the timestamp readable in the header while staying
  // one step smaller than the name font.
  const d = new Date(unixSeconds * 1000)
  const now = new Date()
  const pad = n => String(n).padStart(2, '0')
  const sameDay = d.toDateString() === now.toDateString()
  if (sameDay) {
    return `${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  }
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/**
 * Handle keyboard events from the textarea. TDesign exposes the
 * `onKeydown` prop which receives `(value, { e })` where `e` is the
 * native KeyboardEvent. We use the prop form (not `@keydown`) because
 * TDesign's internal event wiring does not emit a standard `keydown`
 * Vue event - the prop is the only reliable way to intercept keys.
 */
function onKeydown(_value, context) {
  const e = context && context.e
  if (!e) return
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault()
    onSend().catch(err => {
      console.error('AI send failed:', err)
    })
    return
  }
  if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return
  // Preserve native selection, word-jump and IME behaviour.
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.isComposing) return
  const textarea = e.target
  if (!(textarea instanceof HTMLTextAreaElement)) return
  const selStart = textarea.selectionStart ?? 0
  const selEnd = textarea.selectionEnd ?? selStart
  if (selStart !== selEnd) return
  const textBeforeCursor = textarea.value.slice(0, selStart)
  const textAfterCursor = textarea.value.slice(selEnd)

  function moveCaret(position) {
    nextTick(() => textarea.setSelectionRange(position, position))
  }

  if (e.key === 'ArrowUp') {
    // History is only entered from the first line. Put the caret at the
    // start after every recall so repeated Up presses keep moving older,
    // including when a recalled entry contains multiple lines.
    if (textBeforeCursor.includes('\n')) return
    if (historyIndex.value === -1 && inputHistory.value.length === 0) return
    e.preventDefault()
    if (historyIndex.value === -1) {
      draftBackup.value = draft.value
    }
    if (historyIndex.value < inputHistory.value.length - 1) {
      historyIndex.value += 1
      draft.value = inputHistory.value[inputHistory.value.length - 1 - historyIndex.value]
    }
    moveCaret(0)
  } else {
    // Down moves towards newer entries only from the last line. Put the
    // caret at the end after every recall so repeated Down presses keep
    // moving newer and finally restore the draft saved on entry.
    if (textAfterCursor.includes('\n') || historyIndex.value === -1) return
    e.preventDefault()
    if (historyIndex.value > 0) {
      historyIndex.value -= 1
      draft.value = inputHistory.value[inputHistory.value.length - 1 - historyIndex.value]
    } else {
      historyIndex.value = -1
      draft.value = draftBackup.value
      draftBackup.value = ''
    }
    moveCaret(draft.value.length)
  }
}

/** Toggle RAG on/off via the toolbar icon button. */
function toggleRag() {
  store.setEnableRag(!store.enableRag)
}

/** Stop the currently streaming AI response. */
function handleStop() {
  // The button is visibility-hidden while idle, but guard anyway so a
  // stray keyboard/programmatic trigger cannot cancel a non-run.
  if (!store.streaming && !store.waitingForResponse) return
  store.cancelStreaming()
  MessagePlugin.info('已停止生成')
}

async function onSend() {
  if (historyMutating.value) {
    MessagePlugin.warning('正在更新对话历史，请稍候')
    return
  }
  const text = draft.value.trim()
  if (!text && pendingAttachments.value.length === 0) return
  // Save to input history for up/down navigation
  if (text) {
    inputHistory.value.push(text)
    // Keep history bounded (e.g. last 50 entries)
    if (inputHistory.value.length > 50) {
      inputHistory.value.shift()
    }
  }
  historyIndex.value = -1
  draftBackup.value = ''
  draft.value = ''
  // Jump to the newest exchange as soon as the message is handed to
  // the store. Direct sends only resolve their promise after the whole
  // stream finishes, and queued sends (while a stream is in flight)
  // never flip `store.streaming`, so the auto-scroll watch alone would
  // cover neither path at send time.
  nextTick(() => {
    requestAnimationFrame(() => scrollToBottom('auto'))
  })
  try {
    await store.sendMessage(text)
  } catch (err) {
    // Stream failures (e.g. insufficient provider quota) are already
    // rendered inside the assistant bubble by the store, so only
    // pre-flight errors without a bubble still need a global toast.
    if (err?.shownInBubble) {
      console.error('AI send failed:', err)
    } else {
      MessagePlugin.error(`发送失败: ${err.message || 'AI 智能体暂时不可用'}`)
    }
  }
}

function triggerFileInput() {
  fileInputRef.value?.click()
}

/**
 * Compress an image file and append it to the pending-attachment
 * list. Shared by file-input / paste / drag-drop paths.
 */
async function processImageFile(f) {
  if (!f || !f.type.startsWith('image/')) return
  try {
    const compressed = await compressImage(f)
    store.addPendingAttachment(compressed)
  } catch (err) {
    console.error('Image compression failed:', err)
  }
}

async function onFileSelect(e) {
  const files = Array.from(e.target.files || [])
  for (const f of files) {
    await processImageFile(f)
  }
  e.target.value = ''
}

/*
 * Drag & drop support: dropping an image file anywhere on the chat
 * panel attaches it to the message being composed. We track drag
 * state to show a visual drop-zone highlight.
 */
const isDragOver = ref(false)

function onDragEnter(e) {
  if (!e.dataTransfer?.types?.includes('Files')) return
  e.preventDefault()
  isDragOver.value = true
}

function onDragOver(e) {
  if (!e.dataTransfer?.types?.includes('Files')) return
  e.preventDefault()
  // Required for the drop event to fire.
  e.dataTransfer.dropEffect = 'copy'
}

function onDragLeave(e) {
  // Only clear the highlight when the cursor actually leaves the
  // chat container (not when it moves between children).
  if (e.currentTarget.contains(e.relatedTarget)) return
  isDragOver.value = false
}

async function onDrop(e) {
  if (!e.dataTransfer?.files?.length) return
  e.preventDefault()
  isDragOver.value = false
  for (const f of e.dataTransfer.files) {
    await processImageFile(f)
  }
}

/**
 * TDesign textarea passes the paste event as the second argument of a
 * `(value, { e })` callback, just like onKeydown. Unwrap it before
 * reading the clipboard payload.
 */
function onPaste(_value, context) {
  const e = context && context.e
  if (!e) return
  const items = e.clipboardData?.items
  if (!items) return
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      const file = item.getAsFile()
      if (file) {
        compressImage(file).then(compressed => {
          store.addPendingAttachment(compressed)
        })
      }
    }
  }
}

function removeAttachment(idx) {
  store.removePendingAttachment(idx)
}

/**
 * Handle the toolbar's "clear session" button: open the confirm
 * dialog. The dialog's @confirm hook below performs the actual
 * wipe. (Splitting open/confirm keeps the dialog flow symmetric
 * with the other "destructive action" dialogs in the app.)
 */
function onClearHistory() {
  showClearConfirm.value = true
}

/**
 * User confirmed the clear-session dialog. Wipe the local message
 * list, the cumulative token counters, and the backend session's
 * stored messages so a page reload does not resurrect them.
 */
async function onConfirmClear() {
  try {
    await store.clearMessages()
    // Reset the token-usage chip to 0 / 0 / 0 immediately so the
    // toolbar reflects the cleared session without waiting for the
    // next stream to finish.
    if (store.tokenUsage) {
      store.tokenUsage.inputTokens = 0
      store.tokenUsage.outputTokens = 0
      store.tokenUsage.contextTokens = null
      store.tokenUsage.contextWindow = 0
    }
    // The chat list keeps a cached scroll position keyed off the
    // previous content length; snap back to top so the next render
    // starts from a clean slate.
    scrollToTop()
    MessagePlugin.success('已清空当前会话')
  } catch (err) {
    MessagePlugin.error(`清空失败: ${err.message || '未知错误'}`)
  } finally {
    showClearConfirm.value = false
  }
}

/**
 * Ref to the t-chat-list instance so we can drive its scroll
 * position. The component exposes `scrollToBottom` (built-in); for
 * "scroll to top" we poke the inner list element directly.
 */
/**
 * Per-message token counters shown in the action bar. Backend
 * reports usage on the assistant message itself; for the user
 * message we fall back to a character-based estimate (1 token
 * ≈ 2 chars for Chinese text, 4 for English - we just use 2 as a
 * safe middle ground).
 */
function getMessageInputTokens(item) {
  const raw = item?._raw
  if (!raw) return 0
  if (raw.usage?.input_tokens) return raw.usage.input_tokens
  // Fallback: estimate from the message's text length.
  return Math.ceil((raw.content || '').length / 2)
}

function getMessageOutputTokens(item) {
  const raw = item?._raw
  if (!raw) return 0
  if (raw.usage?.output_tokens) return raw.usage.output_tokens
  return Math.ceil((raw.content || '').length / 2)
}

/**
 * Wall-clock thinking + generation time for a message, formatted as
 * "X.Xs" (or "Xm Ys" for runs over a minute). Written by the store
 * onto assistant messages on RUN_FINISHED; absent for history items
 * loaded from the backend (no timing metadata persisted server-side).
 */
function getMessageDurationText(item) {
  const ms = item?._raw?.durationMs
  if (!ms || ms <= 0) return ''
  const sec = ms / 1000
  if (sec < 60) {
    return `${sec.toFixed(1)}s`
  }
  const m = Math.floor(sec / 60)
  const s = Math.round(sec % 60)
  return `${m}m ${s}s`
}

const SENSITIVE_TOOL_KEY_RE = /password|passcode|token|secret|api[_-]?key|credential|authorization/i

function sanitizeToolValue(value) {
  if (Array.isArray(value)) return value.map(sanitizeToolValue)
  if (!value || typeof value !== 'object') return value
  return Object.fromEntries(Object.entries(value).map(([key, item]) => [
    key,
    SENSITIVE_TOOL_KEY_RE.test(key) ? '******' : sanitizeToolValue(item)
  ]))
}

function formatToolPayload(value) {
  if (value === undefined || value === null) return '（无）'
  let decoded = value
  for (let i = 0; i < 2 && typeof decoded === 'string'; i++) {
    try {
      decoded = JSON.parse(decoded)
    } catch {
      break
    }
  }
  decoded = sanitizeToolValue(decoded)
  if (typeof decoded === 'string') return decoded || '（空字符串）'
  return JSON.stringify(decoded, null, 2)
}

function toolStatusTheme(status) {
  if (status === 'success') return 'success'
  if (status === 'error') return 'danger'
  if (status === 'running') return 'primary'
  return 'default'
}

function toolStatusText(status) {
  return {
    running: '执行中',
    success: '成功',
    error: '失败'
  }[status] || '未知'
}

function formatToolDuration(call) {
  if (!call.startedAt) return ''
  const end = call.endedAt || Date.now()
  return `${((end - call.startedAt) / 1000).toFixed(1)}s`
}

const chatListRef = ref(null)

/**
 * Locate the element that actually scrolls the chat list.
 *
 * TDesign Chat 0.7.0 renders <t-chat-list> as a Web Component with a
 * closed-ish Shadow DOM in some browsers, so the "obvious" queries
 * (ref.$el, document.querySelector('.t-chat-list')) can return a
 * non-scrollable wrapper while the real scroller is one level deeper.
 * We therefore walk through every plausible container and pick the
 * one whose scrollHeight exceeds its clientHeight - that is the
 * element the user can actually scroll. Falls back to the first
 * matching element when nothing scrollable is found yet (e.g. list
 * is empty).
 */
function _findScrollableChatEl() {
  const candidates = []
  const inst = chatListRef.value
  if (inst) {
    if (inst.$el) candidates.push(inst.$el)
    if (typeof inst.$el?.querySelector === 'function') {
      candidates.push(...inst.$el.querySelectorAll('.t-chat-list, .t-chat, [class*="chat"]'))
    }
    // Web Component host: try shadowRoot if exposed.
    if (inst.$el?.shadowRoot) {
      candidates.push(...inst.$el.shadowRoot.querySelectorAll('.t-chat-list, .t-chat, [class*="chat"]'))
    }
  }
  // Fallback: any .t-chat-list inside our messages container.
  const host = document.querySelector('.ai-agent-messages')
  if (host) {
    candidates.push(...host.querySelectorAll('.t-chat-list, .t-chat, [class*="chat"]'))
    // If the web-component is used, walk into its shadow root.
    for (const el of host.querySelectorAll('*')) {
      if (el.shadowRoot) {
        candidates.push(...el.shadowRoot.querySelectorAll('.t-chat-list, .t-chat, [class*="chat"]'))
      }
    }
  }
  // De-dup while preserving order.
  const seen = new Set()
  const uniq = candidates.filter(el => {
    if (!el || seen.has(el)) return false
    seen.add(el)
    return true
  })
  // Prefer a genuinely scrollable element; otherwise return the
  // first candidate (a scroll of 0 still resolves the promise).
  return uniq.find(el => el.scrollHeight > el.clientHeight) || uniq[0] || null
}

function scrollToBottom(behavior = 'smooth') {
  // Normalize the argument so the template binding `@click="scrollToBottom"`
  // (which passes a MouseEvent) and any unexpected value fall back to the
  // historical smooth behaviour instead of an invalid ScrollOptions enum.
  if (behavior !== 'auto' && behavior !== 'smooth') behavior = 'smooth'
  const inst = chatListRef.value
  if (inst && typeof inst.scrollToBottom === 'function') {
    try {
      inst.scrollToBottom({ behavior })
      return
    } catch {
      // fall through to DOM path
    }
  }
  const el = _findScrollableChatEl()
  if (!el) return
  if (typeof el.scrollTo === 'function') {
    el.scrollTo({ top: el.scrollHeight, behavior })
  } else {
    el.scrollTop = el.scrollHeight
  }
}

/*
 * Jump to the newest exchange whenever a new run starts. TDesign Chat
 * disables its built-in follow-scroll once the user scrolls up through
 * history, so a freshly sent question (plus its streaming answer) can
 * land outside the viewport. Watch `store.streaming`, which flips to
 * true right after the user prompt and the assistant placeholder are
 * appended - covering direct sends, queue flushes and edit/retry
 * regenerations alike. An instant ('auto') jump is used on purpose:
 * landing exactly at the bottom re-arms TDesign's follow-scroll (it
 * only resumes within 50px of the bottom), so the streaming answer
 * keeps tracking the bottom edge afterwards.
 */
watch(
  () => store.streaming,
  (streaming) => {
    if (!streaming) return
    nextTick(() => {
      requestAnimationFrame(() => scrollToBottom('auto'))
    })
  }
)

function scrollToTop() {
  const el = _findScrollableChatEl()
  if (!el) return
  if (typeof el.scrollTo === 'function') {
    el.scrollTo({ top: 0, behavior: 'smooth' })
  } else {
    el.scrollTop = 0
  }
}

function onEditMessage(item) {
  editingMessage.value = item._raw
  editingText.value = item._raw?.content || ''
  showEditDialog.value = true
}

function onEditDialogClose() {
  if (editingSubmitting.value) return
  editingMessage.value = null
  editingText.value = ''
}

async function onConfirmEdit() {
  const raw = editingMessage.value
  if (!raw) return
  const text = editingText.value.trim()
  if (!text && !(raw.attachments || []).length) {
    MessagePlugin.warning('修改后的问题不能为空')
    return
  }
  editingSubmitting.value = true
  try {
    await store.editAndRetryMessage(raw, text)
    showEditDialog.value = false
    editingMessage.value = null
    editingText.value = ''
  } catch (err) {
    // Keep the dialog content intact so the user can retry or cancel.
    MessagePlugin.error(`修改并重试失败: ${err.message || '未知错误'}`)
  } finally {
    editingSubmitting.value = false
  }
}

/**
 * Retry the assistant's reply by truncating and resending its branch.
 */
async function onRetryMessage(item) {
  try {
    await store.retryMessage(item._raw)
  } catch (err) {
    MessagePlugin.error(`重试失败: ${err.message || '未知错误'}`)
  }
}

/**
 * Delete an assistant message and its preceding user prompt.
 */
function onDeleteMessage(item) {
  store.deleteMessage(item._raw)
}

/*
 * Native selection APIs cannot read text selected inside the chat's
 * nested Shadow DOM in some browsers, leaving Ctrl+C with an empty
 * selection. Copy the selected range explicitly without affecting
 * ordinary page text or the message input.
 */
function onShadowCopy(event) {
  const clipboardData = event.clipboardData
  if (!clipboardData) return
  for (const node of event.composedPath()) {
    if (!(node instanceof ShadowRoot)) continue
    const selection = node.getSelection?.()
    if (!selection) continue
    for (let index = 0; index < selection.rangeCount; index += 1) {
      const range = selection.getRangeAt(index)
      if (range.collapsed) continue
      const text = range.toString()
      if (!text) continue
      clipboardData.setData('text/plain', text)
      event.preventDefault()
      return
    }
  }
}

/**
 * Copy a message's text content to the clipboard.
 * Uses the Clipboard API with a fallback for older browsers.
 */
async function onCopyMessage(item) {
  const text = item._raw?.content || ''
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    MessagePlugin.success('已复制到剪切板')
  } catch {
    // Fallback for older browsers / non-secure contexts
    const textarea = document.createElement('textarea')
    textarea.value = text
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    try {
      document.execCommand('copy')
      MessagePlugin.success('已复制到剪切板')
    } catch {
      MessagePlugin.error('复制失败')
    }
    document.body.removeChild(textarea)
  }
}
</script>

<style>
/* Customize TDesign Chat via CSS variables. TDesign Chat Web Components
   expose these variables on :root inside their Shadow DOM, but CSS
   custom properties pierce the shadow boundary, so redefining them
   here affects the chat bubbles. */
:root {
  --font-family-sans: "SimHei", "Heiti SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", "Source Han Sans SC",
    "Noto Sans CJK SC", sans-serif;
  --font-size-sm: 14px;
  --line-height-normal: 1.5;
  --font-family-mono: "Consolas", "Liberation Mono", "Courier New", monospace;
  --td-chat-item-think-gap-p: 2px 0;
  /* Match the global TDesign text color. Hard-coding `red` here was a
     debugging leftover that turned every chat bubble bright red. */
  --base-font-color: var(--td-text-color-primary, rgba(0, 0, 0, 0.9));

  /* TDesign Chat CSS variables - these pierce Shadow DOM.
     --td-chat-font-size controls the base font size for all chat
     bubbles (default 16px). Set to 14px so both user questions
     and AI answers share the same size. */
  --td-chat-font-size: 14px;
  --td-chat-md-font: var(--td-text-color-primary);
  --td-chat-font-family: "SimHei", "Heiti SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", sans-serif;
}

/* Give both assistant and user messages the same subtle block bubble.
   TDesign renders the bubble inside t-chat-item's Shadow DOM, so the
   public content part is the reliable override point in text mode. */
.ai-agent-messages t-chat-item::part(t-chat__item__content) {
  padding: 8px 12px;
  background-color: var(--td-bg-color-secondarycontainer, #f3f4f6);
  border-radius: 12px;
}

/* TDesign Chat 0.7.0 chat-bubble font overrides. Only target the
   message display area (t-chat-list), NOT the input textarea.
   The web-components use Shadow DOM, so we rely on CSS variables
   above for most styling, plus ::part() selectors for deep
   customization. */
.t-chat__text,
.t-chat__text__assistant,
.t-chat__text--user,
.t-chat__text__content,
.t-chat__text__markdown,
.t-chat__detail,
.t-chat__header,
.t-chat__name,
.t-chat__datetime {
  font-family: "SimHei", "Heiti SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", sans-serif !important;
  line-height: 1.5 !important;
}

/* Chat header (name + datetime) sits one step smaller than the
   message body so the bubble content dominates the row. */
.t-chat__header {
  font-size: 12px !important;
}

.t-chat__datetime {
  font-size: 11px !important;
  color: var(--td-text-color-placeholder);
}

/* AI markdown content - the .cherry class is inside Shadow DOM
   but inherits --td-chat-font-size from :root. We also need to
   override the font shorthand that cherry-markdown sets. */
.t-chat__text .cherry,
.t-chat__text__markdown .cherry {
  font-family: "SimHei", "Heiti SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", sans-serif !important;
  font-size: 14px !important;
  line-height: 1.5 !important;
}

/* Tighten the vertical rhythm INSIDE each bubble: cherry-markdown
   defaults leave generous gaps between paragraphs, list items and
   headings; compress them so wrapped lines sit closer together. */
.t-chat__text .cherry p,
.t-chat__text__markdown .cherry p {
  margin: 4px 0 !important;
}

.t-chat__text .cherry ul,
.t-chat__text .cherry ol,
.t-chat__text__markdown .cherry ul,
.t-chat__text__markdown .cherry ol {
  margin: 4px 0 !important;
}

.t-chat__text .cherry li,
.t-chat__text__markdown .cherry li {
  margin: 2px 0 !important;
}

.t-chat__text .cherry h1,
.t-chat__text .cherry h2,
.t-chat__text .cherry h3,
.t-chat__text .cherry h4,
.t-chat__text .cherry h5,
.t-chat__text .cherry h6,
.t-chat__text__markdown .cherry h1,
.t-chat__text__markdown .cherry h2,
.t-chat__text__markdown .cherry h3,
.t-chat__text__markdown .cherry h4,
.t-chat__text__markdown .cherry h5,
.t-chat__text__markdown .cherry h6 {
  margin: 8px 0 4px !important;
}

/* Code blocks and ASCII diagrams require fixed-width glyphs and preserved
   whitespace; otherwise their columns cannot line up. */
.t-chat__text .cherry pre,
.t-chat__text__markdown .cherry pre {
  margin: 6px 0 !important;
  font-family: var(--font-family-mono) !important;
  white-space: pre;
}

.t-chat__text .cherry pre code,
.t-chat__text__markdown .cherry pre code {
  font-family: var(--font-family-mono) !important;
  white-space: pre;
}

/* Reasoning text and stage progress share the same compact typography.
   The gap variable reaches paragraphs inside Shadow DOM; exported parts
   cover both the reasoning container and its header. */
.t-chat__item__think__inner,
.t-chat__item__reasoning__text,
.t-chat__item__think__header__content,
t-chat-item::part(t-chat__item__think__inner),
t-chat-item::part(t-chat__item__reasoning__text),
t-chat-item::part(t-chat__item__think__header__content) {
  font-family: "SimHei", "Heiti SC", "Microsoft YaHei",
    "PingFang SC", "Hiragino Sans GB", sans-serif !important;
  font-size: 12px !important;
  line-height: 1.4 !important;
}

/* Keep the reasoning panel header ("思考中") at the same font size as
   the markdown placeholder text ("正在思考...") so both labels read
   at a consistent visual size. */
.t-chat__item__think__header__content,
t-chat-item::part(t-chat__item__think__header__content) {
  font-size: 14px !important;
}

/* ===== Typewriter cursor effect =====
   TDesign Chat 0.7.0 does not have a built-in typewriter animation.
   We simulate it with a blinking cursor appended to the streaming
   AI answer. The cursor appears only while streaming is active
   (status='' + textLoading=true on t-chat-list). */
@keyframes ai-typewriter-cursor {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}

/* The cursor is appended to the last markdown block of the AI
   answer while streaming. We use a CSS ::after pseudo-element on
   the chat item container. */
.t-chat__item--assistant .t-chat__detail .t-chat__text__markdown::after {
  content: "";
  display: inline-block;
  width: 2px;
  height: 1em;
  margin-left: 2px;
  vertical-align: text-bottom;
  background-color: currentColor;
  animation: ai-typewriter-cursor 0.8s step-end infinite;
}

/* Hide the cursor when streaming is complete. We rely on the
   fact that t-chat-list sets status="pending" on the last item
   while textLoading=true. When textLoading goes false, the
   pending status is removed and the cursor disappears. */

.t-chat__item--assistant:not([data-status="pending"]) .t-chat__text__markdown::after {
  display: none;
}
</style>

<style scoped>
.message-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 4px 0;
  opacity: 0.6;
  transition: opacity 0.2s;
  /* Inherit the width of whatever container TDesign places us in;
     the deep rules below ensure that container matches the bubble. */
  width: 100%;
  box-sizing: border-box;
}

/*
 * Align the actionbar's width AND horizontal position with the
 * chat bubble above it.
 *
 * TDesign Chat 0.7.0 renders each row as:
 *
 *   .t-chat__item
 *     └── .t-chat__item__main        (flex column; width: 100%)
 *           ├── .t-chat__item__content--base   (the bubble itself,
 *           │                                   sized by content
 *           │                                   via fit-content)
 *           └── [slot="actionbar"]   (our #actions slot; default
 *                                     width: 100% of __main, NOT
 *                                     of the bubble)
 *
 * The fix is two-fold:
 *
 * 1. Make the actionbar wrapper match the bubble's width exactly.
 *    Because both content and actionbar are siblings inside __main,
 *    they share the same alignment context (left for assistant, right
 *    for user). `width: fit-content` would shrink the bar to its
 *    buttons; using `width: auto` + `align-self: inherit` lets the
 *    bar inherit the bubble's width instead.
 *
 * 2. Force `align-self: inherit` on the actionbar so it copies the
 *    bubble's cross-axis alignment (flex-start for assistant rows,
 *    flex-end for user rows). Combined with (1) this puts the
 *    actionbar directly under the bubble, exactly matching its
 *    width and position.
 */
:deep([slot="actionbar"]),
:deep(.t-chat__actions),
:deep(.t-chat__actionbar) {
  /* The exact pixel width is written inline by _syncActionbarWidths()
     (ResizeObserver on the bubble), because the bubble lives in the
     t-chat-item shadow root and CSS cannot reference its width from
     out here. `fit-content` is only the pre-JS fallback. The bar stays
     a sibling of the bubble inside .t-chat__item__main, so with
     align-self: inherit it also copies the bubble's left/right
     alignment (assistant left, user right). */
  width: fit-content;
  max-width: 100%;
  box-sizing: border-box;
  display: block;
  align-self: inherit;
}


/*
 * The inner .message-actions row uses justify-content: space-between
 * so its left group (icon buttons) and right group (token chip +
 * disclaimer) pin to opposite edges of the actionbar - which after
 * the rules above is the same width as the bubble.
 */

.message-actions:hover {
  opacity: 1;
}

/* Left container: copy / retry / delete icon buttons. */
.message-actions-left {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

/* Center placeholder: three invisible icon-button slots keep the
   left/center/right layout stable across user and assistant rows.
   They are pure spacers (no interactivity, no content). */
.message-actions-center {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: 1;
  justify-content: center;
}

.action-btn-placeholder {
  width: 24px;
  height: 24px;
  visibility: hidden;
  flex-shrink: 0;
}

/* Right container: duration + token-usage chip. */
.message-actions-right {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
  margin-left: auto;
}

/*
 * Per-message token chip (the "↑ 553 ↓ 553" readout under each
 * bubble). Lives inside .message-actions-right, separated from the
 * disclaimer text by the parent's 12px gap.
 */
.message-actions .message-token-usage {
  font-size: 11px;
  line-height: 1.4;
  color: var(--td-text-color-placeholder);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/*
 * Per-message wall-clock duration chip ("8.2s"), sits next to the
 * token usage. Same muted styling as the token chip so the action bar
 * reads as one continuous metadata strip.
 */
.message-actions .message-duration {
  font-size: 11px;
  line-height: 1.4;
  color: var(--td-text-color-placeholder);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/* Tooltip content blocks: compact, left-aligned, one line per fact. */
.token-usage-tooltip,
.duration-tooltip {
  font-size: 12px;
  line-height: 1.6;
  text-align: left;
  white-space: nowrap;
}

.ai-agent-chat {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--td-bg-color-container);
  /* Anchor the drag-over overlay so it covers the whole chat area
     without affecting layout. */
  position: relative;
}

/*
 * Drag-over overlay shown while the user drags a file over the chat
 * panel. Sits above all chat content with a subtle backdrop blur.
 */
.ai-agent-drag-overlay {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.35);
  backdrop-filter: blur(4px);
  pointer-events: none; /* let the drop bubble to the parent */
  border: 2px dashed var(--td-brand-color);
  border-radius: 6px;
  margin: 8px;
}

.ai-agent-drag-overlay .drag-overlay-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: #fff;
  font-size: 14px;
  font-weight: 500;
}

/*
 * Main column wrapper: wraps messages + input so the floating
 * edge-toggle can position itself against the chat area's left edge
 * via `position: absolute` on the nearest positioned ancestor.
 */
.ai-agent-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  position: relative;
}

/*
 * Floating edge toggle for the session-history panel. Mirrors the
 * global sidebar edge toggle (see layout/index.vue): a 20x36px
 * rounded button straddling the LEFT edge of the chat area, with a
 * chevron that flips direction based on the panel's open state.
 *
 * We use absolute positioning (not a separate flex column) so the
 * button never claims layout space - the chat and input areas stay
 * full-width regardless of the panel's open state.
 */
.ai-agent-edge-toggle {
  position: absolute;
  top: 50%;
  left: 0;
  transform: translateY(-50%);
  z-index: 11;

  width: 20px;
  height: 36px;
  padding: 0;
  border: none;
  border-radius: 0 4px 4px 0;
  /* Semi-transparent by default so the button doesn't fight with the
     chat content underneath; full opacity on hover. */
  background: rgba(0, 0, 0, 0.18);
  color: rgba(255, 255, 255, 0.85);
  cursor: pointer;

  display: inline-flex;
  align-items: center;
  justify-content: center;

  box-shadow: 1px 0 4px rgba(0, 0, 0, 0.08);
  backdrop-filter: blur(4px);
  transition: background-color 0.2s, color 0.2s;
}

.ai-agent-edge-toggle:hover,
.ai-agent-edge-toggle:focus-visible {
  background: var(--td-brand-color);
  color: #fff;
  outline: none;
}

.ai-agent-edge-toggle.is-open {
  background: rgba(0, 0, 0, 0.32);
  color: #fff;
}

.ai-agent-edge-toggle.is-open:hover,
.ai-agent-edge-toggle.is-open:focus-visible {
  background: var(--td-brand-color);
  color: #fff;
}

.ai-agent-messages {
  flex: 1;
  min-height: 0;
  overflow: hidden; /* t-chat-list owns its own scroll */
  display: flex;
  flex-direction: column;
  /* Anchor the floating edge-toggle button to this container so
     `top: 50%` centers it against the messages area only (not the
     full panel including the input below). */
  position: relative;
}

.ai-agent-messages :deep(.t-chat-list) {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px;
  /* Shrink the gap BETWEEN turns: these variables drive
     t-chat__inner's margin-bottom and the content--base
     padding-top inside the chat Shadow DOM (CSS variables
     pierce the shadow boundary). */
  --td-comp-margin-l: 8px;
  --td-comp-paddingTB-xl: 8px;
}

/* Explicit fallback for the light-DOM copies of the same rules. */
.ai-agent-messages :deep(.t-chat__inner) {
  margin-bottom: 8px;
}

.ai-agent-messages :deep(.t-chat__inner .t-chat__content--base) {
  padding-top: 8px;
}

/*
 * Move the "scroll to bottom" floating button from its default
 * bottom-center position to the bottom-right corner of the chat
 * area. TDesign Chat 0.7.0 names the button `t-chat__to-bottom`
 * (NOT `t-chat-list__to-bottom`) and positions it via CSS
 * variables; we override both the variable-driven transform and
 * the literal left/right so the button docks to the right edge.
 */
.ai-agent-messages :deep(.t-chat) {
  --td-chat-list-scroll-button-left: auto;
  --td-chat-list-scroll-button-transform: none;
}
/*
 * Hide t-chat's built-in to-bottom button - we replace it with our
 * own paired scroll controls (top + bottom) so both buttons share
 * the same small semi-transparent style.
 */
.ai-agent-messages :deep(.t-chat__to-bottom) {
  display: none !important;
}

/*
 * Custom scroll-control stack pinned to the bottom-right of the
 * messages area. Two small semi-transparent buttons (top / bottom).
 * Pointer-events only on the buttons themselves so the strip does
 * not block clicks on the chat content underneath.
 */
.ai-agent-scroll-controls {
  position: absolute;
  right: 12px;
  bottom: 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  z-index: 12;
  pointer-events: none;
}

.ai-agent-scroll-controls .scroll-ctrl-btn {
  pointer-events: auto;
  width: 24px;
  height: 24px;
  padding: 0;
  background: rgba(0, 0, 0, 0.18) !important;
  color: rgba(255, 255, 255, 0.85) !important;
  border: none !important;
  backdrop-filter: blur(4px);
  border-radius: 4px;
  /* 50% opacity by default so the buttons stay subtle against the
     chat content; full opacity returns on hover for discoverability. */
  opacity: 0.5;
  transition: background 0.15s, color 0.15s, opacity 0.15s;
}

.ai-agent-scroll-controls .scroll-ctrl-btn:hover {
  background: var(--td-brand-color) !important;
  color: #fff !important;
  opacity: 1;
}

/*
 * Pull the user bubble (right-aligned) slightly inward so it doesn't
 * kiss the right edge of the floating window. TDesign renders user
 * messages with a `t-chat__item--user` modifier on the bubble root;
 * nudge it left by the same 8px the assistant bubble gets from the
 * avatar gutter.
 */
.ai-agent-messages :deep(.t-chat-list .t-chat__item--user) {
  margin-right: 8px;
}

.ai-agent-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.ai-agent-user-avatar {
  display: block;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  object-fit: cover;
}

/* MCP tool execution trace attached to each assistant answer. */
.mcp-tool-trace {
  width: 100%;
  max-width: 640px;
  margin: 4px 0 8px;
  color: var(--td-text-color-secondary);
  font-size: 12px;
  text-align: left;
}

.mcp-tool-trace > summary,
.mcp-tool-item > summary {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  list-style: none;
  user-select: none;
}

.mcp-tool-trace > summary::-webkit-details-marker,
.mcp-tool-item > summary::-webkit-details-marker {
  display: none;
}

.mcp-tool-trace > summary::before,
.mcp-tool-item > summary::before {
  content: '▸';
  color: var(--td-text-color-placeholder);
  transition: transform 0.15s;
}

.mcp-tool-trace[open] > summary::before,
.mcp-tool-item[open] > summary::before {
  transform: rotate(90deg);
}

.mcp-tool-trace-summary {
  width: max-content;
  padding: 2px 0;
}

.mcp-tool-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 6px;
}

.mcp-tool-item {
  overflow: hidden;
  border: 1px solid var(--td-component-border);
  border-radius: 8px;
  background: var(--td-bg-color-secondarycontainer);
}

.mcp-tool-summary {
  min-width: 0;
  padding: 7px 9px;
}

.mcp-tool-status-dot {
  width: 7px;
  height: 7px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--td-text-color-placeholder);
}

.mcp-tool-status-dot.is-running {
  background: var(--td-brand-color);
  animation: mcp-tool-pulse 1.2s infinite;
}

.mcp-tool-status-dot.is-success {
  background: var(--td-success-color);
}

.mcp-tool-status-dot.is-error {
  background: var(--td-error-color);
}

.mcp-tool-name {
  min-width: 0;
  color: var(--td-text-color-primary);
  font-size: 12px;
  overflow-wrap: anywhere;
  word-break: break-all;
  text-align: left;
}

.mcp-tool-duration {
  flex-shrink: 0;
  margin-left: auto;
  color: var(--td-text-color-placeholder);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.mcp-tool-details {
  padding: 0 9px 9px 29px;
}

.mcp-tool-call-id {
  margin-bottom: 6px;
  color: var(--td-text-color-placeholder);
  font-size: 11px;
  overflow-wrap: anywhere;
  text-align: left;
}

.mcp-tool-section-title {
  margin: 6px 0 3px;
  color: var(--td-text-color-secondary);
  font-weight: 600;
}

.mcp-tool-payload {
  max-height: 220px;
  margin: 0;
  padding: 8px;
  overflow: auto;
  border: 1px solid var(--td-component-border);
  border-radius: 6px;
  background: var(--td-bg-color-container);
  color: var(--td-text-color-primary);
  font-size: 11px;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  word-break: break-word;
  text-align: left;
}

.mcp-tool-error {
  color: var(--td-error-color);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

@keyframes mcp-tool-pulse {
  50% {
    opacity: 0.35;
  }
}

/*
 * Queued messages box. Shown while a previous stream is still in
 * flight and the user has typed additional messages. Grey, subtle,
 * one row per queued message with an individual delete button.
 */
.ai-agent-queue {
  border-top: 1px solid var(--td-component-border);
  background: var(--td-bg-color-secondarycontainer);
  padding: 6px 12px;
  font-size: 12px;
}

.ai-agent-queue-header {
  margin-bottom: 4px;
}

.ai-agent-queue-header .queue-header-label {
  color: var(--td-text-color-placeholder);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.ai-agent-queue-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 4px 8px;
  margin-bottom: 2px;
  background: var(--td-bg-color-container);
  border: 1px solid var(--td-component-border);
  border-radius: 4px;
  color: var(--td-text-color-secondary);
}

.ai-agent-queue-item .queue-item-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ai-agent-queue-item .queue-item-delete {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  color: var(--td-text-color-placeholder);
  cursor: pointer;
  transition: color 0.15s;
}

.ai-agent-queue-item .queue-item-delete:hover {
  color: var(--td-error-color);
}

.rag-disabled-tip {
  font-size: 12px;
  color: var(--td-text-color-placeholder);
  margin-left: 4px;
}

.ai-agent-attachments {
  display: flex;
  gap: 8px;
  padding: 8px 16px;
  border-top: 1px solid var(--td-component-border);
  flex-wrap: wrap;
}

.attachment-preview {
  position: relative;
  width: 80px;
  height: 80px;
}

.attachment-image {
  width: 100%;
  height: 100%;
  border-radius: 4px;
  object-fit: cover;
}

.attachment-remove {
  position: absolute;
  top: -6px;
  right: -6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  background: var(--td-error-color);
  color: #fff;
  border-radius: 50%;
  cursor: pointer;
  transition: transform 0.15s ease;
  /* Sit above the image preview. TDesign's t-image wrapper has
     z-index: 1 by default; we need a higher value so the remove
     button isn't covered when the image renders. */
  z-index: 2;
}

.attachment-remove:hover {
  transform: scale(1.15);
}

.ai-agent-input-area {
  border-top: 1px solid var(--td-component-border);
  padding: 12px;
}

/*
 * Floating mode only: the input toolbar doubles as a drag handle for
 * moving the whole panel (same behaviour as the floating header).
 * Buttons inside keep their own pointer cursor; the move cursor and
 * no-select apply to the toolbar's empty areas.
 */
.ai-agent-input-toolbar.is-draggable {
  cursor: move;
  user-select: none;
}

/*
 * Force the message textarea to a usable minimum height. TDesign's
 * default rows=8 should be enough for ~6 lines, but the line-height
 * inside the chat bubble styles can end up smaller than expected, so
 * we pin a floor of 140px (~5 lines of 14px text at 1.6 line-height
 * plus padding). The textarea is still resizable by the user via
 * TDesign's built-in drag handle.
 */
/*
 * Cap the textarea's minimum height to ~3 lines of 14px text at 1.6
 * line-height plus padding (~22*3 + 16 = 82px). TDesign's autosize
 * `minRows: 3` already does this via inline styles, but the CSS floor
 * guarantees the box never collapses smaller if the autosize engine
 * miscalculates the row height on first paint.
 */
.ai-agent-textarea :deep(.t-textarea__inner) {
  min-height: 84px !important;
  font-size: 14px;
  line-height: 1.6;
}

/*
 * Character counter ("0/8000") overlaid INSIDE the textarea's bottom-
 * right corner instead of occupying its own row below the input. The
 * absolute positioning frees that row's height for the message input;
 * the translucent, non-interactive style keeps the typed text and the
 * caret usable underneath the counter.
 */
.ai-agent-textarea {
  position: relative;
}

.ai-agent-textarea :deep(.t-textarea__info_wrapper) {
  position: absolute;
  right: 12px;
  bottom: 6px;
  pointer-events: none;
}

.ai-agent-textarea :deep(.t-textarea__limit) {
  opacity: 0.5;
}

/*
 * Context-usage donut: small SVG ring + "92.4k / 1.0m" text label,
 * sitting to the LEFT of the stop / send buttons. Replaces the old
 * "↑ X ↓ Y / Z" chip with a visual that makes it obvious how much
 * of the model's context window is already consumed.
 */
.token-usage-donut {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 2px 4px;
  cursor: default;
  user-select: none;
  color: var(--td-text-color-secondary);
}

.token-usage-donut .donut-svg {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
}

.token-usage-donut .donut-track {
  stroke: var(--td-component-border);
}

.token-usage-donut .donut-fill {
  stroke: var(--td-brand-color);
  transition: stroke-dasharray 0.4s ease;
}

.token-usage-donut .donut-text {
  font-size: 9px;
  font-weight: 600;
  fill: var(--td-text-color-primary);
  font-family: inherit;
}

.token-usage-donut .donut-numbers {
  font-size: 11px;
  line-height: 1;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  letter-spacing: 0.2px;
}

.token-usage-donut .donut-divider {
  margin: 0 4px;
  color: var(--td-text-color-placeholder);
}

.token-usage-tooltip {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  line-height: 1.5;
}

.ai-agent-input-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--td-component-border);
  /* Three-container layout: left buttons / center donut / right
     stop+send. The center container claims any free space so the
     two flanking groups keep their natural size. */
  gap: 8px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

/*
 * Middle container: hosts the context-window donut + token stats.
 * Flex-grows to absorb the free space between the left button
 * group and the right stop/send buttons; content is right-aligned
 * so the donut hugs the stop/send buttons on the right edge of
 * the toolbar (per UX feedback).
 */
.toolbar-center {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}

/* Model selector in the left toolbar, right after the clear-session
   button. The dropdown opens on click, never on hover. */
.model-dropdown {
  flex-shrink: 0;
}

.model-selector {
  max-width: 220px;
  color: var(--td-text-color-secondary);
}

.model-selector .model-name {
  display: inline-block;
  max-width: 130px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  vertical-align: middle;
  font-size: 12px;
}

.model-selector .model-chevron,
.reasoning-effort-selector .model-chevron {
  margin-left: 2px;
  font-size: 12px;
}

.reasoning-effort-dropdown {
  flex-shrink: 0;
}

.reasoning-effort-selector {
  padding: 0 4px;
  font-size: 12px;
  white-space: nowrap;
}

/* The dropdown popup is teleported to <body>, so its rules must be
   global. maxColumnWidth on t-dropdown overrides TDesign's 100px item
   cap. The menu grows with content up to 480px; longer names stay on
   one line and use an ellipsis, with details available in the tooltip. */
:global(.model-dropdown-popup .t-dropdown__menu) {
  width: max-content;
  max-width: 480px;
}

:global(.model-dropdown-popup .t-dropdown__item) {
  white-space: nowrap;
}

:global(.model-dropdown-popup .t-dropdown__item-text) {
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

:global(.model-dropdown-popup .model-option-label) {
  display: block;
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Same wide-popup treatment for the reasoning-effort dropdown so
   option labels like "默认（跟随模型配置）" are never clipped by
   TDesign's default 100px maxColumnWidth. */
:global(.reasoning-effort-dropdown-popup .t-dropdown__menu) {
  width: max-content;
  max-width: 480px;
}

:global(.reasoning-effort-dropdown-popup .t-dropdown__item) {
  white-space: nowrap;
}

:global(.reasoning-effort-dropdown-popup .t-dropdown__item-text) {
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

/* Icon buttons in the toolbar */
.toolbar-left :deep(.t-button),
.toolbar-right :deep(.t-button) {
  color: var(--td-text-color-secondary);
  transition: color 0.2s, background 0.2s;
}

.toolbar-left :deep(.t-button:hover),
.toolbar-right :deep(.t-button:hover) {
  color: var(--td-brand-color);
  background: var(--td-bg-color-container-hover);
}

/* Active state for the RAG toggle */
.toolbar-left :deep(.t-button.is-active) {
  color: var(--td-brand-color);
  background: var(--td-brand-color-light);
}

/* Disabled state */
.toolbar-left :deep(.t-button.is-disabled) {
  color: var(--td-text-color-disabled);
  cursor: not-allowed;
}

.edit-question-tip,
.edit-question-attachments {
  margin-bottom: 8px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--td-text-color-secondary);
}

.edit-question-attachments {
  color: var(--td-brand-color);
}

/*
 * Single AI disclaimer between the message list and input area.
 * Deliberately low-contrast, centered and non-interactive.
 */
.ai-agent-disclaimer {
  flex-shrink: 0;
  padding: 6px 12px;
  font-size: 11px;
  line-height: 1.4;
  color: var(--td-text-color-placeholder);
  text-align: center;
  user-select: none;
  pointer-events: none;
  white-space: nowrap;
}
</style>
