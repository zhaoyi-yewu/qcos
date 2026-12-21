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
  <div ref="topologyRoot" class="cytoscape-topology">
    <div class="metric-panels">
      <section class="metric-panel">
        <span class="metric-panel-title">比特性能项</span>
        <el-select v-model="selectedMetric" size="small" aria-label="比特性能项">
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
        <el-select v-model="selectedCouplerMetric" size="small" aria-label="耦合器性能项">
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

    <div v-if="hasGraph" class="cytoscape-header">
      <div class="qubit-search">
        <el-input
          v-model="qubitSearch"
          class="qubit-search-input"
          size="small"
          clearable
          :prefix-icon="Search"
          placeholder="搜索量子比特，如 Q12"
          aria-label="搜索量子比特"
          @keyup.enter="locateQubit"
          @clear="clearSearchHighlight"
        />
        <el-button size="small" @click="locateQubit">定位</el-button>
      </div>
      <div class="cytoscape-actions">
        <div class="view-mode-selector">
          <span>拓扑维度</span>
          <el-select
            v-model="viewMode"
            class="view-mode-select"
            size="small"
            aria-label="选择二维或三维拓扑"
            @change="onViewModeChange"
          >
            <el-option label="2D 拓扑" value="2d" />
            <el-option label="3D 拓扑" value="3d" />
          </el-select>
        </div>
        <div class="layout-selector">
          <span>布局</span>
          <el-select
            v-model="selectedLayout"
            class="layout-select"
            size="small"
            :aria-label="viewMode === '2d' ? '选择 2D 布局' : '选择 3D 布局'"
            @change="runLayout"
          >
            <el-option
              v-for="option in layoutOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </div>
        <el-button :icon="Refresh" size="small" @click="runLayout">重新布局</el-button>
        <el-button :icon="FullScreen" size="small" @click="fitGraph">适应画布</el-button>
        <el-button
          :icon="FullScreen"
          size="small"
          :aria-pressed="isFullscreen"
          @click="toggleFullscreen"
        >{{ isFullscreen ? '退出全屏' : '全屏' }}</el-button>
      </div>
    </div>

    <div
      v-show="hasGraph && viewMode === '2d'"
      ref="cytoscapeContainer"
      class="cytoscape-canvas"
      :style="canvasStyle"
      role="img"
      :aria-label="`${deviceName} Cytoscape 2D 拓扑图`"
    />
    <div
      v-show="hasGraph && viewMode === '3d'"
      ref="force3DContainer"
      class="cytoscape-canvas force-3d-canvas"
      :style="canvasStyle"
      role="img"
      :aria-label="`${deviceName} Three.js 3D 拓扑图`"
    />
    <div
      v-if="tooltip.visible"
      ref="topologyTooltip"
      class="topology-tooltip"
      :style="{ left: `${tooltip.left}px`, top: `${tooltip.top}px` }"
      role="tooltip"
    >
      <div class="tooltip-title">{{ tooltip.title }}</div>
      <div v-for="row in tooltip.rows" :key="row.label" class="tooltip-row">
        <span>{{ row.label }}</span>
        <strong>{{ row.value }}</strong>
      </div>
    </div>
    <el-empty v-if="!hasGraph" description="暂无拓扑信息" :image-size="90" />

    <div v-if="hasGraph" class="topology-legend">
      <span class="interaction-tip">{{ interactionTip }}</span>
      <div class="unavailable-legend">
        <div><span class="unavailable-node" />不可用（或空值）比特</div>
        <div><span class="unavailable-link" />不可用耦合器</div>
      </div>
    </div>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { FullScreen, Refresh, Search } from '@element-plus/icons-vue'
import ForceGraph3D from '3d-force-graph'
import cytoscape from 'cytoscape'
import cytoscapeDagre from 'cytoscape-dagre'
import * as THREE from 'three'
import { computeChipLayout } from './chipOrthogonalLayout'

cytoscape.use(cytoscapeDagre)

const LAYOUT_OPTIONS_2D = [
  { label: 'Chip 顺序正交', value: 'chip' },
  { label: 'CoSE 力导向', value: 'cose' },
  { label: 'Dagre 分层', value: 'dagre' },
  { label: 'Circular 环形', value: 'circle' },
  { label: 'Concentric 同心圆', value: 'concentric' },
  { label: 'Grid 网格', value: 'grid' },
  { label: 'Breadthfirst 广度优先', value: 'breadthfirst' }
]
const LAYOUT_OPTIONS_3D = [
  { label: 'Chip 立体分层', value: 'chip' },
  { label: 'Force 三维力导向', value: 'force' },
  { label: 'Spherical 球形', value: 'sphere' },
  { label: 'Grid 立体网格', value: 'grid' }
]
const COLOR_STOPS = [
  { offset: 0, color: [55, 28, 91] },
  { offset: 0.5, color: [34, 151, 136] },
  { offset: 1, color: [235, 228, 55] }
]
const UNAVAILABLE_COLOR = '#a8abb2'

