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
  <div class="circuit-composer">
    <div class="composer-toolbar">
      <div class="toolbar-fields">
        <el-input
          v-model="jobName"
          class="job-name-input"
          maxlength="64"
          placeholder="作业名称（可选）"
        />
        <span class="field-label">比特数</span>
        <el-input-number
          v-model="qubitCount"
          :min="1"
          :max="Math.max(maxQubits, qubitCount)"
          size="default"
          @change="onQubitCountChange"
        />
        <span class="field-label">测量次数</span>
        <el-input-number v-model="shots" :min="1" :max="1000000" :step="1000" />
        <el-checkbox v-model="autoMeasure" class="auto-measure">
          自动测量所有比特
        </el-checkbox>
      </div>
      <div class="toolbar-actions">
        <el-select
          v-model="exampleSelection"
          class="example-select"
          placeholder="经典示例"
          aria-label="经典 QASM 示例"
          @change="loadExample"
        >
          <el-option-group
            v-for="group in exampleGroups"
            :key="group.version"
            :label="`OpenQASM ${group.version}`"
          >
            <el-option
              v-for="example in group.examples"
              :key="example.key"
              :label="example.name"
              :value="example.key"
            />
          </el-option-group>
        </el-select>
        <el-button :disabled="!history.length" @click="undo">撤销</el-button>
        <el-button @click="clearCircuit">清空</el-button>
        <el-button
          type="primary"
          :loading="submitting"
          :disabled="!canSubmit"
          :title="runButtonTitle"
          @click="submitCircuit"
        >运行实验</el-button>
      </div>
    </div>

    <div class="composer-body" :style="composerBodyStyle">
      <aside class="gate-palette">
        <div v-for="group in gateGroups" :key="group.title" class="gate-group">
          <div class="gate-group-title">{{ group.title }}</div>
          <div class="gate-group-items">
            <div
              v-for="gate in group.gates"
              :key="gate.gate"
              class="palette-gate"
              :class="[`gate-kind-${gate.kind}`, { 'is-long-label': gate.label.length > 4 }]"
              draggable="true"
              :title="`${gate.label}：拖拽到量子线上，或点击后选择位置`"
              @dragstart="onPaletteDragStart($event, gate)"
              @click="onPaletteClick(gate)"
            >{{ gate.label }}</div>
          </div>
        </div>
        <p class="palette-tip">拖拽量子门到线路格子；点击已放置的门可修改角度、目标比特或删除。</p>
      </aside>

      <div
        class="pane-resizer"
        :class="{ 'is-active': resizingPane === 'palette' }"
        role="separator"
        aria-label="调整量子门面板宽度"
        title="拖动调整量子门面板宽度，双击恢复默认"
        @mousedown="startPaneResize($event, 'palette')"
        @dblclick="paletteWidth = 216"
      />

      <section class="circuit-area">
        <div ref="circuitScroll" class="circuit-scroll" @scroll.passive="onCircuitScroll">
          <div class="circuit-table" :style="{ minWidth: `${92 + columns.length * 64}px` }">
            <div class="circuit-row circuit-header-row">
              <div class="qubit-label" />
              <div
                v-for="(column, colIndex) in columns"
                :key="column.id"
                class="column-header"
              >
                <span>{{ colIndex + 1 }}</span>
                <el-icon
                  v-if="columns.length > 1"
                  class="column-remove"
                  title="删除该列"
                  @click="removeColumn(colIndex)"
                ><Close /></el-icon>
              </div>
              <div class="column-add" title="添加一列" @click="addColumn">
                <el-icon><Plus /></el-icon>
              </div>
            </div>
            <div
              v-if="virtualTopPadding"
              class="circuit-virtual-spacer"
              :style="{ height: `${virtualTopPadding}px` }"
            />
            <div
              v-for="qubit in renderedQubits"
              :key="qubit - 1"
              class="circuit-row"
            >
              <div class="qubit-label">q[{{ qubit - 1 }}] <span>|0⟩</span></div>
              <div
                v-for="(column, colIndex) in columns"
                :key="column.id"
                class="circuit-cell"
                :class="{ 'is-drop-target': dropTarget.col === colIndex && dropTarget.qubit === qubit - 1 }"
                @dragover.prevent="onCellDragOver(colIndex, qubit - 1)"
                @dragleave="onCellDragLeave(colIndex, qubit - 1)"
                @drop.prevent="onCellDrop(colIndex, qubit - 1)"
              >
                <div
                  v-if="qubit === 1 && loopAt(colIndex)"
                  class="loop-block"
                  :class="{ 'is-selected': selectedGateId === loopAt(colIndex).id }"
                  :style="{ height: `${qubitCount * ROW_HEIGHT - 8}px` }"
                  draggable="true"
                  title="QASM3 循环块：拖动移动，点击修改循环范围"
                  @dragstart.stop="onPlacedDragStart($event, colIndex, loopAt(colIndex))"
                  @click.stop="openGateEditor(colIndex, loopAt(colIndex))"
                >
                  <strong>FOR {{ loopAt(colIndex).loop.variable }}</strong>
                  <span>[{{ loopAt(colIndex).loop.range }}]</span>
                  <small>{{ loopSummary(loopAt(colIndex)) }}</small>
                </div>
                <div
                  v-if="barrierAt(colIndex)"
                  class="barrier-segment"
                  title="barrier：阻隔该列，点击可删除"
                  @click.stop="openGateEditor(colIndex, barrierAt(colIndex))"
                />
                <template v-for="gate in gatesStartingAt(colIndex, qubit - 1)" :key="gate.id">
                  <div
                    v-if="gate.qubits.length === 1"
                    class="placed-gate"
                    :class="[`gate-kind-${gateKind(gate.gate)}`, { 'is-selected': selectedGateId === gate.id }]"
                    draggable="true"
                    @dragstart.stop="onPlacedDragStart($event, colIndex, gate)"
                    @click.stop="openGateEditor(colIndex, gate)"
                  >
                    {{ gateLabel(gate) }}
                    <span v-if="gate.params && gate.params.length" class="gate-angle">
                      {{ formatParams(gate.params) }}
                    </span>
                  </div>
                  <div
                    v-else
                    class="multi-gate"
                    :style="multiGateStyle(gate)"
                    @click.stop="openGateEditor(colIndex, gate)"
                  >
                    <div class="multi-gate-wire" />
                    <div
                      v-for="member in multiGateMembers(gate)"
                      :key="member.qubit"
                      class="multi-gate-node"
                      :class="[`gate-kind-${gateKind(gate.gate)}`, { 'is-selected': selectedGateId === gate.id }]"
                      :style="{ top: `${member.offset * ROW_HEIGHT + ROW_HEIGHT / 2}px` }"
                      draggable="true"
                      @dragstart.stop="onPlacedDragStart($event, colIndex, gate)"
                    >
                      <span v-if="member.role === 'control'" class="control-dot" />
                      <span v-else-if="member.role === 'swap'" class="swap-mark">×</span>
                      <span v-else class="target-box">{{ member.label }}</span>
                    </div>
                  </div>
                </template>
              </div>
            </div>
            <div
              v-if="virtualBottomPadding"
              class="circuit-virtual-spacer"
              :style="{ height: `${virtualBottomPadding}px` }"
            />
          </div>
        </div>
        <div class="circuit-footer">
          <span>共 {{ gateCount }} 个量子门 · {{ columns.length }} 列 · 设备可用比特 {{ maxQubits }} 个</span>
          <span v-if="!supportsQasmVersion" class="submit-hint">
            该设备驱动不支持 OpenQASM {{ qasmVersion }}，无法提交图形化线路
          </span>
          <span v-else-if="!fitsDevice" class="submit-hint">
            线路需要 {{ qubitCount }} 个比特，设备仅支持 {{ maxQubits }} 个，可编辑但不能提交
          </span>
          <span v-else-if="!canSubmit" class="submit-hint">当前设备不可提交作业（需启用且在线），仍可编排并复制代码</span>
        </div>
      </section>

      <div
        class="pane-resizer"
        :class="{ 'is-active': resizingPane === 'qasm' }"
        role="separator"
        aria-label="调整代码编辑器宽度"
        title="拖动调整代码编辑器宽度，双击恢复默认"
        @mousedown="startPaneResize($event, 'qasm')"
        @dblclick="qasmWidth = 400"
      />

      <aside class="qasm-panel">
        <div class="qasm-panel-header">
          <el-select
            v-model="qasmVersion"
            class="qasm-version-select"
            size="small"
            aria-label="OpenQASM 版本"
          >
            <el-option label="OpenQASM 2.0" value="2.0" :disabled="hasLoops" />
            <el-option label="OpenQASM 3.0" value="3.0" />
          </el-select>
          <el-button
            size="small"
            type="primary"
            :plain="!editorDirty"
            :disabled="!editorDirty"
            title="解析编辑器中的 QASM 并重建左侧线路"
            @click="applyEditorToCircuit"
          >同步到线路</el-button>
          <el-button
            size="small"
            :disabled="!editorDirty"
            title="丢弃编辑器修改，按当前线路重新生成代码"
            @click="resetEditorCode"
          >重新生成</el-button>
          <el-button class="copy-code-button" link type="primary" @click="copyQasm">复制代码</el-button>
        </div>
        <monaco-editor
          :value="editorCode"
          model-path="circuit-composer.qasm"
          language="qasm"
          theme="qasm-light"
          :options="composerEditorOptions"
          class="qasm-monaco"
          show-edit-actions
          @change="onEditorChange"
          @save="saveDraft"
          @save-as="saveAsFile"
          @open="openQasmFile"
        />
      </aside>
    </div>

    <el-dialog
      v-model="editorVisible"
      :title="editingGate ? `门属性：${gateLabel(editingGate)}` : '门属性'"
      width="420px"
      append-to-body
      align-center
      :close-on-click-modal="false"
      @close="onEditorClosed"
    >
      <template v-if="editingGate">
        <el-form label-width="96px">
          <el-form-item
            v-for="(param, index) in editingParams"
            :key="param"
            :label="`角度 ${param}`"
          >
            <el-input-number v-model="editingGate.params[index]" :min="-360" :max="360" :step="15" />
            <span class="angle-unit">度（°）</span>
            <div class="angle-presets">
              <el-button
                v-for="preset in anglePresets"
                :key="preset"
                size="small"
                @click="editingGate.params[index] = preset"
              >{{ preset }}°</el-button>
            </div>
          </el-form-item>
          <template v-if="editingGate.gate === 'loop'">
            <el-form-item label="循环变量">
              <el-input v-model="editingGate.loop.variable" />
            </el-form-item>
            <el-form-item label="循环范围">
              <el-input v-model="editingGate.loop.range" placeholder="例如 0:49999" />
            </el-form-item>
            <el-form-item label="循环体">
              <el-input
                :model-value="editingGate.loop.bodySource.trim()"
                type="textarea"
                :rows="5"
                readonly
              />
            </el-form-item>
          </template>
          <template v-if="editingGate.qubits.length > 1">
            <el-form-item
              v-for="(qubit, index) in editingGate.qubits"
              :key="`qubit-${index}`"
              :label="qubitRoleLabel(editingGate, index)"
            >
              <el-select v-model="editingGate.qubits[index]">
                <el-option
                  v-for="q in qubitOptions"
                  :key="q"
                  :label="`q[${q}]`"
                  :value="q"
                  :disabled="editingGate.qubits.some((value, other) => other !== index && value === q)"
                />
              </el-select>
            </el-form-item>
          </template>
          <el-form-item v-if="editingGate.gate === 'barrier'" label="作用范围">
            <span>全部 {{ qubitCount }} 个量子比特</span>
          </el-form-item>
          <el-form-item label="所在位置">
            <span>第 {{ editingColumn + 1 }} 列</span>
          </el-form-item>
        </el-form>
      </template>
      <template #footer>
        <el-button type="danger" plain @click="deleteEditingGate">删除该门</el-button>
        <el-button @click="dismissGateEditor">取消</el-button>
        <el-button type="primary" @click="finishGateEdit">完成</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { Close, Plus } from '@element-plus/icons-vue'
