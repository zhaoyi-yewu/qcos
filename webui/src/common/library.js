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

export function getJobStatus(job_status) {
  const jobMap = {
    'UNKNOWN': '未知',
    'QUEUED': '排队中',
    'RUNNING': '运行中',
    'FAILED': '失败',
    'COMPLETED': '已完成',
    'CANCELLING': '取消中',
    'CANCELLED': '已取消',
    'DELETING': '删除中',
    'DELETED': '已删除'
  }
  return jobMap[job_status] || ''
}

export function getJobStatusTag(jobStatus) {
  const statusMap = {
    'UNKNOWN': 'info',
    'QUEUED': 'warning',
    'RUNNING': 'success',
    'FAILED': 'danger',
    'COMPLETED': 'primary',
    'CANCELLING': 'info',
    'CANCELLED': 'info',
    'DELETING': 'info',
    'DELETED': 'info'
  }
  return statusMap[jobStatus] || 'info'
}

export function getStatus(deviceStatus) {
  const statusMap = {
    'online': '在线',
    'offline': '离线',
    'busy': '繁忙',
    'disconnected': '断连',
    'calibrating': '校准',
    'maintain': '维护',
    'unknown': '未知'
  }
  return statusMap[deviceStatus] || ''
}

/**
 * Get device status display text with manual/auto indicator.
 *
 * @param {string} deviceStatus - device status string
 * @param {boolean} isManual - whether the status is manually set
 * @returns {string} e.g. "在线 [自动]" or "离线 [手动]"
 */
export function getDeviceStatusDisplay(deviceStatus, isManual) {
  const statusText = getStatus(deviceStatus)
  if (!statusText) {
    return ''
  }
  const modeText = isManual ? '手动' : '自动'
  return `${statusText} [${modeText}]`
}

export function getEnable(enable) {
  return enable ? '开启' : '关闭'
}

export function getCircuitAggregation(circuitAggregation) {
  if (circuitAggregation === 'internal') {
    return '作业内并行'
  } else if (circuitAggregation === 'external') {
    return '多作业并行'
  }
  return '无(串行)'
}

export function getResultsFetchMode(resultsFetchMode) {
  const resultsFetchModeMap = {
    'sync': '同步',
    'async': '异步'
  }
  return resultsFetchModeMap[resultsFetchMode] || '-'
}

export function convertDate(dateStr) {
  if (!dateStr) {
    return '-'
  }
  const date = new Date(dateStr)
  const base = new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  }).format(date)
  // append sub-second precision from the original string
  const match = String(dateStr).match(/\.(\d+)/)
  if (match) {
    return `${base}.${match[1]}`
  }
  return base
}

export function customColorMethod(percentage) {
  if (percentage < 30) {
    return '#909399'
  }
  if (percentage < 70) {
    return '#e6a23c'
  }
  return '#67c23a'
}

export function getDeviceStatusTagType(status) {
  const statusMap = {
    'online': 'success',
    'offline': 'info',
    'busy': 'warning',
    'disconnected': 'danger',
    'calibrating': 'warning',
    'maintain': 'warning',
    'unknown': 'info'
  }
  return statusMap[status] || 'info'
}

export function getTechTypeName(versionData, techType) {
  if (!versionData || !versionData.capabilities || !versionData.capabilities.tech_types) {
    return '-'
  }
  if (!techType) {
    return '-'
  }
  const techTypes = versionData.capabilities.tech_types
  if (!techTypes[techType]) {
    return '-'
  }
  return techTypes[techType].alias_name || '-'
}

export function isEmptyStr(value) {
  if (value === null) {
    return true
  }
  if (typeof value === 'string') {
    if (value.trim() === '') {
      return true
    }
  }
  return false
}

export function isEmptyObj(value) {
  return Object.prototype.toString.call(value) === '[object Object]' &&
    Object.keys(value).length === 0
}