export default {
  name: 'QuantumChipCytoscapeTopology',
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
      cy: null,
      force3D: null,
      force3DNodeObjects: markRaw(new Map()),
      force3DPointerMove: null,
      force3DFitFrame: null,
      fitGraphTimer: null,
      highlightedQubitId: null,
      lastPointer: { x: 0, y: 0 },
      resizeObserver: null,
      pendingFit: false,
      viewMode: '2d',
      isFullscreen: false,
      selectedMetric: 't1',
      selectedCouplerMetric: 'cz_fidelity',
      qubitSearch: '',
      tooltip: {
        visible: false,
        title: '',
        rows: [],
        left: 0,
        top: 0
      },
      selectedLayout: 'chip',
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
      ],
      Refresh: markRaw(Refresh),
      FullScreen: markRaw(FullScreen),
      Search: markRaw(Search)
    }
  },
  computed: {
    layoutOptions() {
      return this.viewMode === '2d' ? LAYOUT_OPTIONS_2D : LAYOUT_OPTIONS_3D
    },
    interactionTip() {
      return this.viewMode === '2d'
        ? '滚轮缩放 · 拖拽平移'
        : '左键旋转 · 右键平移 · 滚轮缩放 · 点击比特定位'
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
    graphData() {
      const nodes = this.normalizedQubits.map(item => ({
        data: {
          id: String(item.qubit_id),
          label: String(item.qubit_id),
          color: this.getMetricColor(this.toNumber(item[this.selectedMetric]), this.qubitRange)
        }
      }))
      const edges = this.normalizedCouplers.map((item, index) => ({
        data: {
          id: `coupler-${item.pair.map(String).join('-')}-${index}`,
          source: String(item.pair[0]),
          target: String(item.pair[1]),
          color: this.getMetricColor(
            this.toNumber(item[this.selectedCouplerMetric]),
            this.couplerRange
          )
        }
      }))
      return { nodes, edges }
    },
    hasGraph() {
      return this.graphData.nodes.length > 0
    },
    canvasHeight() {
      if (this.graphData.nodes.length > 100) return 570
      if (this.graphData.nodes.length > 36) return 500
      return 390
    },
    canvasStyle() {
      if (this.isFullscreen) return { height: 'auto', flex: '1 1 auto', minHeight: '0' }
      return { height: `${this.canvasHeight}px` }
    },
    nodeSize() {
      const count = this.graphData.nodes.length
      if (count > 100) return 24
      if (count > 36) return 32
      return 44
    },
    nodeFontSize() {
      const radius = this.nodeSize / 2
      return radius > 15 ? 15 : Math.max(8, radius * 0.75)
    },
    edgeWidth() {
      return this.nodeSize / 2 > 15 ? 5 : 2
    }
  },
  watch: {
    graphData() {
      this.qubitSearch = ''
      this.$nextTick(() => this.renderGraph())
    }
  },
  mounted() {
    this.renderGraph()
    document.addEventListener('fullscreenchange', this.onFullscreenChange)
    if (typeof ResizeObserver !== 'undefined') {
      this.resizeObserver = markRaw(new ResizeObserver(() => {
        if (this.viewMode === '3d' && this.force3D) {
          const container = this.$refs.force3DContainer
          if (container) this.force3D.width(container.clientWidth).height(container.clientHeight)
        } else if (this.cy) {
          this.cy.resize()
        }
        // Drawer expansion/restoration and viewport changes resize the canvas
        // without replacing the graph. Debounce fitting so the final layout is
        // centered only after the container size has settled.
        this.scheduleFitGraph()
      }))
      this.resizeObserver.observe(this.$refs.cytoscapeContainer)
      this.resizeObserver.observe(this.$refs.force3DContainer)
    }
  },
  beforeUnmount() {
    document.removeEventListener('fullscreenchange', this.onFullscreenChange)
    if (this.fitGraphTimer !== null) {
      clearTimeout(this.fitGraphTimer)
      this.fitGraphTimer = null
    }
    if (this.resizeObserver) {
      this.resizeObserver.disconnect()
      this.resizeObserver = null
    }
    this.destroyGraph()
  },
  activated() {
    this.$nextTick(() => this.fitGraph())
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
      if (!values.length) return { min: null, max: null }
      return { min: Math.min(...values), max: Math.max(...values) }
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
    formatMetric(value, metric = this.selectedMetric) {
      const number = this.toNumber(value)
      if (number === null) return '-'
      if (['t1', 't2', 't2_star'].includes(metric)) return number.toFixed(2)
      if (['xeb_fidelity', 'cz_fidelity'].includes(metric)) return `${(number * 100).toFixed(3)}%`
      return number.toFixed(3)
    },
    getQubitLabel(id) {
      const text = String(id)
      return text.toUpperCase().startsWith('Q') ? text.toUpperCase() : `Q${text}`
    },
    getTooltipPointer(event) {
      const originalEvent = event.originalEvent
      if (originalEvent && Number.isFinite(originalEvent.clientX)) {
        return { x: originalEvent.clientX, y: originalEvent.clientY }
      }
      if (Number.isFinite(event.clientX) && Number.isFinite(event.clientY)) {
        return { x: event.clientX, y: event.clientY }
      }
      const container = this.viewMode === '3d'
        ? this.$refs.force3DContainer
        : this.$refs.cytoscapeContainer
      const rect = container ? container.getBoundingClientRect() : { left: 0, top: 0 }
      const element = event.target
      let position = event.renderedPosition
      if (!position && element.isNode()) position = element.renderedPosition()
      if (!position && element.isEdge()) {
        const source = element.source().renderedPosition()
        const target = element.target().renderedPosition()
        position = { x: (source.x + target.x) / 2, y: (source.y + target.y) / 2 }
      }
      if (!position) position = { x: 0, y: 0 }
      return { x: rect.left + position.x, y: rect.top + position.y }
    },
    updateTooltipPosition(event) {
      if (!this.tooltip.visible) return
      const pointer = this.getTooltipPointer(event)
      const tooltip = this.$refs.topologyTooltip
      const width = tooltip ? tooltip.offsetWidth : 220
      const height = tooltip ? tooltip.offsetHeight : 180
      const offset = 14
      const padding = 8
      const viewportWidth = window.innerWidth || document.documentElement.clientWidth
      const viewportHeight = window.innerHeight || document.documentElement.clientHeight
      let left = pointer.x + offset
      let top = pointer.y + offset
      if (left + width > viewportWidth - padding) left = pointer.x - width - offset
      if (top + height > viewportHeight - padding) top = pointer.y - height - offset
      const maxLeft = Math.max(padding, viewportWidth - width - padding)
      const maxTop = Math.max(padding, viewportHeight - height - padding)
      this.tooltip.left = Math.max(padding, Math.min(left, maxLeft))
      this.tooltip.top = Math.max(padding, Math.min(top, maxTop))
    },
    showTooltip(event, title, rows) {
      const pointer = this.getTooltipPointer(event)
      this.tooltip = {
        visible: true,
        title,
        rows,
        left: pointer.x + 14,
        top: pointer.y + 14
      }
      this.$nextTick(() => this.updateTooltipPosition(event))
    },
    showQubitTooltip(event) {
      const id = event.target.id()
      const item = this.normalizedQubits.find(qubit => String(qubit.qubit_id) === id)
      if (!item) return
      this.showTooltip(event, `量子比特 ${this.getQubitLabel(id)}`, [
        { label: 'T1 (μs)', value: this.formatMetric(item.t1, 't1') },
        { label: 'T2E (μs)', value: this.formatMetric(item.t2, 't2') },
        { label: 'T2* (μs)', value: this.formatMetric(item.t2_star, 't2_star') },
        { label: 'XEB 保真度', value: this.formatMetric(item.xeb_fidelity, 'xeb_fidelity') },
        { label: 'F₀₀', value: this.formatMetric(item.readout_fidelity_0, 'readout_fidelity_0') },
        { label: 'F₁₁', value: this.formatMetric(item.readout_fidelity_1, 'readout_fidelity_1') }
      ])
    },
    showCouplerTooltip(event) {
      const source = event.target.source().id()
      const target = event.target.target().id()
      const item = this.normalizedCouplers.find(coupler => {
        const pair = coupler.pair.map(String)
        return pair.includes(source) && pair.includes(target)
      }) || {}
      this.showTooltip(event, `耦合器 C${source}_${target}`, [
        {
          label: '连接比特',
          value: `${this.getQubitLabel(source)} ↔ ${this.getQubitLabel(target)}`
        },
        {
          label: 'CZ 保真度',
          value: this.formatMetric(item.cz_fidelity, 'cz_fidelity')
        }
      ])
    },
    moveTooltip(event) {
      if (this.tooltip.visible) this.updateTooltipPosition(event)
    },
    hideTooltip() {
      this.tooltip.visible = false
    },
    bindTooltipEvents() {
      this.cy.on('mouseover', 'node', this.showQubitTooltip)
      this.cy.on('mousemove', 'node', this.moveTooltip)
      this.cy.on('mouseout', 'node', this.hideTooltip)
      this.cy.on('mouseover', 'edge', this.showCouplerTooltip)
      this.cy.on('mousemove', 'edge', this.moveTooltip)
      this.cy.on('mouseout', 'edge', this.hideTooltip)
      this.cy.on('pan zoom layoutstart grabon', this.hideTooltip)
    },
    clearSearchHighlight() {
      this.highlightedQubitId = null
      this.update3DHighlight()
      if (this.cy) this.cy.nodes().removeClass('search-hit').unselect()
    },
    locateQubit() {
      if (this.viewMode === '3d') {
        this.locate3DQubit()
        return
      }
      if (!this.cy) return
      const query = this.qubitSearch.trim()
      this.clearSearchHighlight()
      if (!query) {
        this.$message.warning('请输入量子比特编号')
        return
      }
      const id = this.normalizeId(query)
      const node = id === null ? null : this.cy.getElementById(String(id))
      if (!node || !node.length) {
        this.$message.warning(`未找到量子比特 ${query}`)
        return
      }
      node.addClass('search-hit').select()
      const zoom = Math.min(this.cy.maxZoom(), Math.max(this.cy.zoom(), 1.6))
      const position = node.position()
      const width = this.cy.width()
      const height = this.cy.height()
      this.cy.animate({
        zoom,
        pan: {
          x: width / 2 - position.x * zoom,
          y: height / 2 - position.y * zoom
        }
      }, { duration: 300 })
    },
    onViewModeChange() {
      if (!this.layoutOptions.some(option => option.value === this.selectedLayout)) {
        this.selectedLayout = 'chip'
      }
      this.clearSearchHighlight()
      this.$nextTick(() => this.renderGraph())
    },
    async toggleFullscreen() {
      const root = this.$refs.topologyRoot
      if (!root) return
      try {
        if (document.fullscreenElement) await document.exitFullscreen()
        else await root.requestFullscreen()
      } catch {
        this.$message.error('当前浏览器无法切换全屏，请检查浏览器权限')
      }
    },
    onFullscreenChange() {
      this.isFullscreen = document.fullscreenElement === this.$refs.topologyRoot
      this.hideTooltip()
      this.$nextTick(() => this.fitGraph())
    },
    get3DGraphData() {
      const data = {
        nodes: this.normalizedQubits.map(item => ({
          id: String(item.qubit_id),
          label: this.getQubitLabel(item.qubit_id),
          color: this.getMetricColor(this.toNumber(item[this.selectedMetric]), this.qubitRange),
          qubit: item
        })),
        links: this.normalizedCouplers.map(item => ({
          source: String(item.pair[0]),
          target: String(item.pair[1]),
          color: this.getMetricColor(
            this.toNumber(item[this.selectedCouplerMetric]),
            this.couplerRange
          ),
          coupler: item
        }))
      }
      const positions = this.get3DPositions(data.nodes, data.links)
      const fixed = this.selectedLayout !== 'force'
      data.nodes.forEach(node => {
        const position = positions.get(node.id) || { x: 0, y: 0, z: 0 }
        Object.assign(node, position)
        if (fixed) {
          node.fx = position.x
          node.fy = position.y
          node.fz = position.z
        }
      })
      return data
    },
    get3DPositions(nodes, links) {
      const count = nodes.length
      const dense = count > 100
      if (this.selectedLayout === 'sphere') {
        const radius = Math.max(110, Math.sqrt(count) * 58)
        const goldenAngle = Math.PI * (3 - Math.sqrt(5))
        return new Map(nodes.map((node, index) => {
          const y = count === 1 ? 0 : 1 - (index / (count - 1)) * 2
          const ringRadius = Math.sqrt(Math.max(0, 1 - y * y))
          const angle = goldenAngle * index
          return [node.id, {
            x: Math.cos(angle) * ringRadius * radius,
            y: y * radius,
            z: Math.sin(angle) * ringRadius * radius
          }]
        }))
      }
      if (this.selectedLayout === 'grid') {
        const side = Math.max(1, Math.ceil(Math.cbrt(count)))
        const spacing = dense ? 70 : 100
        const center = (side - 1) / 2
        return new Map(nodes.map((node, index) => [node.id, {
          x: (index % side - center) * spacing,
          y: (Math.floor(index / side) % side - center) * spacing,
          z: (Math.floor(index / (side * side)) - center) * spacing
        }]))
      }

      // Keep the physical chip adjacency recognisable, then separate adjacent
      // lattice sites into shallow depth layers to expose crossing couplers.
      const spacing = dense ? 72 : 100
      const { positions } = computeChipLayout(
        nodes.map(node => node.id),
        links,
        { spacing }
      )
      const xValues = nodes.map(node => positions[node.id]?.x || 0)
      const yValues = nodes.map(node => positions[node.id]?.y || 0)
      const centerX = (Math.min(...xValues) + Math.max(...xValues)) / 2
      const centerY = (Math.min(...yValues) + Math.max(...yValues)) / 2
      const layerSpacing = dense ? 18 : 26
      return new Map(nodes.map(node => {
        const position = positions[node.id] || { x: 0, y: 0 }
        const latticeX = Math.round(position.x / spacing)
        const latticeY = Math.round(position.y / spacing)
        const layer = ((latticeX + latticeY) % 3 + 3) % 3 - 1
        return [node.id, {
          x: position.x - centerX,
          y: position.y - centerY,
          z: layer * layerSpacing
        }]
      }))
    },
    create3DNodeObject(node) {
      const count = this.graphData.nodes.length
      const radius = count > 100 ? 4.5 : count > 36 ? 6 : 8
      const group = new THREE.Group()
      const sphere = new THREE.Mesh(
        new THREE.SphereGeometry(radius, 20, 16),
        new THREE.MeshStandardMaterial({
          color: node.color || UNAVAILABLE_COLOR,
          roughness: 0.35,
          metalness: 0.18,
          emissive: node.color || UNAVAILABLE_COLOR,
          emissiveIntensity: 0.08
        })
      )
      group.add(sphere)

      const halo = new THREE.Mesh(
        new THREE.SphereGeometry(radius * 1.4, 16, 12),
        new THREE.MeshBasicMaterial({
          color: '#f59e0b',
          wireframe: true,
          transparent: true,
          opacity: 0.95,
          depthTest: false
        })
      )
      halo.visible = String(node.id) === String(this.highlightedQubitId)
      halo.renderOrder = 8
      group.add(halo)

      const labelCanvas = document.createElement('canvas')
      labelCanvas.width = 256
      labelCanvas.height = 80
      const context = labelCanvas.getContext('2d')
      context.font = '600 34px sans-serif'
      context.textAlign = 'center'
      context.textBaseline = 'middle'
      context.lineWidth = 7
      context.strokeStyle = 'rgba(255, 255, 255, 0.92)'
      context.strokeText(node.label, 128, 40)
      context.fillStyle = '#172554'
      context.fillText(node.label, 128, 40)
      const texture = new THREE.CanvasTexture(labelCanvas)
      texture.colorSpace = THREE.SRGBColorSpace
      const label = new THREE.Sprite(new THREE.SpriteMaterial({
        map: texture,
        transparent: true,
        depthTest: false
      }))
      const labelWidth = count > 100 ? 24 : 32
      label.scale.set(labelWidth, labelWidth * 80 / 256, 1)
      label.position.set(0, radius + 10, 0)
      label.renderOrder = 9
      group.add(label)

      group.userData.halo = halo
      this.force3DNodeObjects.set(String(node.id), group)
      return group
    },
    get3DLinkId(value) {
      return typeof value === 'object' && value !== null ? value.id : value
    },
    show3DQubitTooltip(node) {
      const item = node.qubit || {}
      this.showTooltip({
        clientX: this.lastPointer.x,
        clientY: this.lastPointer.y
      }, `量子比特 ${node.label}`, [
        { label: 'T1 (μs)', value: this.formatMetric(item.t1, 't1') },
        { label: 'T2E (μs)', value: this.formatMetric(item.t2, 't2') },
        { label: 'T2* (μs)', value: this.formatMetric(item.t2_star, 't2_star') },
        { label: 'XEB 保真度', value: this.formatMetric(item.xeb_fidelity, 'xeb_fidelity') },
        { label: 'F₀₀', value: this.formatMetric(item.readout_fidelity_0, 'readout_fidelity_0') },
        { label: 'F₁₁', value: this.formatMetric(item.readout_fidelity_1, 'readout_fidelity_1') }
      ])
    },
    show3DCouplerTooltip(link) {
      const source = this.get3DLinkId(link.source)
      const target = this.get3DLinkId(link.target)
      const item = link.coupler || {}
      this.showTooltip({
        clientX: this.lastPointer.x,
        clientY: this.lastPointer.y
      }, `耦合器 C${source}_${target}`, [
        {
          label: '连接比特',
          value: `${this.getQubitLabel(source)} ↔ ${this.getQubitLabel(target)}`
        },
        {
          label: 'CZ 保真度',
          value: this.formatMetric(item.cz_fidelity, 'cz_fidelity')
        }
      ])
    },
    update3DHighlight() {
      this.force3DNodeObjects.forEach((object, id) => {
        if (object.userData.halo) {
          object.userData.halo.visible = id === String(this.highlightedQubitId)
        }
      })
    },
    focus3DNode(node) {
      if (!this.force3D || !node) return
      if (![node.x, node.y, node.z].every(Number.isFinite)) return
      this.highlightedQubitId = String(node.id)
      this.update3DHighlight()
      const target = new THREE.Vector3(node.x, node.y, node.z)
      const camera = this.force3D.camera()
      const direction = new THREE.Vector3().copy(camera.position).sub(target)
      if (direction.length() < 0.001) direction.set(1, -0.6, 1)
      direction.normalize()
      const currentDistance = camera.position.distanceTo(target)
      const distance = Math.max(55, Math.min(130, currentDistance))
      const destination = target.clone().add(direction.multiplyScalar(distance))
      this.force3D.cameraPosition(destination, target, 650)
    },
    locate3DQubit() {
      if (!this.force3D) return
      const query = this.qubitSearch.trim()
      this.clearSearchHighlight()
      if (!query) {
        this.$message.warning('请输入量子比特编号')
        return
      }
      const id = this.normalizeId(query)
      const node = id === null ? null : this.force3D.graphData().nodes.find(item => (
        String(item.id) === String(id)
      ))
      if (!node) {
        this.$message.warning(`未找到量子比特 ${query}`)
        return
      }
      this.focus3DNode(node)
    },
    schedule3DFit() {
      const graph = this.force3D
      if (!graph) return
      if (this.force3DFitFrame !== null) cancelAnimationFrame(this.force3DFitFrame)
      this.force3DFitFrame = requestAnimationFrame(() => {
        this.force3DFitFrame = null
        if (this.force3D === graph) this.fitGraph()
      })
    },
    render3DGraph() {
      this.destroy3DGraph()
      const container = this.$refs.force3DContainer
      if (!this.hasGraph || !container) return
      this.pendingFit = true
      this.force3DPointerMove = event => {
        this.lastPointer = { x: event.clientX, y: event.clientY }
        if (this.tooltip.visible) this.updateTooltipPosition(event)
      }
      container.addEventListener('pointermove', this.force3DPointerMove)

      const graph = markRaw(ForceGraph3D({ controlType: 'orbit' })(container))
      this.force3D = graph
      const isForceLayout = this.selectedLayout === 'force'
      const dense = this.graphData.nodes.length > 100
      graph
        .width(container.clientWidth)
        .height(container.clientHeight)
        .backgroundColor('rgba(0, 0, 0, 0)')
        .showNavInfo(false)
        .numDimensions(3)
        .nodeLabel(() => '')
        .linkLabel(() => '')
        .nodeThreeObject(node => this.create3DNodeObject(node))
        .nodeThreeObjectExtend(false)
        .linkColor(link => link.color)
        .linkWidth(Math.max(1.2, this.edgeWidth * 0.45))
        .linkOpacity(0.78)
        .linkResolution(6)
        .warmupTicks(isForceLayout ? 30 : 0)
        .cooldownTicks(isForceLayout ? 180 : 0)
        .cooldownTime(2500)
        .d3AlphaDecay(0.03)
        .d3VelocityDecay(0.35)
        .onNodeHover(node => {
          container.style.cursor = node ? 'pointer' : 'grab'
          if (node) this.show3DQubitTooltip(node)
          else this.hideTooltip()
        })
        .onLinkHover(link => {
          container.style.cursor = link ? 'pointer' : 'grab'
          if (link) this.show3DCouplerTooltip(link)
          else this.hideTooltip()
        })
        .onNodeClick((node, event) => {
          if (event) this.lastPointer = { x: event.clientX, y: event.clientY }
          this.focus3DNode(node)
          this.show3DQubitTooltip(node)
        })
        .onBackgroundClick(() => this.hideTooltip())
        .onEngineStop(() => this.schedule3DFit())
        .graphData(this.get3DGraphData())

      if (isForceLayout) {
        const chargeForce = graph.d3Force('charge')
        const linkForce = graph.d3Force('link')
        if (chargeForce) chargeForce.strength(dense ? -130 : -220)
        if (linkForce) linkForce.distance(dense ? 62 : 88)
      }

      const scene = graph.scene()
      scene.add(new THREE.AmbientLight('#ffffff', 1.6))
      const directionalLight = new THREE.DirectionalLight('#ffffff', 2.2)
      directionalLight.position.set(160, -220, 280)
      scene.add(directionalLight)
      const gridSize = Math.max(280, Math.ceil(Math.sqrt(this.graphData.nodes.length)) * 105)
      const grid = new THREE.GridHelper(gridSize, 16, '#94a3b8', '#cbd5e1')
      grid.position.y = -gridSize * 0.36
      grid.material.transparent = true
      grid.material.opacity = 0.16
      scene.add(grid)
      graph.cameraPosition({ x: 0, y: 0, z: Math.max(320, gridSize * 1.25) })
      graph.controls().enableDamping = true
      graph.controls().dampingFactor = 0.08
      graph.controls().minDistance = 35
      graph.controls().maxDistance = 3500
      graph.renderer().setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
      this.$nextTick(() => this.schedule3DFit())
    },
    dispose3DNodeObjects() {
      this.force3DNodeObjects.forEach(object => {
        object.traverse(child => {
          if (child.geometry) child.geometry.dispose()
          if (!child.material) return
          const materials = Array.isArray(child.material) ? child.material : [child.material]
          materials.forEach(material => {
            if (material.map) material.map.dispose()
            material.dispose()
          })
        })
      })
      this.force3DNodeObjects = markRaw(new Map())
    },
    destroy3DGraph() {
      const container = this.$refs.force3DContainer
      if (container && this.force3DPointerMove) {
        container.removeEventListener('pointermove', this.force3DPointerMove)
      }
      this.force3DPointerMove = null
      if (this.force3DFitFrame !== null) {
        cancelAnimationFrame(this.force3DFitFrame)
        this.force3DFitFrame = null
      }
      this.dispose3DNodeObjects()
      if (this.force3D) {
        const graph = this.force3D
        this.force3D = null
        graph._destructor()
      }
      if (container) container.replaceChildren()
    },
    getLayoutOptions() {
      const dense = this.graphData.nodes.length > 100
      const common = { animate: false, fit: true, padding: 32 }
      if (this.selectedLayout === 'chip') {
        const { positions } = computeChipLayout(
          this.graphData.nodes.map(node => node.data.id),
          this.graphData.edges.map(edge => edge.data),
          { spacing: dense ? 52 : 76 }
        )
        return {
          ...common,
          name: 'preset',
          positions: node => positions[node.id()] || { x: 0, y: 0 }
        }
      }
      if (this.selectedLayout === 'dagre') {
        return {
          ...common,
          name: 'dagre',
          rankDir: 'LR',
          ranker: 'network-simplex',
          acyclicer: 'greedy',
          nodeSep: dense ? 18 : 32,
          edgeSep: 8,
          rankSep: dense ? 46 : 72,
          nodeDimensionsIncludeLabels: true
        }
      }
      if (this.selectedLayout === 'circle') {
        return {
          ...common,
          name: 'circle',
          avoidOverlap: true,
          spacingFactor: dense ? 1 : 1.25,
          startAngle: -Math.PI / 2
        }
      }
      if (this.selectedLayout === 'concentric') {
        return {
          ...common,
          name: 'concentric',
          avoidOverlap: true,
          minNodeSpacing: dense ? 12 : 24
        }
      }
      if (this.selectedLayout === 'grid') {
        return {
          ...common,
          name: 'grid',
          avoidOverlap: true,
          avoidOverlapPadding: dense ? 8 : 12,
          condense: false
        }
      }
      if (this.selectedLayout === 'breadthfirst') {
        return {
          ...common,
          name: 'breadthfirst',
          directed: false,
          circle: false,
          grid: true,
          avoidOverlap: true,
          spacingFactor: dense ? 0.9 : 1.25
        }
      }
      return {
        ...common,
        name: 'cose',
        randomize: true,
        componentSpacing: dense ? 36 : 56,
        nodeRepulsion: dense ? 3500 : 6500,
        nodeOverlap: 20,
        idealEdgeLength: dense ? 46 : 72,
        edgeElasticity: 45,
        gravity: 0.25,
        numIter: 1000
      }
    },
    getGraphStyle() {
      return [
        {
          selector: 'node',
          style: {
            'background-color': 'data(color)',
            'border-color': 'rgba(255, 255, 255, 0.85)',
            'border-width': this.graphData.nodes.length > 100 ? 1 : 2,
            width: this.nodeSize,
            height: this.nodeSize,
            label: 'data(label)',
            color: '#fff',
            'font-size': this.nodeFontSize,
            'font-weight': 600,
            'text-valign': 'center',
            'text-halign': 'center',
            'text-outline-width': 1,
            'text-outline-color': 'rgba(0, 0, 0, 0.18)',
            'overlay-opacity': 0
          }
        },
        {
          selector: 'edge',
          style: {
            width: this.edgeWidth,
            'line-color': 'data(color)',
            'curve-style': 'straight',
            'overlay-opacity': 0
          }
        },
        {
          selector: 'node:selected',
          style: {
            'border-color': '#f59e0b',
            'border-width': 3
          }
        },
        {
          selector: 'edge:selected',
          style: {
            width: 4,
            'line-color': '#f59e0b'
          }
        },
        {
          selector: 'node.search-hit',
          style: {
            'border-color': '#f59e0b',
            'border-width': 4,
            'overlay-color': '#f59e0b',
            'overlay-opacity': 0.16,
            'overlay-padding': 8
          }
        }
      ]
    },
    renderGraph() {
      this.destroyGraph()
      if (!this.hasGraph) return
      if (this.viewMode === '3d') {
        this.render3DGraph()
        return
      }
      if (!this.$refs.cytoscapeContainer) return
      this.pendingFit = true
      this.cy = markRaw(cytoscape({
        container: this.$refs.cytoscapeContainer,
        elements: [...this.graphData.nodes, ...this.graphData.edges],
        style: this.getGraphStyle(),
        layout: this.getLayoutOptions(),
        minZoom: 0.15,
        maxZoom: 3,
        boxSelectionEnabled: true,
        userZoomingEnabled: true,
        userPanningEnabled: true
      }))
      this.bindTooltipEvents()
      this.cy.on('layoutstop', () => {
        this.fitGraph()
      })
      this.fitGraph()
    },
    destroyGraph() {
      this.hideTooltip()
      this.pendingFit = false
      this.destroy3DGraph()
      if (this.cy) {
        this.cy.destroy()
        this.cy = null
      }
    },
    runLayout() {
      this.hideTooltip()
      if (this.viewMode === '3d') {
        this.render3DGraph()
        return
      }
      if (this.cy) {
        this.cy.layout(this.getLayoutOptions()).run()
        this.fitGraph()
      }
    },
    scheduleFitGraph() {
      if (this.fitGraphTimer !== null) clearTimeout(this.fitGraphTimer)
      this.fitGraphTimer = setTimeout(() => {
        this.fitGraphTimer = null
        this.fitGraph()
      }, 100)
    },
    fit3DGraph(container) {
      const graph = this.force3D
      const nodes = graph.graphData().nodes.filter(node => (
        [node.x, node.y, node.z].every(Number.isFinite)
      ))
      if (!nodes.length) return
      const margin = nodes.length > 100 ? 12 : 22
      const bounds = {}
      const axes = ['x', 'y', 'z']
      axes.forEach(axis => {
        const values = nodes.map(node => node[axis])
        bounds[axis] = [Math.min(...values) - margin, Math.max(...values) + margin]
      })
      const center = {
        x: (bounds.x[0] + bounds.x[1]) / 2,
        y: (bounds.y[0] + bounds.y[1]) / 2,
        z: (bounds.z[0] + bounds.z[1]) / 2
      }
      const width = bounds.x[1] - bounds.x[0]
      const height = bounds.y[1] - bounds.y[0]
      const depth = bounds.z[1] - bounds.z[0]
      const verticalFov = graph.camera().fov * Math.PI / 180
      const aspect = container.clientWidth / container.clientHeight
      const paddingScale = 1 / Math.max(0.6, 1 - 40 / container.clientHeight)
      const distance = Math.max(50,
        height / (2 * Math.tan(verticalFov / 2)),
        width / (2 * Math.tan(verticalFov / 2) * aspect)
      ) * paddingScale + depth / 2
      graph.cameraPosition({
        x: center.x,
        y: center.y,
        z: center.z + distance
      }, center, 500)
    },
    fitGraph() {
      if (this.viewMode === '3d') {
        const container = this.$refs.force3DContainer
        if (!this.force3D || !container || !container.clientWidth || !container.clientHeight) {
          this.pendingFit = true
          return
        }
        this.force3D.width(container.clientWidth).height(container.clientHeight)
        this.fit3DGraph(container)
        this.pendingFit = false
        return
      }
      if (!this.cy) return
      this.cy.resize()
      if (!this.cy.width() || !this.cy.height()) {
        this.pendingFit = true
        return
      }
      this.cy.fit(undefined, 32)
      this.cy.center()
      this.pendingFit = false
    }
  }
}
</script>