import { submitJob } from '@/api/job'
import { downloadQasmFile } from '@/common/library'
import MonacoEditor from '@/components/MonacoEditor/index.vue'

const ROW_HEIGHT = 52

// Gate catalogue: kind drives the colour, qubits is the arity, params holds
// the editable angle names (values are stored in degrees), target is the
// label rendered on the target node of controlled gates.
const GATE_GROUPS = [
  {
    title: '单比特门',
    gates: [
      { gate: 'h', label: 'H', kind: 'single', qubits: 1 },
      { gate: 'x', label: 'X', kind: 'single', qubits: 1 },
      { gate: 'y', label: 'Y', kind: 'single', qubits: 1 },
      { gate: 'z', label: 'Z', kind: 'single', qubits: 1 },
      { gate: 'i', label: 'I', kind: 'single', qubits: 1 },
      { gate: 's', label: 'S', kind: 'single', qubits: 1 },
      { gate: 'sdg', label: 'S†', kind: 'single', qubits: 1 },
      { gate: 't', label: 'T', kind: 'single', qubits: 1 },
      { gate: 'tdg', label: 'T†', kind: 'single', qubits: 1 },
      { gate: 'sx', label: '√X', kind: 'single', qubits: 1 }
    ]
  },
  {
    title: '单比特参数门',
    gates: [
      { gate: 'rx', label: 'Rx', kind: 'param', qubits: 1, params: ['θ'], angles: [90] },
      { gate: 'ry', label: 'Ry', kind: 'param', qubits: 1, params: ['θ'], angles: [90] },
      { gate: 'rz', label: 'Rz', kind: 'param', qubits: 1, params: ['θ'], angles: [90] },
      { gate: 'p', label: 'P', kind: 'param', qubits: 1, params: ['λ'], angles: [90] },
      { gate: 'u2', label: 'U2', kind: 'param', qubits: 1, params: ['φ', 'λ'], angles: [90, 90] },
      { gate: 'u3', label: 'U3', kind: 'param', qubits: 1, params: ['θ', 'φ', 'λ'], angles: [90, 90, 90] }
    ]
  },
  {
    title: '双比特门',
    gates: [
      { gate: 'cx', label: 'CX', kind: 'double', qubits: 2, target: 'X' },
      { gate: 'cy', label: 'CY', kind: 'double', qubits: 2, target: 'Y' },
      { gate: 'cz', label: 'CZ', kind: 'double', qubits: 2, target: 'Z' },
      { gate: 'ch', label: 'CH', kind: 'double', qubits: 2, target: 'H' },
      { gate: 'swap', label: 'SWAP', kind: 'double', qubits: 2 },
      { gate: 'cp', label: 'CP', kind: 'double', qubits: 2, params: ['λ'], angles: [90], target: 'P' },
      { gate: 'crx', label: 'CRx', kind: 'double', qubits: 2, params: ['θ'], angles: [90], target: 'Rx' },
      { gate: 'cry', label: 'CRy', kind: 'double', qubits: 2, params: ['θ'], angles: [90], target: 'Ry' },
      { gate: 'crz', label: 'CRz', kind: 'double', qubits: 2, params: ['θ'], angles: [90], target: 'Rz' }
    ]
  },
  {
    title: '三比特门',
    gates: [
      { gate: 'ccx', label: 'CCX', kind: 'multi', qubits: 3, target: 'X' },
      { gate: 'ccz', label: 'CCZ', kind: 'multi', qubits: 3, target: 'Z' },
      { gate: 'cswap', label: 'CSWAP', kind: 'multi', qubits: 3 }
    ]
  },
  {
    title: '测量与其它',
    gates: [
      { gate: 'measure', label: 'M', kind: 'measure', qubits: 1 },
      { gate: 'reset', label: '|0⟩', kind: 'directive', qubits: 1 },
      { gate: 'barrier', label: '⋮', kind: 'directive', qubits: 0 }
    ]
  }
]

const GATE_MAP = {}
GATE_GROUPS.forEach(group => {
  group.gates.forEach(gate => {
    GATE_MAP[gate.gate] = gate
  })
})
// Loop blocks are imported from QASM3 and rendered as compact directives;
// they are intentionally not offered as a palette gate.
GATE_MAP.loop = { gate: 'loop', label: 'FOR', kind: 'directive', qubits: 0 }

// Classic circuits are declared once and rendered in both dialects. The QFT
// controlled-phase name differs: cu1 in qelib1, cp in stdgates.
const CLASSIC_EXAMPLES = [
  {
    key: 'bell',
    name: 'Bell 纠缠态',
    qubits: 2,
    statements: ['h q[0];', 'cx q[0],q[1];']
  },
  {
    key: 'superposition',
    name: '四比特均匀叠加态',
    qubits: 4,
    statements: ['h q[0];', 'h q[1];', 'h q[2];', 'h q[3];']
  },
  {
    key: 'ghz',
    name: 'GHZ 三比特纠缠态',
    qubits: 3,
    statements: ['h q[0];', 'cx q[0],q[1];', 'cx q[0],q[2];']
  },
  {
    key: 'qft',
    name: '三比特量子傅里叶变换',
    qubits: 3,
    statements: [
      'h q[0];',
      'cu1(pi/2) q[1],q[0];',
      'cu1(pi/4) q[2],q[0];',
      'h q[1];',
      'cu1(pi/2) q[2],q[1];',
      'h q[2];',
      'swap q[0],q[2];'
    ]
  },
  {
    key: 'grover',
    name: '两比特 Grover 搜索',
    qubits: 2,
    statements: [
      'h q[0];', 'h q[1];',
      // Oracle for |11>, followed by the diffusion operator
      'h q[1];', 'cx q[0],q[1];', 'h q[1];',
      'h q[0];', 'h q[1];', 'x q[0];', 'x q[1];',
      'h q[1];', 'cx q[0],q[1];', 'h q[1];',
      'x q[0];', 'x q[1];', 'h q[0];', 'h q[1];'
    ]
  }
]