export function readMultiFiles(fileList) {
  const fileContents = []
  fileList.forEach(fileObj => {
    const promise = new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = (e) => {
        resolve(
          {
            'fileName': fileObj.name,
            'content': e.target.result
          }
        )
      }
      reader.onerror = () => {
        reject(new Error(`读取文件: ${fileObj.name} 失败: ${reader.error.message}`))
      }
      reader.readAsText(fileObj.raw)
    })
    fileContents.push(promise)
  })
  return Promise.all(fileContents)
}

export function log(item) {
  console.log(item)
}

export function getFileExtension(fileName) {
  if (!fileName) return null
  const lastDotIndex = fileName.lastIndexOf('.')
  if (lastDotIndex <= 0) return null
  return fileName.slice(lastDotIndex + 1).toLowerCase()
}

export function readCsv(fileContent) {
  const lineList = []
  const lines = fileContent.split(/\r\n|\n/).filter(line => line.trim() !== '')
  for (let i = 0; i < lines.length; i++) {
    lineList.push(lines[i].split(/,/).map(item => {
      const trimmed = item.trim()
      return trimmed ? parseInt(trimmed, 10) : null
    }).filter(item => item !== null))
  }
  return JSON.stringify(lineList)
}

export function qasmParser(fileName, fileContent) {
  // 无需转换格式
  return fileContent
}

export function quboParser(fileName, fileContent) {
  const extName = getFileExtension(fileName)
  if (extName === 'csv') {
    fileContent = readCsv(fileContent)
  }
  return JSON.parse(fileContent)
}

export function filterDevices(versionData, devicesDetails, filter) {
  const devices = {}
  const capabilities = versionData && versionData.capabilities
  if (!capabilities) {
    return devices
  }
  const transpilers = capabilities['transpilers'] || {}
  const drivers = capabilities['drivers'] || {}
  const driverTranspilerMappings = capabilities['driver_transpiler_mappings'] || {}
  for (const deviceName in devicesDetails) {
    let addDevice = false
    const device = devicesDetails[deviceName]
    const aliasName = device['alias_name']
    const driverName = device['driver_name']
    const status = device['status']
    const enable = device['enable']
    if (filter && filter['enable'] && !enable) {
      continue
    }
    const driver = drivers[driverName]
    const enableTranspiler = driver['enable_transpiler']
    let filteredTranspilerNames = null
    if (enableTranspiler) {
      const transpilerNames = driverTranspilerMappings[driverName]
      filteredTranspilerNames = []
      for (let i = 0; i < transpilerNames.length; i++) {
        const transpilerName = transpilerNames[i]
        const transpiler = transpilers[transpilerName]
        const supportedCodeTypes = transpiler['supported_code_types']
        let found = true
        if (filter && filter['code_types']) {
          found = filter['code_types'].some(r => supportedCodeTypes.includes(r))
        }
        if (found) {
          const transpilerAliasName = transpiler['alias_name']
          filteredTranspilerNames.push({
            'name': transpilerName,
            'alias_name': transpilerAliasName
          })
          addDevice = true
        }
      }
    } else {
      let found = true
      if (filter && filter['code_types']) {
        const supportedCodeTypes = driver['supported_code_types']
        found = filter['code_types'].some(r => supportedCodeTypes.includes(r))
      }
      if (found) {
        addDevice = true
      }
    }
    if (addDevice) {
      devices[deviceName] = {
        'alias_name': aliasName,
        'status': status,
        'enable': enable,
        'transpilers': filteredTranspilerNames
      }
    }
  }
  return devices
}

export function getTaskCompletedTimeDisplay(job_status, end_date) {
  switch (job_status) {
    case 'FAILED':
      return '-'
    case 'CANCELLED':
      return '-'
    case 'COMPLETED':
      return convertDate(end_date)
    default:
      return '任务计算未完成，暂无数据'
  }
}

