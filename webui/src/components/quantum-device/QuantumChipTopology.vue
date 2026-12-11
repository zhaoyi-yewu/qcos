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
  <div class="chip-topology">
    <div class="metric-panels">
      <section class="metric-panel">
        <span class="metric-panel-title">比特性能项</span>
        <el-select v-model="selectedMetric" aria-label="比特性能项">
          <el-option
            v-for="option in metricOptions"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
        <div class="metric-range">
          <span>{{ formatMetric(qubitRange.min) }}</span>
          <div class="gradient-bar" />
          <span>{{ formatMetric(qubitRange.max) }}</span>
        </div>
      </section>
      <section class="metric-panel">
        <span class="metric-panel-title">耦合器性能项</span>
        <el-select v-model="selectedCouplerMetric" aria-label="耦合器性能项">
          <el-option
            v-for="option in couplerMetricOptions"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
        <div class="metric-range">
          <span>{{ formatMetric(couplerRange.min, selectedCouplerMetric) }}</span>
          <div class="gradient-bar" />
          <span>{{ formatMetric(couplerRange.max, selectedCouplerMetric) }}</span>
        </div>
      </section>
    </div>

    <div
      v-if="layout.nodes.length"
      ref="canvas"
      class="topology-canvas"
      :class="{ 'is-dragging': isDragging }"
      @wheel.prevent="handleWheel"
      @pointerdown="startPan"
      @pointermove="panCanvas"
      @pointerup="endPan"
      @pointercancel="endPan"
    >
      <svg
        ref="topologySvg"
        xmlns="http://www.w3.org/2000/svg"
        :viewBox="viewBox"
        :style="{ height: `${canvasHeight}px` }"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        :aria-label="`${deviceName} 芯片拓扑图`"
      >
        <g class="coupler-links">
          <line
            v-for="link in layout.links"
            :key="link.key"
            :x1="link.source.x"
            :y1="link.source.y"
            :x2="link.target.x"
            :y2="link.target.y"
            :stroke="link.color"
            :stroke-width="link.width"
            stroke-linecap="round"
          >
            <title>{{ link.label }} · {{ selectedCouplerMetricLabel }}：{{ formatMetric(link.fidelity, selectedCouplerMetric) }}</title>
          </line>
        </g>
        <g
          v-for="node in layout.nodes"
          :key="node.key"
          class="qubit-node"
          :transform="`translate(${node.x}, ${node.y})`"
        >
          <title>Q{{ node.id }} · {{ selectedMetricLabel }}：{{ formatMetric(node.value) }}</title>
          <circle
            :r="node.radius"
            :fill="node.color"
            stroke="rgba(255, 255, 255, 0.9)"
            :stroke-width="node.radius > 15 ? 2 : 1"
          />
          <text
            text-anchor="middle"
            dominant-baseline="central"
            fill="#fff"
            font-weight="600"
            :font-size="node.fontSize"
          >{{ node.id }}</text>
        </g>
      </svg>
      <div class="topology-actions" @pointerdown.stop>
        <el-button :icon="Plus" circle title="放大" aria-label="放大" @click="changeZoom(0.2)" />
        <el-button :icon="Minus" circle title="缩小" aria-label="缩小" @click="changeZoom(-0.2)" />
        <el-button :icon="Refresh" circle title="重置视图" aria-label="重置视图" @click="resetZoom" />
      </div>
      <span class="interaction-tip">滚轮缩放 · 拖拽平移</span>
    </div>
    <el-empty v-else description="暂无拓扑数据" :image-size="90" />

    <div v-if="layout.nodes.length" class="unavailable-legend">
      <div><span class="unavailable-node" />不可用（或空值）比特</div>
      <div><span class="unavailable-link" />不可用耦合器</div>
    </div>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Minus, Plus, Refresh } from '@element-plus/icons-vue'

const COLOR_STOPS = [
  { offset: 0, color: [55, 28, 91] },
  { offset: 0.5, color: [34, 151, 136] },
  { offset: 1, color: [235, 228, 55] }
]
const UNAVAILABLE_COLOR = '#a8abb2'