function buildClassicExampleCode(example, version) {
  const lines = version === '3.0'
    ? [
      'OPENQASM 3.0;',
      'include "stdgates.inc";',
      `qubit[${example.qubits}] q;`,
      `bit[${example.qubits}] c;`,
      ''
    ]
    : [
      'OPENQASM 2.0;',
      'include "qelib1.inc";',
      `qreg q[${example.qubits}];`,
      `creg c[${example.qubits}];`,
      ''
    ]
  example.statements.forEach(statement => {
    lines.push(version === '3.0' ? statement.replace(/^cu1\(/, 'cp(') : statement)
  })
  for (let qubit = 0; qubit < example.qubits; qubit += 1) {
    lines.push(version === '3.0'
      ? `c[${qubit}] = measure q[${qubit}];`
      : `measure q[${qubit}] -> c[${qubit}];`)
  }
  return lines.join('\n')
}

const CLASSIC_EXAMPLE_GROUPS = ['2.0', '3.0'].map(version => ({
  version,
  examples: CLASSIC_EXAMPLES.map(example => ({
    ...example,
    key: `${example.key}-${version}`,
    version,
    code: buildClassicExampleCode(example, version)
  }))
}))

// Common angles rendered as exact pi expressions instead of long decimals
const PI_EXPRESSIONS = {
  0: '0',
  30: 'pi/6',
  45: 'pi/4',
  60: 'pi/3',
  90: 'pi/2',
  120: '2*pi/3',
  135: '3*pi/4',
  150: '5*pi/6',
  180: 'pi',
  270: '3*pi/2',
  360: '2*pi'
}

let gateSequence = 0
let columnSequence = 0

function createColumn() {
  columnSequence += 1
  return { id: `col-${columnSequence}`, gates: [] }
}

function createGate(def, qubits) {
  gateSequence += 1
  const gate = {
    id: `gate-${gateSequence}`,
    gate: def.gate,
    qubits: [...qubits]
  }
  if (def.angles) gate.params = [...def.angles]
  return gate
}

const QASM_VERSION_STORAGE_KEY = 'qcos-circuit-composer-qasm-version'

// Gate names that differ between the QASM2 qelib1 vocabulary and the
// QASM3 stdgates vocabulary; unlisted gates keep their panel name.
const QASM2_GATE_NAMES = { i: 'id', p: 'u1', cp: 'cu1' }
const QASM3_GATE_NAMES = { i: 'id', p: 'p', cp: 'cp' }

// Reverse mapping used when importing editor text back into the circuit
const QASM2_REVERSE_NAMES = { id: 'i', u1: 'p', cu1: 'cp', u: 'u3' }
const QASM3_REVERSE_NAMES = { id: 'i', u: 'u3' }

function detectQasmVersion(text) {
  const match = /OPENQASM\s+([23])(?:\.\d+)?/i.exec(text)
  return match ? `${match[1]}.0` : null
}

// Evaluate an angle such as "pi/2", "2*pi/3" or "1.570796" and return
// degrees. Only numbers, pi and arithmetic operators are accepted.
function parseAngleExpression(expression, angleMap = {}) {
  let substituted = expression
  Object.keys(angleMap).sort((a, b) => b.length - a.length).forEach(name => {
    substituted = substituted.replace(new RegExp(`\\b${name}\\b`, 'g'), `(${angleMap[name]})`)
  })
  substituted = substituted.replace(/\bpi\b/g, `(${Math.PI})`)
  if (!/^[\d+\-*/().\seE]+$/.test(substituted)) {
    throw new Error(`无法解析角度表达式 "${expression}"`)
  }
  let radians
  try {
    radians = Function(`"use strict"; return (${substituted})`)()
  } catch {
    throw new Error(`无法解析角度表达式 "${expression}"`)
  }
  if (typeof radians !== 'number' || !Number.isFinite(radians)) {
    throw new Error(`无法解析角度表达式 "${expression}"`)
  }
  return Math.round(radians * 180 / Math.PI * 1000) / 1000
}

// Split semicolon-terminated statements while retaining useful line numbers.
function splitQasmStatements(source, startLine = 1) {
  const statements = []
  let lineNumber = startLine
  source.split(';').forEach(segment => {
    const text = segment.trim()
    const leadingNewlines = segment.slice(0, segment.length - segment.trimStart().length)
      .split('\n').length - 1
    const line = lineNumber + leadingNewlines
    lineNumber += segment.split('\n').length - 1
    if (text) statements.push({ text, line })
  })
  return statements
}

// Extract custom gate definitions before splitting the main program. Their
// bodies contain semicolons, so a plain split would otherwise report the
// `gate` keyword itself as an unsupported operation.
function extractGateDefinitions(source) {
  const customGates = {}
  const gatePattern = /\bgate\s+(\w+)(?:\s*\(([^)]*)\))?\s+([^{};]+?)\s*\{([\s\S]*?)\}/g
  const remaining = source.replace(gatePattern, (match, name, params, qubits, body, offset) => {
    const gateLine = source.slice(0, offset).split('\n').length
    const bodyPrefix = match.slice(0, match.indexOf(body))
    const bodyLine = gateLine + bodyPrefix.split('\n').length - 1
    customGates[name] = {
      params: params ? params.split(',').map(item => item.trim()).filter(Boolean) : [],
      qubits: qubits.split(',').map(item => item.trim()).filter(Boolean),
      statements: splitQasmStatements(body, bodyLine)
    }
    return match.replace(/[^\n]/g, ' ')
  })
  return { source: remaining, customGates }
}

// QASM3 loops can represent millions of operations. Extract the outermost
// loop blocks into compact directives and retain their bodies verbatim; the
// visual editor never expands the iteration count into individual gates.
function extractLoopBlocks(source) {
  const loopBlocks = {}
  const pattern = /\bfor\s+(?:int|uint)\s+(\w+)\s+in\s+\[([^\]]+)\]\s*\{/g
  let output = ''
  let cursor = 0
  let sequence = 0
  let match = pattern.exec(source)
  while (match) {
    const openIndex = pattern.lastIndex - 1
    let depth = 1
    let closeIndex = openIndex + 1
    while (depth && closeIndex < source.length) {
      if (source[closeIndex] === '{') depth += 1
      else if (source[closeIndex] === '}') depth -= 1
      closeIndex += 1
    }
    if (depth) throw new Error('for 循环缺少匹配的右花括号')
    const id = `__qasm_loop_${sequence++}__`
    loopBlocks[id] = {
      variable: match[1],
      range: match[2].trim(),
      bodySource: source.slice(openIndex + 1, closeIndex - 1)
    }
    output += source.slice(cursor, match.index)
    const replaced = source.slice(match.index, closeIndex)
    output += `${id};` + '\n'.repeat((replaced.match(/\n/g) || []).length)
    cursor = closeIndex
    pattern.lastIndex = closeIndex
    match = pattern.exec(source)
  }
  return { source: output + source.slice(cursor), loopBlocks }
}

function formatLoopQasm(loop) {
  const body = loop.bodySource.trim().split('\n')
    .map(line => line.trim() ? `  ${line.trim()}` : '')
    .join('\n')
  return `for int ${loop.variable} in [${loop.range}] {\n${body}\n}`
}