export function getResultsPrettyPrint(result, codeType) {
  const displayResults = {}
  if (codeType === 'qubo') {
    displayResults['result'] = getQuboResultsPrettyPrint(result['results'])
  } else {
    displayResults['result'] = JSON.stringify(result['results'], null, 2)
  }
  displayResults['num_qubits'] = result['num_qubits']
  if (result['profiling'] && !isEmptyObj(result['profiling'])) {
    displayResults['profiling'] = JSON.stringify(result['profiling'], null, 2)
  } else {
    displayResults['profiling'] = '未打开'
  }
  if ('error' in result) {
    displayResults['error'] = result['error']
  }
  return displayResults
}

export function getQuboPrettyPrint(code) {
  let displayCodes = []
  for (let i = 0; i < code.length; i++) {
    displayCodes.push(JSON.stringify(code[i]))
  }
  displayCodes = JSON.stringify(displayCodes, null, 2)
  displayCodes = displayCodes.replace(/"/g, '')
  return displayCodes
}

export function getQuboResultsPrettyPrint(result) {
  let displayCodes = []
  if (!result) {
    return displayCodes
  }
  for (let i = 0; i < result.length; i++) {
    const _result = result[i]
    const newResult = {}
    for (const key in _result) {
      const value = _result[key]
      if (key === 'solutionVector') {
        newResult[key] = JSON.stringify(value)
      } else {
        newResult[key] = value
      }
    }
    displayCodes.push(newResult)
  }
  displayCodes = JSON.stringify(displayCodes, null, 2)
  displayCodes = displayCodes.replace(/"\[/g, '[')
  displayCodes = displayCodes.replace(/\]"/g, ']')
  return displayCodes
}

export function getJobSourceContent(sourceCode, codeType) {
  const codeList = []
  for (let i = 0; i < sourceCode.length; i++) {
    codeList.push(`代码[${i}]:`)
    if (codeType === 'qubo') {
      codeList.push(getQuboPrettyPrint(sourceCode[i]))
    } else {
      codeList.push(sourceCode[i])
    }
  }
  return codeList.join('\n')
}

/**
 * Build the display list of a job's source code entries. Accepts the raw
 * source_code field (array or JSON string) and returns one entry per
 * code segment; qubo sources are pretty-printed for display.
 *
 * @param {Array|string} sourceCode - raw source_code from the job detail
 * @param {string} codeType - job code type (qasm/qubo/...)
 * @returns {Array<{name: string, code: string}>} display entries
 */
export function getJobSourceList(sourceCode, codeType) {
  if (!sourceCode) {
    return []
  }
  let parsed = sourceCode
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return [{ name: '代码[0]', code: parsed }]
    }
  }
  if (!Array.isArray(parsed)) {
    return []
  }
  return parsed.map((code, i) => ({
    name: `代码[${i}]`,
    code: codeType === 'qubo' ? getQuboPrettyPrint(code) : code
  }))
}

export function getJobResultsContent(results, codeType) {
  const resultsList = []
  if (results == null) {
    return resultsList
  }
  for (let i = 0; i < results.length; i++) {
    resultsList.push(getResultsPrettyPrint(results[i], codeType))
  }
  return resultsList
}

/**
 * Normalise user-supplied JSON text before passing it to JSON.parse.
 *
 * Users frequently copy-paste JSON from chat messages, Office documents
 * or Chinese IME input, which silently replaces ASCII punctuation with
 * full-width / smart-quote variants that JSON.parse rejects. This helper
 * converts the common culprits back to their ASCII form so that inputs
 * like `{"a": 1}` (with curly quotes) still parse correctly.
 *
 * @param {string} text raw user input
 * @returns {string} normalised text safe for JSON.parse
 */