<style lang="scss" scoped>
.cytoscape-topology {
  min-width: 0;
}

.cytoscape-topology:fullscreen {
  box-sizing: border-box;
  display: flex;
  overflow: hidden;
  padding: 16px;
  flex-direction: column;
  background: var(--el-bg-color-page);
}

.cytoscape-topology:fullscreen .metric-panels,
.cytoscape-topology:fullscreen .cytoscape-header,
.cytoscape-topology:fullscreen .topology-legend {
  flex-shrink: 0;
}

.metric-panels {
  display: grid;
  margin-bottom: 10px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.metric-panel {
  display: grid;
  min-width: 0;
  padding: 10px 12px;
  align-items: center;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 8px;
  background: var(--el-bg-color);
  grid-template-columns: 104px minmax(0, 1fr);
  gap: 8px 12px;
}

.metric-panel-title {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.metric-panel :deep(.el-select) {
  width: 100%;
}

.metric-range {
  display: flex;
  align-items: center;
  grid-column: 1 / -1;
  gap: 10px;
  color: var(--el-text-color-secondary);
  font-size: 11px;

  > span {
    min-width: 40px;
  }

  > span:last-child {
    text-align: right;
  }
}

.gradient-bar {
  height: 6px;
  flex: 1;
  border-radius: 8px;
  background: linear-gradient(90deg, #371c5b, #229788 50%, #ebe437);
}

.cytoscape-header {
  display: flex;
  margin-bottom: 10px;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px 16px;
}

.qubit-search {
  display: flex;
  align-items: center;
  gap: 8px;
}

.qubit-search-input {
  width: 240px;
}

.cytoscape-actions {
  display: flex;
  margin-left: auto;
  align-items: center;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;

  .el-button + .el-button {
    margin-left: 0;
  }
}

.view-mode-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.view-mode-select {
  width: 108px;
}

.layout-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.layout-select {
  width: 205px;
}

.cytoscape-canvas {
  overflow: hidden;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 9px;
  background:
    radial-gradient(circle at 50% 45%, rgba(52, 120, 212, 0.05), transparent 58%),
    var(--el-fill-color-extra-light);
}

.force-3d-canvas {
  cursor: grab;
  background:
    radial-gradient(circle at 50% 45%, rgba(52, 120, 212, 0.12), transparent 62%),
    linear-gradient(145deg, var(--el-fill-color-extra-light), var(--el-bg-color));
}

.force-3d-canvas:active {
  cursor: grabbing;
}

.topology-tooltip {
  position: fixed;
  z-index: 4000;
  box-sizing: border-box;
  min-width: 220px;
  max-width: calc(100vw - 16px);
  padding: 12px 14px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-bg-color);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.16);
  color: var(--el-text-color-primary);
  font-size: 12px;
  pointer-events: none;
}

.tooltip-title {
  margin-bottom: 9px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  font-size: 13px;
  font-weight: 600;
}

.tooltip-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  line-height: 1.9;
  white-space: nowrap;

  span {
    color: var(--el-text-color-secondary);
  }

  strong {
    color: var(--el-text-color-primary);
    font-weight: 500;
  }
}

.topology-legend {
  display: flex;
  margin-top: 12px;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 10px 22px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.interaction-tip {
  font-size: 11px;
}

.unavailable-legend {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 22px;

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

@media (max-width: 760px) {
  .cytoscape-header {
    align-items: stretch;
    flex-direction: column;
  }

  .qubit-search-input {
    width: auto;
    flex: 1;
  }

  .cytoscape-actions {
    margin-left: 0;
    justify-content: flex-start;
  }

  .topology-legend {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 700px) {
  .metric-panels {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .unavailable-legend {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