// Parse OPENQASM 2.0/3.0 text back into the column/gate model used by the
// composer. Custom gates are expanded inline; multiple quantum/classical
// registers are flattened in declaration order and whole-register operands
// are broadcast element by element.
function parseQasmCircuit(text) {
  const version = detectQasmVersion(text)
  if (!version) throw new Error('缺少 OPENQASM 版本声明（OPENQASM 2.0 或 3.0）')
  const withoutComments = text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '')
  const extractedGates = extractGateDefinitions(withoutComments)
  const { source, loopBlocks } = extractLoopBlocks(extractedGates.source)
  const customGates = extractedGates.customGates
  const reverseNames = version === '3.0' ? QASM3_REVERSE_NAMES : QASM2_REVERSE_NAMES
  const statements = []
  const warnings = []
  const quantumRegisters = {}
  const classicalRegisters = {}
  let qubitCount = 0
  let classicalCount = 0
  let sawDeclaration = false

  const fail = (line, message) => new Error(`第 ${line} 行：${message}`)
  const splitOperands = value => value.split(',').map(item => item.trim()).filter(Boolean)
  const broadcast = (args, line) => {
    const count = Math.max(...args.map(values => values.length), 0)
    if (!count) throw fail(line, '缺少量子比特操作数')
    if (args.some(values => values.length !== 1 && values.length !== count)) {
      throw fail(line, '整寄存器操作的各寄存器长度必须一致')
    }
    return Array.from({ length: count }, (_, index) =>
      args.map(values => values.length === 1 ? values[0] : values[index]))
  }
  const declareRegister = (registers, name, size, isQuantum) => {
    if (registers[name]) throw new Error(`寄存器 ${name} 重复声明`)
    registers[name] = { offset: isQuantum ? qubitCount : classicalCount, size }
    if (isQuantum) qubitCount += size
    else classicalCount += size
  }
  const expandRegister = (registers, name, newSize, isQuantum, line) => {
    const register = registers[name]
    if (!register || newSize <= register.size) return
    const previousSize = register.size
    const growth = newSize - previousSize
    register.size = newSize
    Object.values(registers).forEach(other => {
      if (other !== register && other.offset > register.offset) other.offset += growth
    })
    if (isQuantum) qubitCount += growth
    else classicalCount += growth
    warnings.push(`第 ${line} 行：寄存器 ${name}[${previousSize}] 长度不足，已自动扩展为 ${newSize}`)
  }
  const resolveOperand = (operand, line, context, classical = false) => {
    const value = operand.trim()
    if (!classical && Object.prototype.hasOwnProperty.call(context.qubitMap, value)) {
      return [context.qubitMap[value]]
    }
    const registers = classical ? classicalRegisters : quantumRegisters
    const indexed = /^(\w+)\s*\[\s*(\d+)\s*\]$/.exec(value)
    const bare = /^(\w+)$/.exec(value)
    const name = indexed ? indexed[1] : bare && bare[1]
    const register = name && registers[name]
    if (!register) {
      throw fail(line, `无法识别的${classical ? '经典' : '量子'}比特 "${value}"`)
    }
    if (indexed) {
      const index = Number(indexed[2])
      if (index >= register.size) {
        expandRegister(registers, name, index + 1, !classical, line)
      }
      return [register.offset + index]
    }
    return Array.from({ length: register.size }, (_, index) => register.offset + index)
  }
  const resolveArgs = (value, context, line, classical = false) =>
    splitOperands(value).map(operand => resolveOperand(operand, line, context, classical))

  const processStatement = (statement, line, context, depth = 0) => {
    if (depth > 16) throw fail(line, '自定义门嵌套层级过深')
    if (/^OPENQASM\b/i.test(statement) || /^include\b/i.test(statement)) return
    const loopMatch = /^(__qasm_loop_\d+__)$/.exec(statement)
    if (loopMatch) {
      statements.push({ gate: 'loop', qubits: [], loop: loopBlocks[loopMatch[1]], line })
      return
    }

    const qregMatch = /^qreg\s+(\w+)\s*\[\s*(\d+)\s*\]$/.exec(statement)
    const qubitArrayMatch = /^qubit\s*\[\s*(\d+)\s*\]\s+(\w+)$/.exec(statement)
    const qubitSingleMatch = /^qubit\s+(\w+)$/.exec(statement)
    if (qregMatch || qubitArrayMatch || qubitSingleMatch) {
      const name = qregMatch ? qregMatch[1] : qubitArrayMatch ? qubitArrayMatch[2] : qubitSingleMatch[1]
      const size = qregMatch ? Number(qregMatch[2]) : qubitArrayMatch ? Number(qubitArrayMatch[1]) : 1
      declareRegister(quantumRegisters, name, size, true)
      sawDeclaration = true
      return
    }
    const cregMatch = /^creg\s+(\w+)\s*\[\s*(\d+)\s*\]$/.exec(statement)
    const bitArrayMatch = /^bit\s*\[\s*(\d+)\s*\]\s+(\w+)$/.exec(statement)
    const bitSingleMatch = /^bit\s+(\w+)$/.exec(statement)
    if (cregMatch || bitArrayMatch || bitSingleMatch) {
      const name = cregMatch ? cregMatch[1] : bitArrayMatch ? bitArrayMatch[2] : bitSingleMatch[1]
      const size = cregMatch ? Number(cregMatch[2]) : bitArrayMatch ? Number(bitArrayMatch[1]) : 1
      declareRegister(classicalRegisters, name, size, false)
      return
    }

    const measureArrow = /^measure\s+(.+?)\s*->\s*(.+)$/.exec(statement)
    const measureAssign = /^(.+?)\s*=\s*measure\s+(.+)$/.exec(statement)
    const measurePlain = /^measure\s+(.+)$/.exec(statement)
    if (measureArrow || measureAssign || measurePlain) {
      const quantumText = measureArrow ? measureArrow[1] : measureAssign ? measureAssign[2] : measurePlain[1]
      const classicalText = measureArrow ? measureArrow[2] : measureAssign ? measureAssign[1] : null
      let qubits = resolveOperand(quantumText, line, context)
      let cbits = classicalText ? resolveOperand(classicalText, line, context, true) : null
      if (cbits && cbits.length !== 1 && cbits.length !== qubits.length) {
        // Some benchmark samples contain a register-size typo. Expand the
        // smaller side and surface a warning instead of rejecting the file.
        const targetSize = Math.max(qubits.length, cbits.length)
        const sourceText = cbits.length < qubits.length ? classicalText : quantumText
        const classical = cbits.length < qubits.length
        const nameMatch = /^(\w+)/.exec(sourceText.trim())
        if (nameMatch) {
          expandRegister(classical ? classicalRegisters : quantumRegisters,
            nameMatch[1], targetSize, !classical, line)
          qubits = resolveOperand(quantumText, line, context)
          cbits = resolveOperand(classicalText, line, context, true)
        }
      }
      if (cbits && cbits.length !== 1 && cbits.length !== qubits.length) {
        throw fail(line, '测量操作的量子寄存器和经典寄存器长度必须一致')
      }
      qubits.forEach((qubit, index) => {
        const cbit = cbits ? (cbits.length === 1 ? cbits[0] : cbits[index]) : qubit
        statements.push({ gate: 'measure', qubits: [qubit], cbit, line })
      })
      return
    }
    if (/^reset\b/.test(statement)) {
      resolveOperand(statement.replace(/^reset\s+/, ''), line, context).forEach(qubit => {
        statements.push({ gate: 'reset', qubits: [qubit], line })
      })
      return
    }
    if (/^barrier\b/.test(statement)) {
      statements.push({ gate: 'barrier', qubits: [], line })
      return
    }

    const gateMatch = /^(\w+)\s*(?:\(([^)]*)\))?\s+([\s\S]+)$/.exec(statement)
    if (!gateMatch) throw fail(line, `无法解析语句 "${statement}"`)
    const rawName = gateMatch[1]
    const actualQubits = resolveArgs(gateMatch[3], context, line)
    const actualParams = gateMatch[2] !== undefined
      ? splitOperands(gateMatch[2]).map(item => {
        let substituted = item
        Object.keys(context.angleMap).forEach(name => {
          substituted = substituted.replace(new RegExp(`\\b${name}\\b`, 'g'), `(${context.angleMap[name]})`)
        })
        return substituted
      })
      : []

    const custom = customGates[rawName]
    if (custom) {
      if (actualQubits.length !== custom.qubits.length || actualParams.length !== custom.params.length) {
        throw fail(line, `自定义门 ${rawName} 的参数或比特数量不匹配`)
      }
      broadcast(actualQubits, line).forEach(qubits => {
        const childContext = { qubitMap: {}, angleMap: {}}
        custom.qubits.forEach((name, index) => { childContext.qubitMap[name] = qubits[index] })
        custom.params.forEach((name, index) => { childContext.angleMap[name] = actualParams[index] })
        custom.statements.forEach(item => processStatement(item.text, item.line, childContext, depth + 1))
      })
      return
    }

    const gateName = reverseNames[rawName] || rawName
    const def = GATE_MAP[gateName]
    if (!def) throw fail(line, `暂不支持的门 "${rawName}"`)
    const params = actualParams.map(item => {
      try {
        return parseAngleExpression(item)
      } catch (error) {
        throw fail(line, error.message)
      }
    })
    const expected = (def.params || []).length
    if (params.length !== expected) {
      throw fail(line, `${def.label} 门需要 ${expected} 个角度参数，实际为 ${params.length} 个`)
    }
    broadcast(actualQubits, line).forEach(qubits => {
      if (def.qubits !== qubits.length) {
        throw fail(line, `${def.label} 门需要 ${def.qubits} 个比特，实际为 ${qubits.length} 个`)
      }
      statements.push({ gate: gateName, qubits, params, line })
    })
  }

  splitQasmStatements(source).forEach(item => {
    processStatement(item.text, item.line, { qubitMap: {}, angleMap: {}})
  })

  if (!sawDeclaration || !qubitCount) {
    throw new Error(version === '3.0'
      ? '缺少量子比特声明，例如 qubit[2] q;'
      : '缺少量子寄存器声明，例如 qreg q[2];')
  }

  const columns = []
  const ensureColumn = index => {
    while (columns.length <= index) columns.push(createColumn())
    return columns[index]
  }
  const hasConflict = (column, qubits) => column && column.gates.some(gate =>
    gate.qubits.length === 0 || qubits.some(qubit => gate.qubits.includes(qubit)))
  let colIndex = 0
  statements.forEach(statement => {
    if (statement.gate === 'barrier' || statement.gate === 'loop') {
      while (columns[colIndex] && columns[colIndex].gates.length) colIndex += 1
      ensureColumn(colIndex).gates.push(createGate(GATE_MAP[statement.gate], []))
      if (statement.loop) {
        const gate = columns[colIndex].gates[columns[colIndex].gates.length - 1]
        gate.loop = statement.loop
      }
      colIndex += 1
      return
    }
    while (hasConflict(columns[colIndex], statement.qubits)) colIndex += 1
    const def = GATE_MAP[statement.gate]
    const gate = createGate(def, statement.qubits)
    if (statement.params && statement.params.length) gate.params = [...statement.params]
    if (statement.cbit !== undefined) gate.cbit = statement.cbit
    ensureColumn(colIndex).gates.push(gate)
  })
  while (columns.length < Math.max(4, colIndex + 2)) columns.push(createColumn())
  return { version, qubitCount, columns, warnings }
}