export function normalizeJsonInput(text) {
  if (typeof text !== 'string') return text
  return text
    // strip BOM and zero-width characters that often sneak in via copy-paste
    // (written as unicode escapes to avoid irregular-whitespace lint errors)
    .replace(/^\uFEFF/, '')
    .replace(/\u200B|\u200C|\u200D|\u2060/g, '')
    // curly/smart double quotes -> plain "
    .replace(/[“”„‟]/g, '"')
    // curly/smart single quotes -> plain '
    .replace(/[‘’‚‛]/g, "'")
    // full-width ASCII variants (Ｕ＋ＦＦ０１－ＦＦ５Ｅ) -> ASCII
    .replace(/[！-～]/g, ch => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    // full-width space -> regular space
    .replace(/\u3000/g, ' ')
    .trim()
}

/**
 * Pin a centered Element Plus dialog before native bottom-right resizing.
 * Keeping any existing drag translation avoids a position jump after the
 * dialog has already been moved by its header.
 *
 * @param {MouseEvent} event - mousedown event captured on the dialog
 */
export function pinDialogForResize(event) {
  const dialog = event.currentTarget
  if (!(dialog instanceof HTMLElement) || !dialog.classList.contains('el-dialog')) return
  if (dialog.style.position === 'fixed') return

  const rect = dialog.getBoundingClientRect()
  const handleSize = 20
  const onResizeHandle = event.clientX >= rect.right - handleSize &&
    event.clientX <= rect.right && event.clientY >= rect.bottom - handleSize &&
    event.clientY <= rect.bottom
  if (!onResizeHandle) return

  const transform = window.getComputedStyle(dialog).transform
  const matrix = transform.match(/^matrix\(([^)]+)\)$/)
  const values = matrix ? matrix[1].split(',').map(Number) : []
  const offsetX = values.length === 6 ? values[4] : 0
  const offsetY = values.length === 6 ? values[5] : 0
  dialog.style.position = 'fixed'
  dialog.style.left = `${rect.left - offsetX}px`
  dialog.style.top = `${rect.top - offsetY}px`
  dialog.style.width = `${rect.width}px`
  dialog.style.height = `${rect.height}px`
  dialog.style.margin = '0'
}

/**
 * Check whether a string is safe to emit as a YAML plain scalar. The
 * check is intentionally conservative: anything suspicious falls back to
 * a JSON-style double-quoted scalar, which is valid YAML 1.2.
 *
 * @param {string} value - string to check
 * @returns {boolean} true when the string can be emitted unquoted
 */
function isYamlPlainSafe(value) {
  if (value === '') return false
  // reserved words that would be parsed as non-string scalars
  if (/^(null|~|true|false|yes|no|on|off)$/i.test(value)) return false
  // numeric-looking strings would be parsed as numbers
  if (/^-?\d+(\.\d+)?([eE][+-]?\d+)?$/.test(value)) return false
  return /^[A-Za-z0-9_][A-Za-z0-9_./-]*$/.test(value)
}

/**
 * Format a string as a YAML scalar. Multi-line strings use the literal
 * block scalar `|-` for readability; other unsafe strings fall back to
 * JSON-style double-quoted scalars (valid in YAML 1.2). Every emitted
 * line, including the first one, carries `indent` leading spaces.
 *
 * @param {string} value - string to format
 * @param {number} indent - indentation level of the owning node
 * @returns {string} YAML scalar text
 */
function formatYamlString(value, indent) {
  const pad = ' '.repeat(indent)
  // block scalars without any non-blank content line parse back as an
  // empty string, and carriage returns would be normalised away inside
  // block scalars, so both cases stay on the exact JSON-quoted path
  if (value.includes('\n') && !value.includes('\r') && value.trim() !== '') {
    const bodyPad = ' '.repeat(indent + 2)
    // pick the chomping indicator that preserves trailing newlines:
    // |- strips them, | keeps exactly one, |+ keeps them all
    let chomping = '|-'
    let bodyLines = value.split('\n')
    if (value.endsWith('\n')) {
      chomping = value.endsWith('\n\n') ? '|+' : '|'
      bodyLines = bodyLines.slice(0, -1)
    }
    let body = bodyLines.map(line => (line ? bodyPad + line : '')).join('\n')
    // a trailing blank line only exists once it is terminated by a
    // newline of its own, in both clip and keep chomping modes
    if (bodyLines[bodyLines.length - 1] === '') {
      body += '\n'
    }
    return `${pad}${chomping}\n${body}`
  }
  return `${pad}${isYamlPlainSafe(value) ? value : JSON.stringify(value)}`
}