export default {
  name: 'QuantumChipTopology',
  props: {
    qubits: {
      type: Array,
      default: () => []
    },
    couplers: {
      type: Array,
      default: () => []
    },
    qubitCount: {
      type: [Number, String],
      default: 0
    },
    deviceName: {
      type: String,
      default: 'quantum-device'
    }
  },
  data() {
    return {
      selectedMetric: 't1',
      selectedCouplerMetric: 'cz_fidelity',
      zoom: 1,
      panX: 0,
      panY: 0,
      dragState: null,
      isDragging: false,
      Plus: markRaw(Plus),
      Minus: markRaw(Minus),
      Refresh: markRaw(Refresh),
      metricOptions: [
        { label: 'T1 (μs)', value: 't1' },
        { label: 'T2E (μs)', value: 't2' },
        { label: 'T2* (μs)', value: 't2_star' },
        { label: 'XEB 保真度', value: 'xeb_fidelity' },
        { label: 'F₀₀', value: 'readout_fidelity_0' },
        { label: 'F₁₁', value: 'readout_fidelity_1' }
      ],
      couplerMetricOptions: [
        { label: 'CZ 保真度', value: 'cz_fidelity' }
      ]
    }
  },
  computed: {
    selectedMetricLabel() {
      const option = this.metricOptions.find(item => item.value === this.selectedMetric)
      return option ? option.label : this.selectedMetric
    },
    selectedCouplerMetricLabel() {
      const option = this.couplerMetricOptions.find(item => item.value === this.selectedCouplerMetric)
      return option ? option.label : this.selectedCouplerMetric
    },
    normalizedQubits() {
      const qubitMap = new Map()
      this.qubits.forEach((item, index) => {
        if (!item || typeof item !== 'object') return
        const id = this.normalizeId(item.qubit_id ?? item.id ?? index)
        if (id !== null) {
          qubitMap.set(String(id), {
            ...item,
            qubit_id: id,
            t2: item.t2 ?? item.t2_echo ?? item.t2e,
            t2_star: item.t2_star ?? item.t2star
          })
        }
      })
      this.couplers.forEach(item => {
        const pair = this.getCouplerPair(item)
        pair.forEach(id => {
          if (!qubitMap.has(String(id))) qubitMap.set(String(id), { qubit_id: id })
        })
      })
      const count = Number(this.qubitCount)
      if (Number.isInteger(count) && count > 0) {
        for (let id = 0; id < count; id += 1) {
          if (!qubitMap.has(String(id))) qubitMap.set(String(id), { qubit_id: id })
        }
      }
      return Array.from(qubitMap.values()).sort((a, b) => this.compareIds(a.qubit_id, b.qubit_id))
    },
    normalizedCouplers() {
      const couplerMap = new Map()
      this.couplers.forEach(item => {
        const pair = this.getCouplerPair(item)
        if (pair.length !== 2) return
        const key = pair.map(String).sort().join('|')
        if (!couplerMap.has(key)) couplerMap.set(key, { ...item, pair })
      })
      return Array.from(couplerMap.values())
    },
    qubitRange() {
      return this.getValueRange(this.normalizedQubits, this.selectedMetric)
    },
    couplerRange() {
      return this.getValueRange(this.normalizedCouplers, this.selectedCouplerMetric)
    },
    isSurfaceCodeTopology() {
      if (!String(this.deviceName).toLowerCase().includes('surface')) return false
      if (this.normalizedQubits.length !== 17) return false
      return this.normalizedQubits.every((item, index) => Number(item.qubit_id) === index)
    },
    layout() {
      const positions = this.isSurfaceCodeTopology ? this.getSurfaceLayout() : this.getGridLayout()
      const nodes = this.normalizedQubits.map(item => {
        const position = positions.map.get(String(item.qubit_id))
        const value = this.toNumber(item[this.selectedMetric])
        return {
          ...position,
          id: item.qubit_id,
          key: String(item.qubit_id),
          value,
          color: this.getMetricColor(value, this.qubitRange),
          radius: positions.radius,
          fontSize: positions.radius > 15 ? 15 : Math.max(8, positions.radius * 0.75)
        }
      })
      const links = this.normalizedCouplers.map((item, index) => {
        const source = positions.map.get(String(item.pair[0]))
        const target = positions.map.get(String(item.pair[1]))
        if (!source || !target) return null
        const fidelity = this.toNumber(item[this.selectedCouplerMetric])
        return {
          key: `${item.pair.join('-')}-${index}`,
          source,
          target,
          fidelity,
          color: this.getMetricColor(fidelity, this.couplerRange),
          width: positions.radius > 15 ? 5 : 2,
          label: `C${item.pair[0]}_${item.pair[1]}`
        }
      }).filter(Boolean)
      return { nodes, links, width: positions.width, height: positions.height }
    },
    viewBox() {
      const width = this.layout.width / this.zoom
      const height = this.layout.height / this.zoom
      const x = (this.layout.width - width) / 2 + this.panX
      const y = (this.layout.height - height) / 2 + this.panY
      return `${x} ${y} ${width} ${height}`
    },
    canvasHeight() {
      if (this.normalizedQubits.length > 100) return 570
      if (this.normalizedQubits.length > 36) return 500
      return 390
    }
  },
  methods: {
    normalizeId(value) {
      if (value === null || value === undefined || value === '') return null
      if (typeof value === 'number' && Number.isFinite(value)) return value
      const text = String(value)
      const match = text.match(/-?\d+/)
      return match ? Number(match[0]) : text
    },
    compareIds(a, b) {
      const numberA = Number(a)
      const numberB = Number(b)
      if (Number.isFinite(numberA) && Number.isFinite(numberB)) return numberA - numberB
      return String(a).localeCompare(String(b))
    },
    getCouplerPair(item) {
      if (!item || typeof item !== 'object') return []
      const rawPair = Array.isArray(item.qubits) ? item.qubits : item.coupler
      if (!Array.isArray(rawPair) || rawPair.length !== 2) return []
      const pair = rawPair.map(value => this.normalizeId(value))
      return pair.every(value => value !== null) ? pair : []
    },
    toNumber(value) {
      if (value === null || value === undefined || value === '') return null
      const number = Number(value)
      return Number.isFinite(number) ? number : null
    },
    getValueRange(items, field) {
      const values = items.map(item => this.toNumber(item[field])).filter(value => value !== null)
      if (!values.length) return { min: null, max: null, avg: null }
      const min = Math.min(...values)
      const max = Math.max(...values)
      const avg = values.reduce((sum, value) => sum + value, 0) / values.length
      return { min, max, avg }
    },
    getMetricColor(value, range) {
      if (value === null || range.min === null || range.max === null) return UNAVAILABLE_COLOR
      const ratio = range.max === range.min ? 0.5 : (value - range.min) / (range.max - range.min)
      const bounded = Math.max(0, Math.min(1, ratio))
      const upperIndex = COLOR_STOPS.findIndex(stop => stop.offset >= bounded)
      if (upperIndex <= 0) return this.rgbToHex(COLOR_STOPS[0].color)
      const lower = COLOR_STOPS[upperIndex - 1]
      const upper = COLOR_STOPS[upperIndex]
      const localRatio = (bounded - lower.offset) / (upper.offset - lower.offset)
      const color = lower.color.map((channel, index) => Math.round(
        channel + (upper.color[index] - channel) * localRatio
      ))
      return this.rgbToHex(color)
    },
    rgbToHex(color) {
      return `#${color.map(channel => channel.toString(16).padStart(2, '0')).join('')}`
    },
    getSurfaceLayout() {
      const coordinates = [
        [0, 2], [1, 3], [2, 4], [1, 1], [2, 2], [3, 3], [2, 0], [3, 1],
        [4, 2], [1, 2], [2, 3], [2, 1], [3, 2], [1, 4], [4, 3], [3, 0], [0, 1]
      ]
      const map = new Map()
      coordinates.forEach(([x, y], id) => map.set(String(id), { x: 58 + x * 92, y: 58 + y * 78 }))
      return { map, radius: 22, width: 484, height: 428 }
    },
    getGridLayout() {
      const count = this.normalizedQubits.length
      const columns = Math.max(1, Math.ceil(Math.sqrt(count)))
      const rows = Math.max(1, Math.ceil(count / columns))
      const gap = count > 100 ? 52 : count > 36 ? 68 : 90
      const radius = count > 100 ? 12 : count > 36 ? 16 : 22
      const padding = radius * 2 + 24
      const map = new Map()
      this.normalizedQubits.forEach((item, index) => {
        const column = index % columns
        const row = Math.floor(index / columns)
        map.set(String(item.qubit_id), {
          x: padding + column * gap,
          y: padding + row * gap
        })
      })
      return {
        map,
        radius,
        width: (columns - 1) * gap + padding * 2,
        height: (rows - 1) * gap + padding * 2
      }
    },
    formatMetric(value, metric = this.selectedMetric) {
      const number = this.toNumber(value)
      if (number === null) return '-'
      if (['t1', 't2', 't2_star'].includes(metric)) return number.toFixed(2)
      if (['xeb_fidelity', 'cz_fidelity'].includes(metric)) return `${(number * 100).toFixed(3)}%`
      return number.toFixed(3)
    },
    changeZoom(step) {
      this.zoom = Math.max(0.6, Math.min(2.4, Number((this.zoom + step).toFixed(1))))
    },
    handleWheel(event) {
      this.changeZoom(event.deltaY < 0 ? 0.1 : -0.1)
    },
    resetZoom() {
      this.zoom = 1
      this.panX = 0
      this.panY = 0
    },
    startPan(event) {
      if (event.button !== 0) return
      this.dragState = {
        startX: event.clientX,
        startY: event.clientY,
        panX: this.panX,
        panY: this.panY
      }
      this.isDragging = true
      event.currentTarget.setPointerCapture(event.pointerId)
    },
    panCanvas(event) {
      if (!this.dragState || !this.$refs.canvas) return
      const rect = this.$refs.canvas.getBoundingClientRect()
      if (!rect.width) return
      const scale = this.layout.width / this.zoom / rect.width
      this.panX = this.dragState.panX - (event.clientX - this.dragState.startX) * scale
      this.panY = this.dragState.panY - (event.clientY - this.dragState.startY) * scale
    },
    endPan(event) {
      if (!this.dragState) return
      this.dragState = null
      this.isDragging = false
      if (event.currentTarget.hasPointerCapture(event.pointerId)) {
        event.currentTarget.releasePointerCapture(event.pointerId)
      }
    }
  }
}
</script>