export default {
  name: 'CircuitComposer',
  components: { Close, Plus, MonacoEditor },
  props: {
    // normalised device object provided by QuantumDeviceOverview
    device: {
      type: Object,
      required: true
    },
    // version capabilities, used to resolve code_type and transpiler
    versionData: {
      type: Object,
      default: () => ({})
    }
  },
  emits: ['submitted'],
  data() {
    return {
      ROW_HEIGHT,
      gateGroups: GATE_GROUPS,
      exampleGroups: CLASSIC_EXAMPLE_GROUPS,
      exampleSelection: '',
      qubitCount: 2,
      virtualQubitStart: 0,
      virtualViewportRows: 30,
      columns: [],
      shots: 1024,
      jobName: '',
      autoMeasure: true,
      // remembered across sessions so the preview keeps the user's dialect
      qasmVersion: localStorage.getItem(QASM_VERSION_STORAGE_KEY) === '3.0' ? '3.0' : '2.0',
      // Monaco content and whether it still matches the generated circuit
      editorCode: '',
      editorDirty: false,
      composerEditorOptions: {
        fontSize: 13,
        lineHeight: 20,
        folding: false,
        wordWrap: 'on',
        minimap: { enabled: false }
      },
      // Resizable pane widths; the circuit column takes the remaining space.
      paletteWidth: 216,
      qasmWidth: 400,
      resizingPane: null,
      history: [],
      submitting: false,
      dropTarget: { col: -1, qubit: -1 },
      dragPayload: null,
      selectedGateId: null,
      editorVisible: false,
      editingGate: null,
      editingColumn: -1,
      anglePresets: [30, 45, 60, 90, 180, 270]
    }
  },
  computed: {
    draftStorageKey() {
      return `qcos-circuit-composer-draft:${this.device.name}`
    },
    composerBodyStyle() {
      return {
        gridTemplateColumns: `${this.paletteWidth}px 10px minmax(0, 1fr) 10px ${this.qasmWidth}px`
      }
    },
    maxQubits() {
      const count = Number(this.device.qubitCount)
      return Number.isInteger(count) && count > 0 ? count : 2
    },
    virtualQubitRange() {
      if (this.qubitCount <= 200) return { start: 0, end: this.qubitCount }
      const start = Math.min(this.virtualQubitStart, Math.max(0, this.qubitCount - 1))
      const end = Math.min(this.qubitCount, start + this.virtualViewportRows + 16)
      return { start, end }
    },
    renderedQubits() {
      const { start, end } = this.virtualQubitRange
      return Array.from({ length: Math.max(0, end - start) }, (_, index) => start + index + 1)
    },
    virtualTopPadding() {
      return this.virtualQubitRange.start * ROW_HEIGHT
    },
    virtualBottomPadding() {
      return Math.max(0, this.qubitCount - this.virtualQubitRange.end) * ROW_HEIGHT
    },
    canSubmit() {
      return this.supportsQasmVersion && this.fitsDevice && this.device.enabled && this.device.raw &&
        this.device.raw.status === 'online'
    },
    // Large benchmark circuits remain editable even when the selected device
    // is too small; only submission is blocked in that case.
    fitsDevice() {
      return this.qubitCount <= this.maxQubits
    },
    runButtonTitle() {
      if (!this.fitsDevice) return `当前线路需要 ${this.qubitCount} 个比特，设备仅支持 ${this.maxQubits} 个`
      return this.canSubmit ? '提交到当前设备运行' : '仅启用且在线的设备可提交作业'
    },
    // Devices whose driver does not accept the selected dialect cannot run
    // the generated source, so submission is blocked (editing still works).
    supportsQasmVersion() {
      const supported = this.driverCapabilities.supported_code_types
      if (!Array.isArray(supported) || !supported.length) return true
      if (this.qasmVersion === '3.0') return supported.includes('qasm3')
      return supported.includes('qasm') || supported.includes('qasm2')
    },
    qubitOptions() {
      return Array.from({ length: this.qubitCount }, (_, index) => index)
    },
    editingParams() {
      const def = this.editingGate && GATE_MAP[this.editingGate.gate]
      return (def && def.params) || []
    },
    gateCount() {
      return this.columns.reduce((total, column) => total + column.gates.length, 0)
    },
    hasLoops() {
      return this.columns.some(column => column.gates.some(gate => gate.gate === 'loop'))
    },
    // Index gates once per model update instead of filtering a column for
    // every cell; this matters for benchmarks with thousands of gates.
    gateVisualMap() {
      const map = {}
      this.columns.forEach((column, colIndex) => {
        column.gates.forEach(gate => {
          if (!gate.qubits.length) return
          const key = `${colIndex}:${Math.min(...gate.qubits)}`
          if (!map[key]) map[key] = []
          map[key].push(gate)
        })
      })
      return map
    },
    classicalBitCount() {
      let count = this.qubitCount
      this.columns.forEach(column => {
        column.gates.forEach(gate => {
          if (gate.gate === 'measure' && gate.cbit !== undefined) {
            count = Math.max(count, gate.cbit + 1)
          }
        })
      })
      return count
    },
    driverCapabilities() {
      const capabilities = (this.versionData && this.versionData.capabilities) || {}
      const drivers = capabilities.drivers || {}
      const driverName = this.device.raw && this.device.raw.driver_name
      return drivers[driverName] || {}
    },
    codeType() {
      const supported = this.driverCapabilities.supported_code_types || []
      if (this.qasmVersion === '3.0') return 'qasm3'
      if (supported.includes('qasm')) return 'qasm'
      if (supported.includes('qasm2')) return 'qasm2'
      return 'qasm'
    },
    transpiler() {
      const supported = this.driverCapabilities.supported_transpilers || []
      if (!supported.length) return ''
      const defaultName = this.driverCapabilities.transpiler || ''
      return supported.includes(defaultName) ? defaultName : supported[0]
    },
    qasmCode() {
      const hasGates = this.columns.some(column => column.gates.length > 0)
      if (!hasGates) return ''
      const isV3 = this.qasmVersion === '3.0'
      const lines = isV3
        ? [
          'OPENQASM 3.0;',
          'include "stdgates.inc";',
          `qubit[${this.qubitCount}] q;`,
          `bit[${this.classicalBitCount}] c;`,
          ''
        ]
        : [
          'OPENQASM 2.0;',
          'include "qelib1.inc";',
          `qreg q[${this.qubitCount}];`,
          `creg c[${this.classicalBitCount}];`,
          ''
        ]
      const measured = new Set()
      this.columns.forEach(column => {
        const gates = [...column.gates].sort((a, b) => (a.qubits[0] ?? 0) - (b.qubits[0] ?? 0))
        gates.forEach(gate => {
          lines.push(this.gateToQasm(gate))
          if (gate.gate === 'measure') measured.add(gate.qubits[0])
        })
      })
      if (this.autoMeasure) {
        for (let qubit = 0; qubit < this.qubitCount; qubit += 1) {
          if (measured.has(qubit)) continue
          lines.push(isV3 ? `c[${qubit}] = measure q[${qubit}];` : `measure q[${qubit}] -> c[${qubit}];`)
        }
      }
      return lines.join('\n')
    }
  },
  watch: {
    // Circuit edits regenerate the code unless the user has unsynced edits
    qasmCode: {
      immediate: true,
      handler(value) {
        if (!this.editorDirty) this.editorCode = value
      }
    },
    qasmVersion(value) {
      if (value === '2.0' && this.hasLoops) {
        this.$message.warning('OpenQASM 2.0 不支持 for 循环，已保留 OpenQASM 3.0')
        this.$nextTick(() => { this.qasmVersion = '3.0' })
        return
      }
      localStorage.setItem(QASM_VERSION_STORAGE_KEY, value)
      // Switching dialect always re-renders from the circuit model; keeping
      // stale text would silently produce code of the wrong dialect.
      if (this.editorDirty) {
        this.editorDirty = false
        this.editorCode = this.qasmCode
        this.$message.warning('已按所选 OpenQASM 版本重新生成代码，未同步的修改被覆盖')
      }
    },
    device: {
      immediate: true,
      handler() {
        this.resetComposer()
      }
    }
  },
  beforeUnmount() {
    this.stopPaneResize()
  },
  methods: {
    onCircuitScroll(event) {
      if (this.qubitCount <= 200) return
      const element = event.target
      const viewportRows = Math.ceil(element.clientHeight / ROW_HEIGHT) + 2
      this.virtualViewportRows = Math.max(10, Math.min(60, viewportRows))
      const firstVisible = Math.floor(Math.max(0, element.scrollTop - 26) / ROW_HEIGHT)
      this.virtualQubitStart = Math.max(0, firstVisible - 8)
    },
    resetCircuitViewport() {
      this.virtualQubitStart = 0
      this.$nextTick(() => {
        if (this.$refs.circuitScroll) this.$refs.circuitScroll.scrollTop = 0
      })
    },
    startPaneResize(event, pane) {
      if (event.button !== 0) return
      event.preventDefault()
      this.stopPaneResize()
      const startX = event.clientX
      const startWidth = pane === 'palette' ? this.paletteWidth : this.qasmWidth
      const body = this.$el.querySelector('.composer-body')
      const bodyWidth = body ? body.getBoundingClientRect().width : 0
      // Keep the circuit usable: minimum 260px plus the two handles and gaps.
      const available = Math.max(0, bodyWidth -
        (pane === 'palette' ? this.qasmWidth : this.paletteWidth) - 312)
      const minWidth = pane === 'palette' ? 180 : 260
      const maxWidth = Math.max(minWidth, Math.min(pane === 'palette' ? 420 : 620, available))
      const previousUserSelect = document.body.style.userSelect
      document.body.style.userSelect = 'none'
      this.resizingPane = pane
      const onMouseMove = moveEvent => {
        const delta = moveEvent.clientX - startX
        const requested = pane === 'palette' ? startWidth + delta : startWidth - delta
        const width = Math.max(minWidth, Math.min(maxWidth, requested))
        if (pane === 'palette') this.paletteWidth = width
        else this.qasmWidth = width
      }
      const onMouseUp = () => this.stopPaneResize()
      this._paneResizeCleanup = () => {
        document.removeEventListener('mousemove', onMouseMove)
        document.removeEventListener('mouseup', onMouseUp)
        document.body.style.userSelect = previousUserSelect
        this.resizingPane = null
        this._paneResizeCleanup = null
      }
      document.addEventListener('mousemove', onMouseMove)
      document.addEventListener('mouseup', onMouseUp)
    },
    stopPaneResize() {
      if (this._paneResizeCleanup) this._paneResizeCleanup()
    },
    resetComposer() {
      this.qubitCount = Math.min(Math.max(this.maxQubits, 1), 4)
      this.columns = Array.from({ length: 6 }, () => createColumn())
      this.history = []
      this.selectedGateId = null
      this.editorDirty = false
      this.editorVisible = false
      this.editingGate = null
      // Restore this device's explicitly saved draft on the next open.
      try {
        const saved = localStorage.getItem(this.draftStorageKey)
        if (saved) {
          const parsed = parseQasmCircuit(saved)
          if (parsed.qubitCount <= this.maxQubits) {
            this.qubitCount = parsed.qubitCount
            this.columns = parsed.columns
            this.qasmVersion = parsed.version
            this.autoMeasure = false
          }
        }
      } catch {
        // Ignore unavailable storage or an obsolete draft and start empty.
      }
      this.editorCode = this.qasmCode
      this.resetCircuitViewport()
    },
    snapshot(qubitCountOverride = null) {
      const qubitCount = qubitCountOverride === null ? this.qubitCount : qubitCountOverride
      return JSON.stringify({
        qubitCount,
        columns: this.columns,
        qasmVersion: this.qasmVersion,
        autoMeasure: this.autoMeasure
      })
    },
    pushHistory(qubitCountOverride = null) {
      this.history.push(this.snapshot(qubitCountOverride))
      if (this.history.length > 50) this.history.shift()
    },
    undo() {
      const previous = this.history.pop()
      if (!previous) return
      const state = JSON.parse(previous)
      this.editorDirty = false
      this.qubitCount = state.qubitCount
      this.columns = state.columns
      if (state.qasmVersion) this.qasmVersion = state.qasmVersion
      if (typeof state.autoMeasure === 'boolean') this.autoMeasure = state.autoMeasure
      this.editorCode = this.qasmCode
      this.dismissGateEditor()
      this.selectedGateId = null
    },
    gateKind(gate) {
      return (GATE_MAP[gate] && GATE_MAP[gate].kind) || 'single'
    },
    gateLabel(gate) {
      if (!gate) return ''
      if (typeof gate === 'string') return (GATE_MAP[gate] && GATE_MAP[gate].label) || gate
      return (GATE_MAP[gate.gate] && GATE_MAP[gate.gate].label) || gate.gate
    },
    hasParams(gate) {
      return Boolean(GATE_MAP[gate] && GATE_MAP[gate].params)
    },
    formatParams(params) {
      return params.map(value => `${value}°`).join(', ')
    },
    barrierAt(colIndex) {
      const column = this.columns[colIndex]
      if (!column) return null
      return column.gates.find(gate => gate.gate === 'barrier') || null
    },
    loopAt(colIndex) {
      const column = this.columns[colIndex]
      if (!column) return null
      return column.gates.find(gate => gate.gate === 'loop') || null
    },
    loopSummary(gate) {
      const body = gate.loop.bodySource.replace(/\s+/g, ' ').trim()
      return body.length > 42 ? `${body.slice(0, 42)}…` : body
    },
    gatesStartingAt(colIndex, qubit) {
      return this.gateVisualMap[`${colIndex}:${qubit}`] || []
    },
    multiGateStyle(gate) {
      const span = Math.max(...gate.qubits) - Math.min(...gate.qubits)
      return { height: `${(span + 1) * ROW_HEIGHT}px` }
    },
    multiGateMembers(gate) {
      const def = GATE_MAP[gate.gate] || {}
      const base = Math.min(...gate.qubits)
      return gate.qubits.map((qubit, index) => {
        let role = 'target'
        if (gate.gate === 'swap') {
          role = 'swap'
        } else if (gate.gate === 'cswap') {
          role = index === 0 ? 'control' : 'swap'
        } else {
          role = index === gate.qubits.length - 1 ? 'target' : 'control'
        }
        const label = role === 'target' ? (def.target || def.label) : ''
        return { qubit, offset: qubit - base, role, label }
      })
    },
    // Human readable label for each qubit slot of a multi-qubit gate
    qubitRoleLabel(gate, index) {
      if (gate.gate === 'swap') return `交换比特 ${index + 1}`
      if (gate.gate === 'cswap') return index === 0 ? '控制比特' : `交换比特 ${index}`
      const isTarget = index === gate.qubits.length - 1
      if (isTarget) return '目标比特'
      return gate.qubits.length > 2 ? `控制比特 ${index + 1}` : '控制比特'
    },
    gateToQasm(gate) {
      const isV3 = this.qasmVersion === '3.0'
      const first = gate.qubits[0]
      if (gate.gate === 'loop') return formatLoopQasm(gate.loop)
      if (gate.gate === 'measure') {
        const target = gate.cbit !== undefined ? gate.cbit : first
        return isV3 ? `c[${target}] = measure q[${first}];` : `measure q[${first}] -> c[${target}];`
      }
      if (gate.gate === 'reset') return `reset q[${first}];`
      if (gate.gate === 'barrier') return 'barrier q;'
      const names = isV3 ? QASM3_GATE_NAMES : QASM2_GATE_NAMES
      const name = names[gate.gate] || gate.gate
      const args = gate.qubits.map(qubit => `q[${qubit}]`).join(', ')
      const params = (gate.params || []).map(angle => this.angleExpression(angle))
      // stdgates.inc only defines the general U gate, so U2/U3 are expanded
      if (isV3 && gate.gate === 'u2') {
        return `u(pi/2, ${params.join(', ')}) ${args};`
      }
      if (isV3 && gate.gate === 'u3') {
        return `u(${params.join(', ')}) ${args};`
      }
      if (params.length) return `${name}(${params.join(', ')}) ${args};`
      return `${name} ${args};`
    },
    angleExpression(angle) {
      const normalised = ((Number(angle) % 360) + 360) % 360
      if (PI_EXPRESSIONS[normalised] !== undefined && Number(angle) >= 0 && Number(angle) <= 360) {
        return PI_EXPRESSIONS[normalised]
      }
      const radians = Number(angle) * Math.PI / 180
      return String(Number(radians.toFixed(6)))
    },
    onPaletteDragStart(event, gate) {
      this.dragPayload = { type: 'palette', gate: gate.gate }
      event.dataTransfer.effectAllowed = 'copy'
      event.dataTransfer.setData('text/plain', gate.gate)
    },
    // Clicking a palette gate appends it to the first free cell so the
    // composer stays usable without drag-and-drop (touch pads etc.)
    onPaletteClick(gate) {
      const target = this.findFirstFreeCell(gate)
      if (!target) {
        this.$message.warning('当前线路没有空位，请添加一列后再放置')
        return
      }
      this.placeGate(target.col, target.qubit, gate.gate)
    },
    findFirstFreeCell(def) {
      for (let col = 0; col < this.columns.length; col += 1) {
        // barrier needs a completely empty column
        if (def.qubits === 0) {
          if (!this.columns[col].gates.length) return { col, qubit: 0 }
          continue
        }
        for (let qubit = 0; qubit < this.qubitCount; qubit += 1) {
          const qubits = this.buildQubits(def.gate, qubit)
          if (qubits === null) return null
          if (qubits.every(item => !this.gateOccupying(col, item))) return { col, qubit }
        }
      }
      return null
    },
    onPlacedDragStart(event, colIndex, gate) {
      this.dragPayload = { type: 'placed', col: colIndex, id: gate.id }
      event.dataTransfer.effectAllowed = 'move'
      event.dataTransfer.setData('text/plain', gate.gate)
    },
    onCellDragOver(colIndex, qubit) {
      this.dropTarget = { col: colIndex, qubit }
    },
    onCellDragLeave(colIndex, qubit) {
      if (this.dropTarget.col === colIndex && this.dropTarget.qubit === qubit) {
        this.dropTarget = { col: -1, qubit: -1 }
      }
    },
    onCellDrop(colIndex, qubit) {
      this.dropTarget = { col: -1, qubit: -1 }
      const payload = this.dragPayload
      this.dragPayload = null
      if (!payload) return
      if (payload.type === 'palette') {
        this.placeGate(colIndex, qubit, payload.gate)
        return
      }
      if (payload.type === 'placed') {
        this.moveGate(payload.col, payload.id, colIndex, qubit)
      }
    },
    gateOccupying(colIndex, qubit, excludeId = null) {
      const column = this.columns[colIndex]
      if (!column) return null
      return column.gates.find(gate => gate.id !== excludeId && gate.qubits.includes(qubit)) || null
    },
    buildQubits(gateName, qubit) {
      const def = GATE_MAP[gateName]
      if (!def) return null
      // barrier spans the whole register and is stored without qubits
      if (def.qubits === 0) return []
      if (this.qubitCount < def.qubits) return null
      const start = Math.min(qubit, this.qubitCount - def.qubits)
      return Array.from({ length: def.qubits }, (_, index) => start + index)
    },
    placementError(def) {
      if (def && def.qubits > 1) return `${def.label} 门至少需要 ${def.qubits} 个量子比特`
      return '当前比特数下无法放置该门'
    },
    placeGate(colIndex, qubit, gateName) {
      const def = GATE_MAP[gateName]
      const qubits = this.buildQubits(gateName, qubit)
      if (!def || qubits === null) {
        this.$message.warning(this.placementError(def))
        return
      }
      this.pushHistory()
      const column = this.columns[colIndex]
      if (def.qubits === 0) {
        // barrier takes the whole column, replacing whatever was there
        column.gates = []
      } else {
        column.gates = column.gates.filter(gate => gate.qubits.length > 0 &&
          !gate.qubits.some(item => qubits.includes(item)))
      }
      const gate = createGate(def, qubits)
      column.gates.push(gate)
      this.ensureTrailingEmptyColumn(colIndex)
    },
    moveGate(fromCol, gateId, toCol, qubit) {
      const source = this.columns[fromCol]
      const gate = source && source.gates.find(item => item.id === gateId)
      if (!gate) return
      const def = GATE_MAP[gate.gate]
      const qubits = this.buildQubits(gate.gate, qubit)
      if (qubits === null) {
        this.$message.warning(this.placementError(def))
        return
      }
      if (fromCol === toCol && gate.qubits.length === 1 && gate.qubits[0] === qubit) return
      this.pushHistory()
      source.gates = source.gates.filter(item => item.id !== gateId)
      const target = this.columns[toCol]
      if (def.qubits === 0) {
        target.gates = []
      } else {
        target.gates = target.gates.filter(item => item.qubits.length > 0 &&
          !item.qubits.some(value => qubits.includes(value)))
      }
      gate.qubits = qubits
      target.gates.push(gate)
      this.ensureTrailingEmptyColumn(toCol)
    },
    // Keep one empty column at the end so there is always a drop target
    ensureTrailingEmptyColumn(colIndex) {
      if (colIndex === this.columns.length - 1) this.addColumn(false)
    },
    addColumn(recordHistory = true) {
      if (recordHistory) this.pushHistory()
      this.columns.push(createColumn())
    },
    removeColumn(colIndex) {
      this.pushHistory()
      this.columns.splice(colIndex, 1)
      if (!this.columns.length) this.columns.push(createColumn())
      this.dismissGateEditor()
    },
    onQubitCountChange(value, oldValue) {
      const count = Number(value) || 1
      this.pushHistory(Number(oldValue) || count)
      this.columns.forEach(column => {
        column.gates = column.gates.filter(gate => gate.qubits.every(qubit => qubit < count))
      })
      this.dismissGateEditor()
      this.resetCircuitViewport()
    },
    openGateEditor(colIndex, gate) {
      this.selectedGateId = gate.id
      this.editingColumn = colIndex
      // clone so cancelling by closing the dialog never leaves half edits
      this.editingGate = JSON.parse(JSON.stringify(gate))
      this.editorVisible = true
    },
    // Close without applying (used by undo/clear and structural changes)
    dismissGateEditor() {
      this.editorVisible = false
      this.editingGate = null
      this.editingColumn = -1
    },
    finishGateEdit() {
      this.applyGateEdit()
      this.dismissGateEditor()
    },
    // The dialog close button only cancels the pending edit
    onEditorClosed() {
      this.editingGate = null
      this.editingColumn = -1
    },
    applyGateEdit() {
      if (!this.editingGate) return
      const column = this.columns[this.editingColumn]
      const gate = column && column.gates.find(item => item.id === this.editingGate.id)
      if (!gate) return
      const qubits = [...this.editingGate.qubits]
      const params = [...(this.editingGate.params || [])]
      if (this.editingGate.gate === 'loop' &&
        (!this.editingGate.loop.variable.trim() || !this.editingGate.loop.range.trim())) {
        this.$message.warning('循环变量和循环范围不能为空')
        return
      }
      const unchanged = JSON.stringify(gate.qubits) === JSON.stringify(qubits) &&
        JSON.stringify(gate.params || []) === JSON.stringify(params) &&
        JSON.stringify(gate.loop || null) === JSON.stringify(this.editingGate.loop || null)
      if (unchanged) return
      const conflict = column.gates.find(item => item.id !== gate.id &&
        item.qubits.some(qubit => qubits.includes(qubit)))
      if (conflict) {
        this.$message.warning('目标比特在该列已被其它门占用，未应用修改')
        return
      }
      this.pushHistory()
      gate.qubits = qubits
      if (this.hasParams(gate.gate)) gate.params = params
      if (gate.gate === 'loop') gate.loop = JSON.parse(JSON.stringify(this.editingGate.loop))
    },
    deleteEditingGate() {
      const column = this.columns[this.editingColumn]
      if (column && this.editingGate) {
        this.pushHistory()
        column.gates = column.gates.filter(gate => gate.id !== this.editingGate.id)
      }
      this.editorVisible = false
      this.editingGate = null
      this.selectedGateId = null
    },
    clearCircuit() {
      this.pushHistory()
      this.columns = Array.from({ length: 6 }, () => createColumn())
      // Clear both panes even when the editor has unsynced modifications;
      // otherwise the stale QASM makes the button appear to do nothing.
      this.editorDirty = false
      this.editorCode = this.qasmCode
      this.exampleSelection = ''
      this.dismissGateEditor()
      this.selectedGateId = null
    },
    loadExample(key) {
      this.exampleSelection = ''
      const example = this.exampleGroups
        .flatMap(group => group.examples)
        .find(item => item.key === key)
      if (!example) return
      this.importCircuitFromSource(
        example.code,
        `已载入「${example.name}」（OpenQASM ${example.version}）`
      )
    },
    onEditorChange(value) {
      this.editorCode = value
      this.editorDirty = value !== this.qasmCode
    },
    saveDraft(value) {
      try {
        localStorage.setItem(this.draftStorageKey, value)
        this.$message.success(`已保存「${this.device.displayName}」的线路草稿`)
      } catch {
        this.$message.error('草稿保存失败，请检查浏览器存储空间')
      }
    },
    saveAsFile(value) {
      downloadQasmFile(value, `${this.device.displayName}-线路.qasm`)
      this.$message.success('当前线路代码已下载')
    },
    openQasmFile({ code, fileName }) {
      this.importCircuitFromSource(code, `已打开 ${fileName} 并同步到线路`)
    },
    resetEditorCode() {
      this.editorDirty = false
      this.editorCode = this.qasmCode
    },
    // Import the edited QASM back into the drag-and-drop circuit. The code
    // is normalised from the resulting model afterwards, so both panes
    // always describe the same circuit.
    applyEditorToCircuit() {
      this.importCircuitFromSource(this.editorCode, '已根据 QASM 重建左侧线路，代码已按线路规范化')
    },
    importCircuitFromSource(source, successMessage) {
      let parsed
      try {
        parsed = parseQasmCircuit(source)
      } catch (error) {
        this.$message.error(`同步失败：${error.message}`)
        return
      }
      this.pushHistory()
      this.qubitCount = parsed.qubitCount
      this.columns = parsed.columns
      // Measurements stay exactly as written in the imported source
      this.autoMeasure = false
      if (this.qasmVersion !== parsed.version) this.qasmVersion = parsed.version
      this.editorDirty = false
      this.editorCode = this.qasmCode
      this.dismissGateEditor()
      this.selectedGateId = null
      this.resetCircuitViewport()
      if (parsed.warnings && parsed.warnings.length) {
        this.$message.warning(parsed.warnings.join('；'))
      }
      this.$message.success(successMessage)
    },
    // Fallback for plain-HTTP deployments and browsers where the async
    // Clipboard API is missing or denied by permissions policy.
    copyWithExecCommand(text) {
      const activeElement = document.activeElement
      const textarea = document.createElement('textarea')
      textarea.value = text
      textarea.setAttribute('readonly', '')
      textarea.style.position = 'fixed'
      textarea.style.top = '-1000px'
      textarea.style.opacity = '0'
      document.body.appendChild(textarea)
      textarea.select()
      textarea.setSelectionRange(0, text.length)
      const succeeded = document.execCommand('copy')
      document.body.removeChild(textarea)
      if (activeElement && typeof activeElement.focus === 'function') activeElement.focus()
      if (!succeeded) throw new Error('document.execCommand("copy") returned false')
    },
    async copyQasm() {
      // Copy what the user currently sees, including unsynced editor changes.
      const text = this.editorCode || this.qasmCode
      try {
        if (window.isSecureContext && navigator.clipboard &&
          typeof navigator.clipboard.writeText === 'function') {
          try {
            await navigator.clipboard.writeText(text)
          } catch {
            this.copyWithExecCommand(text)
          }
        } else {
          this.copyWithExecCommand(text)
        }
        this.$message.success('OpenQASM 代码已复制')
      } catch (error) {
        console.error('复制 OpenQASM 代码失败:', error)
        this.$message.error('复制失败，请在代码编辑器中全选后手动复制')
      }
    },
    submitCircuit() {
      if (!this.canSubmit) {
        this.$message.warning('当前设备未启用或不在线，无法提交作业')
        return
      }
      const hasOperation = this.editorDirty
        ? this.editorCode.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '').trim().length > 0
        : this.columns.some(column =>
          column.gates.some(gate => gate.gate !== 'measure' && gate.gate !== 'barrier'))
      if (!hasOperation) {
        this.$message.warning('请先在量子线上放置至少一个量子门')
        return
      }
      this.finishGateEdit()
      // Unsynced editor text wins: the user may intentionally submit code
      // that differs from the visual circuit.
      const sourceCode = this.editorDirty ? this.editorCode : this.qasmCode
      const sourceVersion = detectQasmVersion(sourceCode) || this.qasmVersion
      const supportedTypes = this.driverCapabilities.supported_code_types || []
      let codeType = sourceVersion === '3.0' ? 'qasm3' : this.codeType
      if (sourceVersion !== '3.0' && !supportedTypes.includes(codeType)) {
        codeType = supportedTypes.includes('qasm') ? 'qasm' : 'qasm2'
      }
      const typeSupported = !supportedTypes.length || (sourceVersion === '3.0'
        ? supportedTypes.includes('qasm3')
        : supportedTypes.includes('qasm') || supportedTypes.includes('qasm2'))
      if (!typeSupported) {
        this.$message.warning(`该设备驱动不支持 OpenQASM ${sourceVersion}，无法提交`)
        return
      }
      const requestData = {
        source_code: [sourceCode],
        code_type: codeType,
        // leave the job name empty unless the user typed one, matching the
        // behaviour of the QASM submission page (taskName defaults to null)
        job_name: this.jobName || null,
        description: '通过量子算力资源卡片的图形化线路编排器生成',
        job_type: 'sampling',
        job_sched_policy: 'time_precedence',
        job_priority: 5,
        driver_options: null,
        transpiler: this.transpiler,
        transpiler_options: null,
        qem_options: null,
        qec_options: null,
        circuit_aggregation: null,
        profiling: [],
        dry_run: 'false',
        shots: this.shots,
        params: null,
        options: null,
        backend: this.device.name
      }
      this.submitting = true
      submitJob(requestData)
        .then(response => {
          if (!response.error) {
            // $notify is shared with TDesign, whose notification payload uses
            // `content` rather than `message`; $message avoids an empty popup.
            this.$message.success('作业提交成功，图形化线路已提交，正在跳转到作业列表')
            this.$emit('submitted', response.result && response.result.job_id)
            this.$router.push({ path: '/jobs/', query: { highlight: response.result.job_id }})
          } else {
            this.$message.error(`作业提交失败：${response.message || '未知错误导致失败'}`)
          }
        })
        .catch(error => {
          this.$message.error(`作业提交失败：${error.message || '网络通信出现问题，请检查连接'}`)
        })
        .finally(() => {
          this.submitting = false
        })
    }
  }
}
</script>