/**
 * Serialise plain JSON-compatible data (objects, arrays, strings,
 * numbers, booleans, null) to YAML text. Used for YAML file exports so
 * the webui does not need an extra dependency for this single feature.
 * Every emitted line, including the first one, carries `indent` leading
 * spaces, which lets callers compose nested structures by slicing the
 * known prefix off the first line.
 *
 * @param {*} value - data to serialise
 * @param {number} indent - current indentation (number of spaces)
 * @returns {string} YAML text
 */
export function dumpYaml(value, indent = 0) {
  const pad = ' '.repeat(indent)
  if (value === null || value === undefined) return `${pad}null`
  if (typeof value === 'number' || typeof value === 'boolean') return `${pad}${value}`
  if (typeof value === 'string') return formatYamlString(value, indent)
  if (Array.isArray(value)) {
    if (value.length === 0) return `${pad}[]`
    return value.map(item => {
      const lines = dumpYaml(item, indent + 2).split('\n')
      const rest = lines.slice(1)
      return `${pad}- ${lines[0].slice(indent + 2)}` +
        (rest.length ? `\n${rest.join('\n')}` : '')
    }).join('\n')
  }
  if (typeof value === 'object') {
    const keys = Object.keys(value)
    if (keys.length === 0) return `${pad}{}`
    return keys.map(key => {
      const yamlKey = isYamlPlainSafe(key) ? key : JSON.stringify(key)
      const lines = dumpYaml(value[key], indent + 2).split('\n')
      if (lines.length === 1) {
        return `${pad}${yamlKey}: ${lines[0].slice(indent + 2)}`
      }
      return `${pad}${yamlKey}:\n${lines.join('\n')}`
    }).join('\n')
  }
  // functions, symbols and other non-JSON types are not expected in
  // export payloads; degrade to their string form instead of crashing
  return `${pad}${JSON.stringify(String(value))}`
}

/**
 * Build the structured job detail object used by JSON/YAML exports;
 * source_code is parsed back into an array when it was stored as a JSON
 * string.
 *
 * @param {object} detail - job detail record
 * @returns {object} export-ready detail
 */
function buildJobExportData(detail) {
  const data = { ...detail }
  if (typeof data.source_code === 'string') {
    try {
      data.source_code = JSON.parse(data.source_code)
    } catch {
      // keep the raw string when it is not valid JSON
    }
  }
  return data
}

/**
 * Build the two-column key/value CSV export text covering basic info,
 * inputs and outputs.
 *
 * @param {object} detail - job detail record
 * @returns {string} CSV text (CRLF line endings)
 */
function buildJobExportCsv(detail) {
  const escapeCell = value => `"${String(value ?? '').replace(/"/g, '""')}"`
  const rows = [
    ['项目', '值'],
    ['作业ID', detail.job_id],
    ['作业名称', detail.job_name || '未命名'],
    ['作业状态', getJobStatus(detail.job_status)],
    ['代码类型', detail.code_type],
    ['后端设备', detail.backend],
    ['测量次数(shots)', detail.shots],
    ['优先级', detail.job_priority],
    ['运行模式', detail.dry_run ? '模拟运行(dry-run)' : '真实运行'],
    ['提交时间', convertDate(detail.created_at)],
    ['更新时间', convertDate(detail.updated_at)],
    ['完成时间', convertDate(detail.ended_at)],
    ['作业描述', detail.description || '未填写']
  ]
  getJobSourceList(detail.source_code, detail.code_type).forEach((item, index) => {
    rows.push([`输入[${index}]`, item.code])
  })
  getJobResultsContent(detail.results, detail.code_type).forEach((item, index) => {
    if ('error' in item) {
      rows.push([`输出[${index}]错误码`, item.error.code])
      rows.push([`输出[${index}]错误信息`, item.error.message])
    } else {
      rows.push([`输出[${index}]量子比特数`, item.num_qubits || 'N/A'])
      rows.push([`输出[${index}]性能分析(profiling)`, item.profiling])
      rows.push([`输出[${index}]结果`, item.result])
    }
  })
  return rows.map(row => row.map(escapeCell).join(',')).join('\r\n')
}