<style lang="scss" scoped>
.chip-topology {
  min-width: 0;
}

.metric-panels {
  display: grid;
  margin-bottom: 16px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.metric-panel {
  min-width: 0;
  padding: 14px 16px 13px;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 9px;
  background: var(--el-bg-color);
}

.metric-panel-title {
  display: block;
  margin-bottom: 10px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.metric-panel :deep(.el-select) {
  width: 100%;
}

.metric-range {
  display: flex;
  margin-top: 12px;
  align-items: center;
  gap: 10px;
  color: var(--el-text-color-secondary);
  font-size: 11px;

  > span {
    min-width: 44px;
  }

  > span:last-child {
    text-align: right;
  }
}

.gradient-bar {
  height: 8px;
  flex: 1;
  border-radius: 8px;
  background: linear-gradient(90deg, #371c5b, #229788 50%, #ebe437);
}

.topology-canvas {
  position: relative;
  display: flex;
  overflow: hidden;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 9px;
  background:
    radial-gradient(circle at 50% 45%, rgba(52, 120, 212, 0.05), transparent 58%),
    var(--el-fill-color-extra-light);
  cursor: grab;
  touch-action: none;

  &.is-dragging {
    cursor: grabbing;
  }

  svg {
    display: block;
    width: 100%;
    max-width: 100%;
    user-select: none;
  }
}

.qubit-node {
  text {
    fill: #fff;
    font-weight: 600;
    pointer-events: none;
    user-select: none;
  }
}

.topology-actions {
  position: absolute;
  right: 12px;
  bottom: 42px;
  display: flex;
  flex-direction: column;
  gap: 8px;

  .el-button {
    margin: 0;
    background: var(--el-bg-color);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  }
}

.interaction-tip {
  position: absolute;
  bottom: 12px;
  left: 14px;
  color: var(--el-text-color-secondary);
  font-size: 11px;
  pointer-events: none;
}

.unavailable-legend {
  display: flex;
  margin-top: 12px;
  align-items: center;
  justify-content: flex-end;
  gap: 22px;
  color: var(--el-text-color-secondary);
  font-size: 12px;

  > div {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.unavailable-node {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #a8abb2;
}

.unavailable-link {
  width: 24px;
  height: 3px;
  background: #a8abb2;
}

@media (max-width: 700px) {
  .metric-panels {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .unavailable-legend {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }
}
</style>