<style lang="scss" scoped>
.circuit-composer {
  display: flex;
  min-height: 0;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 14px;
  color: var(--el-text-color-primary);
}

.composer-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 18px;
}

.toolbar-fields {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.job-name-input {
  width: 200px;
}

.field-label {
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.auto-measure {
  margin-right: 0;
}

.example-select {
  width: 172px;
  flex-shrink: 0;
}

.toolbar-actions {
  display: flex;
  margin-left: auto;
  align-items: center;
  gap: 8px;

  .el-button + .el-button {
    margin-left: 0;
  }
}

.composer-body {
  display: grid;
  min-height: 0;
  flex: 1 1 auto;
  grid-template-rows: minmax(0, 1fr);
  gap: 8px;
}

.pane-resizer {
  position: relative;
  min-height: 120px;
  border-radius: 4px;
  cursor: col-resize;
  touch-action: none;

  &::before {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 50%;
    width: 2px;
    background: var(--el-border-color-lighter);
    content: '';
    transform: translateX(-50%);
    transition: background 0.15s ease, width 0.15s ease;
  }

  &:hover::before,
  &.is-active::before {
    width: 3px;
    background: var(--el-color-primary);
  }
}

.gate-palette {
  overflow-y: auto;
  min-height: 0;
  padding: 12px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.gate-group {
  margin-bottom: 14px;
}

.gate-group-title {
  margin-bottom: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.gate-group-items {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
}

.palette-gate {
  display: flex;
  overflow: hidden;
  height: 34px;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  color: #fff;
  cursor: grab;
  font-size: 13px;
  text-overflow: ellipsis;
  user-select: none;
  white-space: nowrap;

  &:active {
    cursor: grabbing;
  }

  &.is-long-label {
    font-size: 11px;
    letter-spacing: -0.2px;
  }
}

.gate-kind-single {
  background: #2f6fd0;
}

.gate-kind-param {
  background: #7a4fd0;
}

.gate-kind-double {
  background: #1f9e8e;
}

.gate-kind-multi {
  background: #14706a;
}

.gate-kind-directive {
  background: #6b7a90;
}

.gate-kind-measure {
  background: #c2703a;
}

.palette-tip {
  margin: 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.6;
}

.circuit-area {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.circuit-scroll {
  overflow: auto;
  min-height: 0;
  padding: 12px;
  flex: 1 1 0;
}

.circuit-virtual-spacer {
  width: 100%;
  flex-shrink: 0;
  pointer-events: none;
}

.circuit-row {
  display: flex;
  align-items: center;
}

.circuit-header-row {
  height: 26px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.qubit-label {
  width: 92px;
  flex-shrink: 0;
  color: var(--el-text-color-regular);
  font-family: Consolas, 'Courier New', monospace;
  font-size: 13px;

  span {
    color: var(--el-text-color-secondary);
  }
}

.column-header {
  position: relative;
  display: flex;
  width: 64px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
}

.column-remove {
  position: absolute;
  top: -2px;
  right: 6px;
  cursor: pointer;
  font-size: 12px;

  &:hover {
    color: var(--el-color-danger);
  }
}

.column-add {
  display: flex;
  width: 28px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border: 1px dashed var(--el-border-color);
  border-radius: 4px;
  cursor: pointer;

  &:hover {
    color: var(--el-color-primary);
    border-color: var(--el-color-primary);
  }
}

.circuit-cell {
  position: relative;
  display: flex;
  width: 64px;
  height: 52px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 6px;

  &::before {
    position: absolute;
    top: 50%;
    right: 0;
    left: 0;
    height: 1px;
    background: var(--el-border-color);
    content: '';
  }

  &.is-drop-target {
    background: var(--el-color-primary-light-9);
    outline: 1px dashed var(--el-color-primary);
  }
}

.placed-gate {
  position: relative;
  z-index: 2;
  display: flex;
  min-width: 40px;
  height: 36px;
  padding: 0 4px;
  box-sizing: border-box;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  color: #fff;
  cursor: pointer;
  font-size: 14px;
  line-height: 1.1;

  &.is-selected {
    outline: 2px solid var(--el-color-warning);
  }
}

.gate-angle {
  font-size: 10px;
  white-space: nowrap;
}

.loop-block {
  position: absolute;
  z-index: 3;
  top: 4px;
  right: 4px;
  left: 4px;
  display: flex;
  box-sizing: border-box;
  padding: 8px 2px;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  overflow: hidden;
  border: 1px dashed var(--el-color-primary);
  border-radius: 6px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  cursor: grab;
  text-align: center;

  strong {
    font-size: 11px;
  }

  span,
  small {
    max-width: 100%;
    overflow: hidden;
    font-size: 10px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &.is-selected {
    outline: 2px solid var(--el-color-warning);
  }
}

.barrier-segment {
  position: absolute;
  z-index: 2;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 0;
  border-left: 2px dashed #6b7a90;
  cursor: pointer;
}

.multi-gate {
  position: absolute;
  z-index: 2;
  top: 0;
  right: 0;
  left: 0;
  cursor: pointer;
  pointer-events: none;
}

.multi-gate-wire {
  position: absolute;
  top: 26px;
  bottom: 26px;
  left: 50%;
  width: 2px;
  background: #1f9e8e;
  transform: translateX(-50%);
}

.multi-gate-node {
  position: absolute;
  left: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: auto;
  transform: translate(-50%, -50%);

  &.is-selected {
    outline: 2px solid var(--el-color-warning);
    border-radius: 6px;
  }
}

.control-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #1f9e8e;
}

.target-box {
  display: flex;
  width: 36px;
  height: 34px;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  background: #1f9e8e;
  color: #fff;
  font-size: 14px;
}

.swap-mark {
  color: #1f9e8e;
  font-size: 26px;
  line-height: 1;
  text-shadow: 0 0 3px var(--el-bg-color);
}

.circuit-footer {
  display: flex;
  padding: 10px 14px;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.submit-hint {
  color: var(--el-color-warning);
}

.qasm-panel {
  display: flex;
  min-width: 0;
  min-height: 0;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.qasm-panel-header {
  display: flex;
  padding: 8px 12px;
  flex-shrink: 0;
  align-items: center;
  gap: 6px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;

  .el-button + .el-button {
    margin-left: 0;
  }

  .copy-code-button {
    margin-left: auto;
  }
}

.qasm-version-select {
  width: 132px;
  flex-shrink: 0;
}

.qasm-monaco {
  min-height: 160px;
  flex: 1 1 auto;
}

.angle-unit {
  margin-left: 8px;
  color: var(--el-text-color-secondary);
}

.angle-presets {
  display: flex;
  margin-top: 8px;
  flex-wrap: wrap;
  gap: 6px;

  .el-button + .el-button {
    margin-left: 0;
  }
}
</style>