/**
 * Build the human-readable plain text export covering basic info,
 * inputs and outputs.
 *
 * @param {object} detail - job detail record
 * @returns {string} plain text
 */
function buildJobExportText(detail) {
  const lines = [
    `作业ID: ${detail.job_id}`,
    `作业名称: ${detail.job_name || '未命名'}`,
    `作业状态: ${getJobStatus(detail.job_status)}`,
    `代码类型: ${detail.code_type}`,
    `后端设备: ${detail.backend}`,
    `测量次数(shots): ${detail.shots}`,
    `优先级: ${detail.job_priority}`,
    `运行模式: ${detail.dry_run ? '模拟运行(dry-run)' : '真实运行'}`,
    `提交时间: ${convertDate(detail.created_at)}`,
    `更新时间: ${convertDate(detail.updated_at)}`,
    `完成时间: ${convertDate(detail.ended_at)}`,
    `作业描述: ${detail.description || '未填写'}`,
    '',
    '========== 输入 =========='
  ]
  getJobSourceList(detail.source_code, detail.code_type).forEach(item => {
    lines.push('', `${item.name}:`, item.code)
  })
  lines.push('', '========== 输出 ==========')
  getJobResultsContent(detail.results, detail.code_type).forEach((item, index) => {
    lines.push('', `结果[${index}]:`)
    if ('error' in item) {
      lines.push(`错误码: ${item.error.code}`, `错误信息: ${item.error.message}`)
    } else {
      lines.push(
        `量子比特数: ${item.num_qubits || 'N/A'}`,
        '性能分析(profiling):',
        item.profiling,
        '',
        '结果:',
        item.result
      )
    }
  })
  return lines.join('\n')
}

/**
 * Export a job detail record (basic info + input source code + output
 * results) to a local file.
 *
 * @param {object} detail - job detail record from the details API
 * @param {string} format - json (default) / yaml / csv / txt
 */
export function exportJobDetail(detail, format = 'json') {
  const fileBase = `job-${detail.job_id || 'unknown'}`
  if (format === 'json') {
    downloadTextFile(
      JSON.stringify(buildJobExportData(detail), null, 2),
      `${fileBase}.json`,
      'application/json;charset=utf-8'
    )
  } else if (format === 'yaml') {
    downloadTextFile(
      dumpYaml(buildJobExportData(detail)),
      `${fileBase}.yaml`,
      'text/yaml;charset=utf-8'
    )
  } else if (format === 'txt') {
    downloadTextFile(buildJobExportText(detail), `${fileBase}.txt`)
  } else {
    downloadTextFile(buildJobExportCsv(detail), `${fileBase}.csv`, 'text/csv;charset=utf-8', true)
  }
}

/**
 * Download arbitrary text content as a local file.
 *
 * @param {string} content - file content
 * @param {string} fileName - requested file name (extension kept as-is)
 * @param {string} mimeType - MIME type for the blob
 * @param {boolean} withBom - prepend a UTF-8 BOM (helps Excel open CSV)
 */
export function downloadTextFile(content, fileName, mimeType = 'text/plain;charset=utf-8', withBom = false) {
  const safeName = String(fileName || 'download.txt').replace(/[\\/:*?"<>|]/g, '_')
  // BOM written as a unicode escape to avoid irregular-whitespace lint errors
  const parts = withBom ? ['\uFEFF', content] : [content]
  const blob = new Blob(parts, { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = safeName
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

/**
 * Download QASM source as a local .qasm file.
 *
 * @param {string} source - QASM source text
 * @param {string} fileName - requested file name
 */
export function downloadQasmFile(source, fileName = 'circuit.qasm') {
  const safeName = String(fileName || 'circuit.qasm').replace(/[\\/:*?"<>|]/g, '_')
  const finalName = safeName.endsWith('.qasm') ? safeName : `${safeName}.qasm`
  const blob = new Blob([source], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = finalName
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
