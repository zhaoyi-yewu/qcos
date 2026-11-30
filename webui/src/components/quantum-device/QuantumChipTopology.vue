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
    <div class="topology-toolbar">
      <div class="metric-selector">
        <span>Qubit:</span>
        <el-select v-model="selectedMetric" style="width: 220px" size="default">
          <el-option
            v-for="option in metricOptions"
            :key="option.value"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
      </div>
      <div class="topology-actions">
        <el-button :icon="Plus" circle title="放大" @click="changeZoom(0.2)" />
        <el-button :icon="Minus" circle title="缩小" @click="changeZoom(-0.2)" />
        <el-button :icon="Refresh" circle title="重置缩放" @click="resetZoom" />
        <el-button :icon="Download" @click="downloadTopology">下载</el-button>
      </div>
    </div>

    <div v-if="layout.nodes.length" class="topology-canvas">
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
            <title>{{ link.label }}，双比特门保真度：{{ formatMetric(link.fidelity, 'cz_fidelity') }}</title>
          </line>
        </g>
        <g
          v-for="node in layout.nodes"
          :key="node.key"
          class="qubit-node"
          :transform="`translate(${node.x}, ${node.y})`"
        >
          <title>Q{{ node.id }}，{{ selectedMetricLabel }}：{{ formatMetric(node.value) }}</title>
          <circle
            :r="node.radius"
            :fill="node.color"
            stroke="rgba(255, 255, 255, 0.85)"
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
    </div>
    <el-empty v-else description="暂无拓扑数据" :image-size="90" />

    <div v-if="layout.nodes.length" class="topology-legend">
      <div class="legend-block">
        <div class="legend-title">
          <span>{{ selectedMetricLabel }}</span>
          <strong>平均 {{ formatMetric(qubitRange.avg) }}</strong>
        </div>
        <div class="gradient-bar" />
        <div class="legend-values">
          <span>最小 {{ formatMetric(qubitRange.min) }}</span>
          <span>最大 {{ formatMetric(qubitRange.max) }}</span>
        </div>
      </div>
      <div class="legend-block">
        <div class="legend-title">
          <span>双比特门保真度</span>
          <strong>平均 {{ formatMetric(couplerRange.avg, 'cz_fidelity') }}</strong>
        </div>
        <div class="gradient-bar" />
        <div class="legend-values">
          <span>最小 {{ formatMetric(couplerRange.min, 'cz_fidelity') }}</span>
          <span>最大 {{ formatMetric(couplerRange.max, 'cz_fidelity') }}</span>
        </div>
      </div>
      <div class="unavailable-legend">
        <div><span class="unavailable-node" />不可用（或空值）比特</div>
        <div><span class="unavailable-link" />不可用双比特门</div>
      </div>
    </div>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Download, Minus, Plus, Refresh } from '@element-plus/icons-vue'

const COLOR_STOPS = [
  { offset: 0, color: [45, 212, 191] },
  { offset: 0.52, color: [37, 99, 235] },
  { offset: 1, color: [124, 58, 237] }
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
      selectedMetric: 'xeb_fidelity',
      zoom: 1,
      Plus: markRaw(Plus),
      Minus: markRaw(Minus),
      Refresh: markRaw(Refresh),
      Download: markRaw(Download),
      metricOptions: [
        { label: '单比特门保真度', value: 'xeb_fidelity' },
        { label: 'T1 (μs)', value: 't1' },
        { label: 'T2 (μs)', value: 't2' }
      ]
    }
  },
  computed: {
    selectedMetricLabel() {
      const option = this.metricOptions.find(item => item.value === this.selectedMetric)
      return option ? option.label : this.selectedMetric
    },
    normalizedQubits() {
      const qubitMap = new Map()
      this.qubits.forEach((item, index) => {
        if (!item || typeof item !== 'object') return
        const id = this.normalizeId(item.qubit_id ?? item.id ?? index)
        if (id !== null) qubitMap.set(String(id), { ...item, qubit_id: id })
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
      return this.getValueRange(this.normalizedCouplers, 'cz_fidelity')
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
        const fidelity = this.toNumber(item.cz_fidelity)
        return {
          key: `${item.pair.join('-')}-${index}`,
          source,
          target,
          fidelity,
          color: this.getMetricColor(fidelity, this.couplerRange),
          width: positions.radius > 15 ? 5 : 2,
          label: `Q${item.pair[0]} — Q${item.pair[1]}`
        }
      }).filter(Boolean)
      return { nodes, links, width: positions.width, height: positions.height }
    },
    viewBox() {
      const width = this.layout.width / this.zoom
      const height = this.layout.height / this.zoom
      const x = (this.layout.width - width) / 2
      const y = (this.layout.height - height) / 2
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
      return ['t1', 't2'].includes(metric) ? number.toFixed(2) : number.toFixed(5)
    },
    changeZoom(step) {
      this.zoom = Math.max(0.6, Math.min(2.4, Number((this.zoom + step).toFixed(1))))
    },
    resetZoom() {
      this.zoom = 1
    },
    downloadTopology() {
      if (!this.$refs.topologySvg) return
      const source = new XMLSerializer().serializeToString(this.$refs.topologySvg)
      const blob = new Blob([source], { type: 'image/svg+xml;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      const filename = String(this.deviceName).replace(/[\\/:*?"<>|]/g, '_')
      link.href = url
      link.download = `${filename}-chip-topology.svg`
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    }
  }
}
</script>

<style lang="scss" scoped>
.chip-topology {
  min-width: 0;
}

.topology-toolbar {
  display: flex;
  margin-bottom: 14px;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.metric-selector {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.topology-actions {
  display: flex;
  align-items: center;
  gap: 0;
}

.topology-canvas {
  display: flex;
  overflow: hidden;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 8px;
  background:
    radial-gradient(circle at 50% 45%, rgba(52, 120, 212, 0.06), transparent 58%),
    var(--el-fill-color-extra-light);

  svg {
    display: block;
    width: 100%;
    max-width: 100%;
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

.topology-legend {
  display: grid;
  margin-top: 16px;
  grid-template-columns: minmax(180px, 1fr) minmax(180px, 1fr) auto;
  gap: 28px;
}

.legend-title,
.legend-values {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--el-text-color-secondary);
  font-size: 12px;

  strong {
    color: var(--el-text-color-primary);
    font-weight: 500;
  }
}

.gradient-bar {
  height: 7px;
  margin: 9px 0 7px;
  border-radius: 10px;
  background: linear-gradient(90deg, #2dd4bf, #2563eb 52%, #7c3aed);
}

.unavailable-legend {
  display: flex;
  min-width: 150px;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
  color: var(--el-text-color-secondary);
  font-size: 12px;

  > div {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.unavailable-node {
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: #a8abb2;
}

.unavailable-link {
  width: 25px;
  height: 3px;
  background: #a8abb2;
}

@media (max-width: 760px) {
  .topology-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .metric-selector {
    width: 100%;
  }

  .metric-selector :deep(.el-select) {
    flex: 1;
  }

  .topology-legend {
    grid-template-columns: 1fr;
    gap: 16px;
  }

  .unavailable-legend {
    flex-direction: row;
    flex-wrap: wrap;
  }
}
</style>
