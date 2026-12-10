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
  <div ref="overviewRef" v-loading="loading" class="quantum-overview" element-loading-text="正在加载量子设备...">
    <header class="page-header">
      <div>
        <h2>量子算力资源</h2>
        <p>展示量子计算云平台纳管的算力资源，支持查看设备状态、芯片拓扑、校准参数与门保真度。</p>
      </div>
      <div class="page-header-actions">
        <refresh-interval
          :default-interval="60"
          :refreshing="loading"
          @refresh="fetchDevices"
          @interval-change="fetchDevices"
        />
        <el-button
          :icon="FullScreen"
          size="small"
          circle
          :title="isFullscreen ? '退出全屏' : '全屏'"
          :aria-label="isFullscreen ? '退出全屏' : '全屏'"
          @click="toggleFullscreen"
        />
      </div>
    </header>

    <el-alert
      v-if="loadError"
      :title="loadError"
      type="error"
      show-icon
      :closable="false"
      class="load-alert"
    >
      <el-button link type="primary" @click="fetchDevices">重新加载</el-button>
    </el-alert>

    <template v-if="!loadError">
      <div class="resource-toolbar">
        <span class="filter-label">技术路线：</span>
        <el-select
          v-model="selectedTechType"
          class="route-select"
          placeholder="全部路线"
          popper-class="device-filter-popper"
          filterable
        >
          <el-option label="全部" value="all">
            <span class="filter-option-label">全部</span>
            <span class="filter-option-count">{{ devices.length }}</span>
          </el-option>
          <el-option
            v-for="route in routeOptions"
            :key="route.value"
            :label="route.label"
            :value="route.value"
          >
            <span class="filter-option-label">{{ route.label }}</span>
            <span class="filter-option-count">{{ deviceCount('techType', route.value) }}</span>
          </el-option>
        </el-select>
        <span class="filter-label">厂商：</span>
        <el-select
          v-model="selectedVendor"
          class="vendor-select"
          placeholder="全部厂商"
          popper-class="device-filter-popper"
          filterable
        >
          <el-option label="全部" value="all">
            <span class="filter-option-label">全部</span>
            <span class="filter-option-count">{{ devices.length }}</span>
          </el-option>
          <el-option v-for="vendor in vendors" :key="vendor" :label="vendor" :value="vendor">
            <span class="filter-option-label">{{ vendor }}</span>
            <span class="filter-option-count">{{ deviceCount('vendor', vendor) }}</span>
          </el-option>
        </el-select>
        <span class="filter-label">设备状态：</span>
        <el-select
          v-model="selectedStatus"
          class="status-select"
          placeholder="全部状态"
          popper-class="device-filter-popper"
          filterable
        >
          <el-option label="全部" value="all">
            <span class="filter-option-label">全部</span>
            <span class="filter-option-count">{{ devices.length }}</span>
          </el-option>
          <el-option
            v-for="status in statusOptions"
            :key="status.value"
            :label="status.label"
            :value="status.value"
          >
            <span class="filter-option-label">{{ status.label }}</span>
            <span class="filter-option-count">{{ deviceCount('statusKey', status.value) }}</span>
          </el-option>
        </el-select>
        <span class="resource-count">共 {{ filteredDevices.length }} 台量子设备</span>
      </div>

      <section v-for="group in deviceGroups" :key="group.type" class="device-section">
        <div class="section-heading">
          <h3>{{ group.title }}</h3>
          <span>{{ group.devices.length }} 台设备</span>
        </div>
        <div class="device-grid">
          <quantum-device-card
            v-for="device in group.devices"
            :key="device.name"
            :device="device"
            :show-compose="supportsCircuitJobs(device)"
            @view-details="openDetails"
            @compose="openComposer"
          />
        </div>
      </section>

      <el-empty
        v-if="!loading && !filteredDevices.length"
        :description="devices.length ? '没有符合当前筛选条件的设备' : '暂无已纳管的量子设备'"
        :image-size="120"
      />
    </template>

    <el-drawer
      v-model="drawerVisible"
      class="quantum-device-drawer"
      :class="{ 'is-expanded': detailExpanded }"
      :size="detailExpanded ? '100%' : '92%'"
      :with-header="false"
      destroy-on-close
      append-to-body
      @opened="fitDeviceTopology"
    >
      <div v-if="selectedDevice" class="device-detail">
        <header class="detail-header">
          <div class="detail-title-row">
            <h2>量子硬件详情</h2>
            <span class="chip-id-tag" :title="detailDeviceLabel">{{ detailDeviceLabel }}</span>
          </div>
          <div class="detail-actions">
            <el-button
              type="primary"
              :icon="Refresh"
              :loading="detailLoading"
              @click="refreshDeviceDetails"
            >刷新</el-button>
            <el-button :icon="FullScreen" @click="detailExpanded = !detailExpanded">
              {{ detailExpanded ? '还原' : '展开' }}
            </el-button>
            <el-button :icon="Close" @click="drawerVisible = false">关闭</el-button>
          </div>
        </header>

        <div class="device-meta-tags">
          <span>比特数：<strong>{{ selectedDevice.qubitCount }}</strong></span>
          <span>耦合器：<strong>{{ selectedDevice.couplers.length }}</strong></span>
          <span>作业种类：<strong>{{ getJobCatalogNames(selectedDevice) }}</strong></span>
          <span>
            厂商队列：<strong>排队 {{ vendorJobQueue.queued }} · 运行 {{ vendorJobQueue.running }} · 总计 {{ vendorJobQueue.total }}</strong>
          </span>
        </div>

        <div class="performance-summary">
          <div v-for="metric in summaryMetrics" :key="metric.key" class="summary-metric">
            <span>{{ metric.label }} 平均</span>
            <strong>{{ formatSummaryValue(metric, metric.avg) }}</strong>
          </div>
          <div v-for="metric in summaryMetrics" :key="`${metric.key}-median`" class="summary-metric">
            <span>{{ metric.label }} 中位数</span>
            <strong>{{ formatSummaryValue(metric, metric.median) }}</strong>
          </div>
        </div>

        <el-tabs v-model="activeDetailTab" class="detail-tabs">
          <el-tab-pane label="拓扑结构" name="topology">
            <quantum-chip-cytoscape-topology
              ref="deviceTopology"
              :qubits="selectedDevice.qubits"
              :couplers="selectedDevice.couplers"
              :qubit-count="selectedDevice.qubitCount"
              :device-name="selectedDevice.displayName"
            />
          </el-tab-pane>
          <el-tab-pane label="基本性能" name="performance" lazy>
            <p class="calibration-time">
              最后校准时间：<strong>{{ selectedDevice.calibrationTime }}</strong>
            </p>

            <section class="performance-card">
              <h3>比特性能指标</h3>
              <el-table :data="singleQubitRows" max-height="380" empty-text="暂无比特校准数据">
                <el-table-column prop="qubit" label="比特" width="90" sortable :sort-method="sortQubit" />
                <el-table-column prop="t1" label="T1 (μs)" min-width="115" sortable>
                  <template #default="{ row }">{{ formatTimeMetric(row.t1) }}</template>
                </el-table-column>
                <el-table-column prop="t2" label="T2E (μs)" min-width="115" sortable>
                  <template #default="{ row }">{{ formatTimeMetric(row.t2) }}</template>
                </el-table-column>
                <el-table-column prop="t2Star" label="T2* (μs)" min-width="115" sortable>
                  <template #default="{ row }">{{ formatTimeMetric(row.t2Star) }}</template>
                </el-table-column>
                <el-table-column prop="xeb" label="XEB 保真度" min-width="145" sortable>
                  <template #default="{ row }">{{ formatPercentMetric(row.xeb) }}</template>
                </el-table-column>
                <el-table-column prop="readout0" label="F₀₀" min-width="105" sortable>
                  <template #default="{ row }">{{ formatProbabilityMetric(row.readout0) }}</template>
                </el-table-column>
                <el-table-column prop="readout1" label="F₁₁" min-width="105" sortable>
                  <template #default="{ row }">{{ formatProbabilityMetric(row.readout1) }}</template>
                </el-table-column>
              </el-table>
            </section>

            <section class="performance-card">
              <div class="performance-card-header">
                <h3>耦合器性能指标</h3>
                <el-button :icon="Download" @click="downloadCouplerData">下载表格</el-button>
              </div>
              <el-table :data="doubleQubitRows" max-height="330" empty-text="暂无耦合器校准数据">
                <el-table-column prop="connection" label="耦合器" min-width="180" />
                <el-table-column prop="fidelity" label="CZ 保真度" min-width="160" sortable>
                  <template #default="{ row }">{{ formatPercentMetric(row.fidelity) }}</template>
                </el-table-column>
              </el-table>
            </section>

            <quantum-calibration-cdf
              :qubits="selectedDevice.qubits"
              :couplers="selectedDevice.couplers"
            />
          </el-tab-pane>
          <el-tab-pane label="设备可用率" name="availability" lazy>
            <quantum-device-availability :metrics="selectedDevice.metrics" />
          </el-tab-pane>
        </el-tabs>
      </div>
      <div
        v-if="detailLoading"
        class="detail-loading-overlay"
        role="status"
        aria-live="polite"
      >
        <el-icon class="detail-loading-icon"><Loading /></el-icon>
        <strong>设备详情加载中</strong>
        <span>正在获取芯片拓扑与校准数据，请稍候</span>
        <el-progress
          class="detail-loading-progress"
          :percentage="Math.round(detailLoadingProgress)"
          :stroke-width="7"
          :show-text="false"
        />
        <span class="detail-loading-percent">{{ Math.round(detailLoadingProgress) }}%</span>
      </div>
    </el-drawer>

    <el-dialog
      v-model="composerVisible"
      width="96%"
      class="circuit-composer-dialog"
      destroy-on-close
      align-center
      draggable
      append-to-body
      :close-on-click-modal="false"
      @mousedown.capture="pinDialogForResize"
    >
      <template #header>
        <span class="composer-dialog-title">
          {{ composerDeviceTitle }}
          <span
            v-if="composerDevice"
            class="composer-dialog-status"
            :class="`is-${composerStatusType}`"
          >{{ composerDevice.statusLabel }}</span>
        </span>
      </template>
      <circuit-composer
        v-if="composerDevice"
        :device="composerDevice"
        :version-data="versionData"
        @submitted="composerVisible = false"
      />
    </el-dialog>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Close, Download, FullScreen, Loading, Refresh } from '@element-plus/icons-vue'
import RefreshInterval from '@/components/RefreshInterval/index.vue'
import QuantumDeviceCard from '@/components/quantum-device/QuantumDeviceCard.vue'
import CircuitComposer from '@/components/quantum-device/CircuitComposer.vue'
import QuantumChipCytoscapeTopology from '@/components/quantum-device/QuantumChipCytoscapeTopology.vue'
import QuantumCalibrationCdf from '@/components/quantum-device/QuantumCalibrationCdf.vue'
import QuantumDeviceAvailability from '@/components/quantum-device/QuantumDeviceAvailability.vue'
import { getDevice, getDevices } from '@/api/device'
import { queryVersion } from '@/api/version'
import {
  getDeviceStatusTagType,
  getDeviceStatusDisplay,
  getEnable,
  getStatus,
  pinDialogForResize
} from '@/common/library'

const TECH_TYPE_TITLES = {
  superconducting: '超导量子计算机',
  neutral_atom: '中性原子量子计算机',
  ion_trap: '离子阱量子计算机',
  photon: '光量子计算机',
  photonic: '光量子计算机',
  coherent_ising: '相干伊辛机',
  generic_simulator: '通用量子模拟器',
  dedicated_simulator: '专用量子模拟器',
  simulator: '量子模拟器',
  nmr: '核磁共振量子计算机'
}
const DEVICE_STATUS_VALUES = [
  'online', 'offline', 'busy', 'disconnected',
  'calibrating', 'maintain', 'unknown'
]
// QASM code types of the "qc_circuit" job catalog on the job submit page,
// mirroring Constant.CODE_TYPES_ALL_QASM on the backend
const CIRCUIT_CODE_TYPES = ['qasm', 'qasm2', 'qasm3']
const DEVICE_STATUS_OPTIONS = [
  ...DEVICE_STATUS_VALUES.map(value => ({ value, label: getStatus(value) })),
  { value: 'disabled', label: '已禁用' }
]
const KNOWN_VENDORS = [
  '逻辑比特', '量旋科技', '中科酷原', '国仪量子', '启科量子', '北京量子院',
  '玻色量子', '国基量子', '幺正量子', 'Qiskit', 'QuTiP', 'Stim', 'QCOS'
]
const SUMMARY_METRIC_DEFINITIONS = [
  { key: 't1', label: 'T1', source: 'qubits', fields: ['t1'], type: 'time' },
  { key: 't2', label: 'T2E', source: 'qubits', fields: ['t2', 't2_echo', 't2e'], type: 'time' },
  { key: 't2Star', label: 'T2*', source: 'qubits', fields: ['t2_star', 't2star'], type: 'time' },
  { key: 'xeb', label: 'F_SQ', source: 'qubits', fields: ['xeb_fidelity'], type: 'percent' },
  { key: 'cz', label: 'F_CZ', source: 'couplers', fields: ['cz_fidelity'], type: 'percent' },
  { key: 'readout0', label: 'F₀₀', source: 'qubits', fields: ['readout_fidelity_0'], type: 'probability' },
  { key: 'readout1', label: 'F₁₁', source: 'qubits', fields: ['readout_fidelity_1'], type: 'probability' }
]

export default {
  name: 'QuantumDeviceOverview',
  components: {
    QuantumDeviceCard,
    QuantumChipCytoscapeTopology,
    QuantumCalibrationCdf,
    QuantumDeviceAvailability,
    CircuitComposer,
    Loading,
    RefreshInterval
  },
  data() {
    return {
      loading: false,
      loadError: '',
      devices: [],
      selectedTechType: 'all',
      selectedVendor: 'all',
      selectedStatus: 'online',
      statusOptions: DEVICE_STATUS_OPTIONS,
      selectedDevice: null,
      drawerVisible: false,
      detailExpanded: false,
      composerVisible: false,
      composerDevice: null,
      detailLoading: false,
      detailLoadingProgress: 0,
      activeDetailTab: 'topology',
      versionData: {},
      isFullscreen: false,
      Close: markRaw(Close),
      Download: markRaw(Download),
      FullScreen: markRaw(FullScreen),
      Refresh: markRaw(Refresh)
    }
  },
  computed: {
    composerDeviceTitle() {
      if (!this.composerDevice) return '图形化量子线路编程'
      return `图形化量子线路编程 - ${this.composerDevice.displayName}`
    },
    composerStatusType() {
      if (!this.composerDevice || this.composerDevice.statusKey === 'disabled') return 'info'
      return this.composerDevice.statusTag || 'info'
    },
    detailDeviceLabel() {
      if (!this.selectedDevice) return ''
      return `${this.selectedDevice.vendor} - ${this.selectedDevice.displayName} (${this.selectedDevice.name})`
    },
    routeOptions() {
      return [...new Set(this.devices.map(device => device.techType))]
        .map(type => ({ value: type, label: this.getTechTitle(type) }))
        .sort((a, b) => a.label.localeCompare(b.label, 'zh-CN'))
    },
    vendors() {
      return [...new Set(this.devices.map(device => device.vendor))].sort((a, b) => a.localeCompare(b, 'zh-CN'))
    },
    filteredDevices() {
      return this.devices.filter(device => {
        const matchesRoute = this.selectedTechType === 'all' || device.techType === this.selectedTechType
        const matchesVendor = this.selectedVendor === 'all' || device.vendor === this.selectedVendor
        const matchesStatus = this.selectedStatus === 'all' || device.statusKey === this.selectedStatus
        return matchesRoute && matchesVendor && matchesStatus
      })
    },
    deviceGroups() {
      const groups = new Map()
      this.filteredDevices.forEach(device => {
        if (!groups.has(device.techType)) groups.set(device.techType, [])
        groups.get(device.techType).push(device)
      })
      return Array.from(groups.entries()).map(([type, devices]) => ({
        type,
        devices,
        title: this.getTechTitle(type)
      }))
    },
    summaryMetrics() {
      if (!this.selectedDevice) return []
      return SUMMARY_METRIC_DEFINITIONS.map(definition => {
        const values = this.getMetricValuesByFields(
          this.selectedDevice[definition.source],
          definition.fields
        )
        const fallbackAverages = {
          t1: this.selectedDevice.t1Value,
          t2: this.selectedDevice.t2Value,
          xeb: this.selectedDevice.fidelity1qValue,
          cz: this.selectedDevice.fidelity2qValue
        }
        return {
          ...definition,
          avg: this.firstNumber(this.averageNumbers(values), fallbackAverages[definition.key]),
          median: this.medianNumbers(values)
        }
      })
    },
    singleQubitRows() {
      if (!this.selectedDevice) return []
      return this.selectedDevice.qubits.map((item, index) => ({
        qubit: this.formatQubitId(item.qubit_id ?? item.id ?? index),
        t1: this.firstNumber(item.t1),
        t2: this.firstNumber(item.t2, item.t2_echo, item.t2e),
        t2Star: this.firstNumber(item.t2_star, item.t2star),
        xeb: this.firstNumber(item.xeb_fidelity),
        readout0: this.firstNumber(item.readout_fidelity_0),
        readout1: this.firstNumber(item.readout_fidelity_1)
      }))
    },
    vendorJobQueue() {
      const details = this.selectedDevice && this.selectedDevice.raw && this.selectedDevice.raw.details
      const counts = details && typeof details.vendor_job_count === 'object' ? details.vendor_job_count : {}
      const queued = this.toNumber(counts.queued)
      const running = this.toNumber(counts.running)
      const hasCounts = queued !== null || running !== null
      const total = this.firstNumber(this.toNumber(counts.total),
        hasCounts ? (queued || 0) + (running || 0) : null)
      return {
        queued: queued === null ? '-' : queued,
        running: running === null ? '-' : running,
        total: total === null ? '-' : total
      }
    },
    doubleQubitRows() {
      if (!this.selectedDevice) return []
      return this.selectedDevice.couplers.map((item, index) => {
        const pair = Array.isArray(item.qubits) ? item.qubits : []
        return {
          connection: pair.length === 2
            ? `C${this.normalizeQubitId(pair[0])}_${this.normalizeQubitId(pair[1])}`
            : `耦合器 ${index + 1}`,
          fidelity: this.firstNumber(item.cz_fidelity)
        }
      })
    }
  },
  created() {
    this.fetchVersion()
    this.fetchDevices()
  },
  mounted() {
    this._onFullscreenChange = () => {
      this.isFullscreen = document.fullscreenElement === this.$refs.overviewRef
    }
    document.addEventListener('fullscreenchange', this._onFullscreenChange)
  },
  beforeUnmount() {
    this.clearDetailLoadingTimers()
    if (this._onFullscreenChange) {
      document.removeEventListener('fullscreenchange', this._onFullscreenChange)
      this._onFullscreenChange = null
    }
  },
  methods: {
    pinDialogForResize,
    // Count devices matching a single filter field (techType / vendor /
    // statusKey); shown right-aligned inside each dropdown option.
    deviceCount(field, value) {
      return this.devices.reduce((total, device) => total + (device[field] === value ? 1 : 0), 0)
    },
    async toggleFullscreen() {
      const element = this.$refs.overviewRef
      if (!element) return
      try {
        if (document.fullscreenElement) {
          await document.exitFullscreen()
        } else if (element.requestFullscreen) {
          await element.requestFullscreen()
        } else {
          this.$message.warning('当前浏览器不支持全屏')
        }
      } catch (error) {
        console.error('切换全屏失败:', error)
        this.$message.error('全屏操作失败')
      }
    },
    async fetchVersion() {
      try {
        const response = await queryVersion()
        if (!response.error) this.versionData = response.result || {}
      } catch (error) {
        console.error('获取技术路线能力失败:', error)
      }
    },
    async fetchDevices() {
      if (this.loading) return
      this.loading = true
      this.loadError = ''
      try {
        const response = await getDevices()
        if (response.error) {
          this.loadError = `获取量子设备失败：${response.message || '未知错误'}`
          return
        }
        const result = response.result || {}
        const deviceEntries = Array.isArray(result)
          ? result.map(device => ['', device])
          : Array.isArray(result.items)
            ? result.items.map(device => ['', device])
            : Object.entries(result)
        this.devices = deviceEntries.map(([key, device]) => this.normalizeDevice(device, key))
        if (this.selectedDevice) {
          this.selectedDevice = this.devices.find(device => device.name === this.selectedDevice.name) || null
          if (!this.selectedDevice) this.drawerVisible = false
        }
      } catch (error) {
        console.error('获取量子设备失败:', error)
        this.loadError = '获取量子设备失败，请检查网络连接后重试'
      } finally {
        this.loading = false
      }
    },
    clearDetailLoadingTimers() {
      if (this._detailLoadingTimer) clearInterval(this._detailLoadingTimer)
      if (this._detailLoadingHideTimer) clearTimeout(this._detailLoadingHideTimer)
      this._detailLoadingTimer = null
      this._detailLoadingHideTimer = null
    },
    beginDetailLoading() {
      this.clearDetailLoadingTimers()
      this.detailLoading = true
      this.detailLoadingProgress = 0
      const startedAt = Date.now()
      this._detailLoadingStartedAt = startedAt
      this._detailLoadingTimer = setInterval(() => {
        const elapsed = Date.now() - startedAt
        const progress = Math.min(92, Math.round(92 * (1 - Math.exp(-elapsed / 1800))))
        this.detailLoadingProgress = Math.max(this.detailLoadingProgress, progress)
      }, 100)
    },
    finishDetailLoading() {
      this.clearDetailLoadingTimers()
      this.detailLoadingProgress = 100
      const elapsed = Date.now() - (this._detailLoadingStartedAt || Date.now())
      // Keep fast requests perceptible; slow requests only need a short
      // completion hold after reaching 100%.
      const hideDelay = Math.max(300, 1000 - elapsed)
      this._detailLoadingHideTimer = setTimeout(() => {
        this.detailLoading = false
        this.detailLoadingProgress = 0
        this._detailLoadingHideTimer = null
      }, hideDelay)
    },
    async refreshDeviceDetails() {
      if (!this.selectedDevice || this.detailLoading) return
      this.beginDetailLoading()
      try {
        const response = await getDevice(this.selectedDevice.name)
        if (response.error) {
          this.$message.error(`刷新设备详情失败：${response.message || '未知错误'}`)
          return
        }
        const device = this.normalizeDevice(response.result || {}, this.selectedDevice.name)
        this.selectedDevice = device
        const index = this.devices.findIndex(item => item.name === device.name)
        if (index >= 0) this.devices.splice(index, 1, device)
        this.$message.success('设备详情已刷新')
      } catch (error) {
        console.error('刷新设备详情失败:', error)
        this.$message.error('刷新设备详情失败，请稍后重试')
      } finally {
        this.finishDetailLoading()
      }
    },
    normalizeDevice(device, fallbackName = '') {
      const details = device.details && typeof device.details === 'object' ? device.details : {}
      const configs = device.configs && typeof device.configs === 'object' ? device.configs : {}
      const calibration = details.calibration && typeof details.calibration === 'object'
        ? details.calibration
        : {}
      const qubits = Array.isArray(calibration.qubit_metrics) ? calibration.qubit_metrics : []
      const qpuConfigs = configs.transpiler && configs.transpiler.qpu_configs
        ? configs.transpiler.qpu_configs
        : {}
      const couplers = Array.isArray(calibration.coupler_metrics) && calibration.coupler_metrics.length
        ? calibration.coupler_metrics
        : this.getConfigCouplers(qpuConfigs)
      const metrics = device.metrics && typeof device.metrics === 'object' ? device.metrics : {}
      const timing = calibration.timing && typeof calibration.timing === 'object' ? calibration.timing : {}
      const singleFidelity = calibration.single_qubit_fidelity || {}
      const doubleFidelity = calibration.double_qubit_fidelity || {}
      const t1Value = this.firstNumber(
        this.averageNumbers(this.getMetricValues(qubits, 't1')),
        timing.t1_avg
      )
      const t2Value = this.firstNumber(
        this.averageNumbers(this.getMetricValues(qubits, 't2')),
        timing.t2_avg
      )
      const fidelity1qValue = this.firstNumber(
        metrics.avg_1q_fidelity,
        this.averageNumbers(this.getMetricValues(qubits, 'xeb_fidelity')),
        singleFidelity.fidelity_avg
      )
      const fidelity2qValue = this.firstNumber(
        metrics.avg_2q_fidelity,
        this.averageNumbers(this.getMetricValues(couplers, 'cz_fidelity')),
        doubleFidelity.fidelity_avg
      )
      const qubitCount = this.firstNumber(device.available_qubits, device.max_qubits, qubits.length, 0)
      const vendor = this.getVendor(device, details, configs)
      const enabled = device.enable !== false
      const status = device.status || 'unknown'
      return {
        raw: device,
        metrics: device.metrics && typeof device.metrics === 'object' ? device.metrics : {},
        name: device.name || fallbackName || '-',
        displayName: this.getDisplayName(device, fallbackName),
        vendor,
        techType: device.tech_type || 'other',
        enabled,
        enableTag: enabled ? 'success' : 'info',
        enableLabel: getEnable(enabled),
        statusTag: getDeviceStatusTagType(status),
        statusLabel: getDeviceStatusDisplay(status, device.is_manual === true),
        statusKey: enabled ? status : 'disabled',
        isMuted: !enabled || ['offline', 'disconnected', 'unknown'].includes(status),
        qubitCount,
        qubits,
        couplers,
        t1Avg: this.formatTimeValue(t1Value),
        t2Avg: this.formatTimeValue(t2Value),
        t1Value,
        t2Value,
        fidelity1qAvg: this.formatFidelityValue(fidelity1qValue),
        fidelity2qAvg: this.formatFidelityValue(fidelity2qValue),
        fidelity1qValue,
        fidelity2qValue,
        calibrationTime: this.formatCalibrationTime(
          calibration.last_updated_at || calibration.latest_revise_time || calibration.updated_at
        ),
        queueTasks: this.getQueueTasks(device, details),
        chipId: this.getChipId(device, details, configs, fallbackName),
        availabilityText: enabled && ['online', 'busy'].includes(status)
          ? '全时可用，设备维护期间不可用'
          : '当前不可用，设备恢复后可用'
      }
    },
    getVendor(device, details, configs) {
      const explicitVendor = device.vendor_name || configs.vendor || configs.manufacturer || details.vendor
      if (explicitVendor) return String(explicitVendor)
      const alias = String(device.alias_name || device.description || '').trim()
      const normalizedAlias = alias.toLowerCase()
      const knownVendor = KNOWN_VENDORS.find(vendor => normalizedAlias.includes(vendor.toLowerCase()))
      if (knownVendor) return knownVendor
      const parts = alias.split(/\s+/)
      return parts.length > 1 ? parts[0].replace(/[·:：]/g, '') : 'QCOS'
    },
    getDisplayName(device, fallbackName) {
      return device.alias_name || device.name || fallbackName || '-'
    },
    getChipId(device, details, configs, fallbackName) {
      const explicitChipId = configs.chip_name || details.chip_name
      if (explicitChipId) return String(explicitChipId)
      const source = `${device.alias_name || ''} ${device.name || ''} ${fallbackName || ''}`
      const match = source.match(/[A-Za-z]+\d+/)
      return match ? match[0].toUpperCase() : String(device.name || fallbackName || '-')
    },
    getConfigCouplers(qpuConfigs) {
      const couplerMap = qpuConfigs.coupler_map
      if (!couplerMap || typeof couplerMap !== 'object') return []
      const couplerErrors = qpuConfigs.coupler_error || {}
      const seen = new Set()
      const couplers = []
      Object.entries(couplerMap).forEach(([gate, pair]) => {
        if (!Array.isArray(pair) || pair.length !== 2) return
        const key = pair.map(value => String(value).replace(/^Q/i, '')).sort().join('|')
        if (seen.has(key)) return
        seen.add(key)
        const coupler = { qubits: pair }
        const error = this.toNumber(couplerErrors[gate])
        if (error !== null) coupler.cz_fidelity = 1 - error
        couplers.push(coupler)
      })
      return couplers
    },
    getQueueTasks(device, details) {
      const vendorCount = details.vendor_job_count || {}
      const total = this.toNumber(vendorCount.total)
      if (total !== null) return total
      const queued = this.toNumber(vendorCount.queued)
      const running = this.toNumber(vendorCount.running)
      if (queued !== null || running !== null) return (queued || 0) + (running || 0)
      const localQueued = this.toNumber(device.job_count && device.job_count.queued)
      return localQueued === null ? '-' : localQueued
    },
    getTechTitle(type) {
      if (TECH_TYPE_TITLES[type]) return TECH_TYPE_TITLES[type]
      const techTypes = this.versionData.capabilities && this.versionData.capabilities.tech_types
      const alias = techTypes && techTypes[type] && techTypes[type].alias_name
      if (alias) return alias.includes('量子') ? alias : `${alias}量子计算资源`
      return type === 'other' ? '其他量子计算资源' : `${type} 量子计算资源`
    },
    toNumber(value) {
      if (value === null || value === undefined || value === '') return null
      const number = Number(value)
      return Number.isFinite(number) ? number : null
    },
    firstNumber(...values) {
      for (const value of values) {
        const number = this.toNumber(value)
        if (number !== null) return number
      }
      return null
    },
    getMetricValues(items, field) {
      return items.map(item => this.toNumber(item[field])).filter(value => value !== null)
    },
    getMetricValuesByFields(items, fields) {
      return items
        .map(item => this.firstNumber(...fields.map(field => item[field])))
        .filter(value => value !== null)
    },
    averageNumbers(values) {
      if (!values.length) return null
      return values.reduce((sum, value) => sum + value, 0) / values.length
    },
    medianNumbers(values) {
      if (!values.length) return null
      const sorted = [...values].sort((a, b) => a - b)
      const middle = Math.floor(sorted.length / 2)
      return sorted.length % 2
        ? sorted[middle]
        : (sorted[middle - 1] + sorted[middle]) / 2
    },
    formatTimeValue(value) {
      const number = this.toNumber(value)
      if (number === null) return '-'
      return `${Number(number.toFixed(5))}μs`
    },
    formatFidelityValue(value) {
      const number = this.toNumber(value)
      return number === null ? '-' : number.toFixed(5)
    },
    formatCalibrationTime(value) {
      if (!value) return '-'
      const date = new Date(value)
      if (Number.isNaN(date.getTime())) return String(value)
      return new Intl.DateTimeFormat('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
      }).format(date).replace(/\//g, '-')
    },
    formatTimeMetric(value) {
      const number = this.toNumber(value)
      return number === null ? '-' : number.toFixed(2)
    },
    formatPercentMetric(value) {
      const number = this.toNumber(value)
      return number === null ? '-' : `${(number * 100).toFixed(3)}%`
    },
    formatProbabilityMetric(value) {
      const number = this.toNumber(value)
      return number === null ? '-' : number.toFixed(3)
    },
    formatSummaryValue(metric, value) {
      if (metric.type === 'time') return this.formatTimeMetric(value)
      if (metric.type === 'percent') return this.formatPercentMetric(value)
      return this.formatProbabilityMetric(value)
    },
    formatQubitId(value) {
      const text = String(value)
      return text.toUpperCase().startsWith('Q') ? text : `Q${text}`
    },
    normalizeQubitId(value) {
      return String(value).replace(/^Q/i, '')
    },
    sortQubit(a, b) {
      const numberA = Number(this.normalizeQubitId(a.qubit))
      const numberB = Number(this.normalizeQubitId(b.qubit))
      if (Number.isFinite(numberA) && Number.isFinite(numberB)) return numberA - numberB
      return a.qubit.localeCompare(b.qubit)
    },
    fitDeviceTopology() {
      const topology = this.$refs.deviceTopology
      if (topology) topology.fitGraph()
    },
    openDetails(device) {
      this.selectedDevice = device
      this.activeDataTab = 'basic'
      this.detailExpanded = false
      this.drawerVisible = true
      this.refreshDeviceDetails()
    },
    openComposer(device) {
      this.composerDevice = device
      this.composerVisible = true
    },
    // Whether the device accepts quantum-circuit jobs, i.e. it stays
    // selectable under the "qc_circuit" job catalog on the job submit page.
    // The graphical composer only generates QASM source, so its button is
    // hidden for devices that solely support other job catalogs (e.g.
    // QUBO-only coherent Ising machines).
    supportsCircuitJobs(device) {
      return this.supportsJobCodeTypes(device, CIRCUIT_CODE_TYPES)
    },
    // Alias names of the job catalogs the device supports, identical to
    // the job catalog dropdown on the job submit page. Catalogs with empty
    // code_types are hidden in that dropdown and are skipped here as well;
    // unknown capabilities or an unknown driver yield '-' instead of a
    // misleading catalog list.
    getJobCatalogNames(device) {
      const capabilities = this.versionData && this.versionData.capabilities
      if (!capabilities) return '-'
      const raw = (device && device.raw) || {}
      const drivers = capabilities.drivers || {}
      if (!drivers[raw.driver_name]) return '-'
      const catalogs = capabilities.job_catalogs || {}
      const names = []
      for (const key in catalogs) {
        const catalog = catalogs[key] || {}
        const codeTypes = catalog.code_types
        if (!Array.isArray(codeTypes) || !codeTypes.length) continue
        if (this.supportsJobCodeTypes(device, codeTypes)) {
          names.push(catalog.alias_name || key)
        }
      }
      return names.length ? names.join('、') : '-'
    },
    // Whether the device accepts jobs of any of the given code types. The
    // eligibility check mirrors filterDevices() in common/library.js,
    // including the transpiler-based branch; unknown capabilities fall
    // back to true, which matches the composer's own lenient behaviour.
    supportsJobCodeTypes(device, codeTypes) {
      const capabilities = this.versionData && this.versionData.capabilities
      if (!capabilities) return true
      const raw = (device && device.raw) || {}
      const drivers = capabilities.drivers || {}
      const driver = drivers[raw.driver_name]
      if (!driver) return true
      const supportsCodeTypes = supported => {
        if (!Array.isArray(supported) || !supported.length) return true
        return codeTypes.some(codeType => supported.includes(codeType))
      }
      if (driver.enable_transpiler) {
        const transpilers = capabilities.transpilers || {}
        const mappings = capabilities.driver_transpiler_mappings || {}
        const transpilerNames = mappings[raw.driver_name]
        if (Array.isArray(transpilerNames) && transpilerNames.length) {
          return transpilerNames.some(name => {
            const transpiler = transpilers[name]
            return transpiler && supportsCodeTypes(transpiler.supported_code_types)
          })
        }
      }
      return supportsCodeTypes(driver.supported_code_types)
    },
    downloadCouplerData() {
      const headers = ['耦合器', 'CZ 保真度']
      const rows = this.doubleQubitRows.map(item => [
        item.connection,
        this.formatPercentMetric(item.fidelity)
      ])
      const escapeCell = value => `"${String(value ?? '').replace(/"/g, '""')}"`
      const csv = [headers, ...rows].map(row => row.map(escapeCell).join(',')).join('\r\n')
      const blob = new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      const filename = String(this.selectedDevice.displayName).replace(/[\\/:*?"<>|]/g, '_')
      link.href = url
      link.download = `${filename}-coupler-metrics.csv`
      document.body.appendChild(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    }
  }
}
</script>

<style lang="scss" scoped>
.quantum-overview {
  position: relative;
  // Create a stacking context so the negative z-index background
  // pseudo-elements are painted inside this container (above the opaque
  // .app-main background) instead of being hidden behind it.
  isolation: isolate;
  min-height: calc(100vh - 50px);
  padding: 24px;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 95% 0%, rgba(61, 185, 203, 0.08), transparent 25%),
    var(--el-bg-color-page);

  &:fullscreen {
    width: 100%;
    height: 100vh;
    min-height: 100vh;
    overflow-y: auto;
  }

  // Full-page fixed background layer. Only dashboard-top.png is used on
  // this page (no bottom layer).
  &::after {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    z-index: -1;
    pointer-events: none;
    background: url('@/assets/background/dashboard-top.png') no-repeat center/cover;
    background-attachment: fixed;
    opacity: 0.2;
  }
}

.page-header {
  display: flex;
  margin-bottom: 24px;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;

  h2 {
    margin: 0 0 10px;
    color: var(--el-text-color-primary);
    font-size: 25px;
    font-weight: 600;
  }

  p {
    max-width: 980px;
    margin: 0;
    color: var(--el-text-color-secondary);
    font-size: 13px;
    line-height: 1.8;
  }
}

.load-alert {
  margin-bottom: 20px;
}

.resource-toolbar {
  display: flex;
  margin-bottom: 24px;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.filter-label {
  color: var(--el-text-color-primary);
  font-size: 14px;
}

.route-select,
.vendor-select,
.status-select {
  width: 250px;
}

/* The select dropdown is teleported to <body>, so reach it through the
   shared popper-class. Each option row lays out as label (left) +
   device count (right-aligned, subdued color). */
:global(.device-filter-popper .el-select-dropdown__item) {
  display: flex;
  align-items: center;
  gap: 12px;
}

:global(.device-filter-popper .filter-option-label) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

:global(.device-filter-popper .filter-option-count) {
  margin-left: auto;
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.resource-count {
  margin-left: auto;
  color: #000;
  font-size: 13px;
}

.device-section {
  margin-bottom: 30px;
}

.section-heading {
  display: flex;
  margin-bottom: 16px;
  align-items: center;
  justify-content: space-between;

  h3 {
    position: relative;
    margin: 0;
    padding-left: 13px;
    color: var(--el-text-color-primary);
    font-size: 20px;
    font-weight: 600;

    &::before {
      position: absolute;
      top: 3px;
      bottom: 3px;
      left: 0;
      width: 4px;
      border-radius: 4px;
      background: linear-gradient(180deg, var(--el-color-primary), #35bda8);
      content: '';
    }
  }

  > span {
    color: #000;
    font-size: 12px;
  }
}

.device-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(390px, 1fr));
  gap: 20px;
}

.device-detail {
  color: var(--el-text-color-primary);
}

.detail-loading-overlay {
  position: absolute;
  z-index: 20;
  top: 100px;
  right: 0;
  bottom: auto;
  left: 0;
  height: calc(100vh - 100px);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
  opacity: 0.97;

  > strong {
    margin-top: 14px;
    font-size: 18px;
  }

  > span:not(.detail-loading-percent) {
    margin-top: 8px;
    color: var(--el-text-color-secondary);
    font-size: 13px;
  }
}

.detail-loading-icon {
  color: var(--el-color-primary);
  font-size: 42px;
  animation: detail-loading-spin 1s linear infinite;
}

.detail-loading-progress {
  width: min(320px, 60%);
  margin-top: 22px;
}

.detail-loading-percent {
  margin-top: 10px;
  color: var(--el-color-primary);
  font-size: 26px;
  font-weight: 600;
}

@keyframes detail-loading-spin {
  to {
    transform: rotate(360deg);
  }
}

.detail-header {
  display: flex;
  margin: -4px -4px 10px;
  padding: 0 4px 10px;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  background: var(--el-bg-color);
}

.detail-title-row {
  display: flex;
  min-width: 0;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;

  h2 {
    margin: 0;
    font-size: 22px;
    font-weight: 600;
  }
}

.chip-id-tag {
  padding: 2px 10px;
  border: 1px solid var(--el-color-primary-light-7);
  border-radius: 16px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-size: 12px;
}

.detail-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.device-meta-tags {
  display: flex;
  margin-bottom: 10px;
  flex-wrap: wrap;
  gap: 8px;

  > span {
    padding: 4px 10px;
    border: 1px solid var(--el-border-color-extra-light);
    border-radius: 7px;
    background: var(--el-fill-color-extra-light);
    color: var(--el-text-color-regular);
    font-size: 13px;
  }

  strong {
    color: var(--el-text-color-primary);
    font-weight: 500;
  }
}

.performance-summary {
  display: grid;
  margin-bottom: 12px;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}

.summary-metric {
  display: flex;
  min-width: 0;
  min-height: 42px;
  padding: 6px 9px;
  box-sizing: border-box;
  align-items: center;
  justify-content: space-between;
  gap: 5px;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 8px;
  background: var(--el-fill-color-extra-light);

  span {
    overflow: hidden;
    color: var(--el-text-color-secondary);
    font-size: 11px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  strong {
    overflow: hidden;
    font-size: 13px;
    font-weight: 500;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.detail-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 10px;
  }

  :deep(.el-tabs__item) {
    height: 36px;
    padding: 0 20px;
    font-size: 14px;
    line-height: 36px;
  }
}

.calibration-time {
  margin: 0 0 18px;
  color: var(--el-text-color-secondary);
  font-size: 13px;

  strong {
    color: var(--el-color-primary);
    font-weight: 500;
  }
}

.performance-card {
  margin-bottom: 20px;
  padding: 18px 20px 20px;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 10px;
  background: var(--el-bg-color);

  h3 {
    margin: 0 0 16px;
    font-size: 16px;
    font-weight: 600;
  }

  :deep(.el-table) {
    --el-table-header-bg-color: var(--el-fill-color-light);
    --el-table-row-hover-bg-color: var(--el-color-primary-light-9);
  }

  :deep(.el-table th.el-table__cell) {
    color: var(--el-text-color-primary);
    font-weight: 500;
  }
}

.performance-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.page-header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

:global(.el-drawer.quantum-device-drawer) {
  max-width: 1180px;
}

:global(.el-drawer.quantum-device-drawer.is-expanded) {
  max-width: 100vw;
}

:global(.el-dialog.circuit-composer-dialog) {
  display: flex;
  min-width: 720px;
  min-height: 540px;
  max-width: min(1720px, 96vw);
  max-height: 92vh;
  margin: auto;
  overflow: hidden;
  flex-direction: column;
  resize: both;
}

:global(.circuit-composer-dialog .el-dialog__header) {
  flex-shrink: 0;
  cursor: move;
}

:global(.composer-dialog-title) {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

:global(.composer-dialog-status) {
  font-size: 0.85em;
  font-weight: 600;
}

:global(.composer-dialog-status.is-success) {
  color: var(--el-color-success);
}

:global(.composer-dialog-status.is-warning) {
  color: var(--el-color-warning);
}

:global(.composer-dialog-status.is-danger) {
  color: var(--el-color-danger);
}

:global(.composer-dialog-status.is-info) {
  color: var(--el-color-info);
}

:global(.circuit-composer-dialog .el-dialog__body) {
  display: flex;
  min-height: 0;
  padding-top: 12px;
  flex: 1 1 auto;
  flex-direction: column;
  overflow: auto;
}

:global(.quantum-device-drawer .el-drawer__body) {
  position: relative;
  padding: 18px 28px 24px;
  background: var(--el-bg-color);
}

@media (max-width: 760px) {
  .quantum-overview {
    padding: 18px 14px;
  }

  .page-header {
    align-items: stretch;
    flex-direction: column;
  }

  .resource-toolbar {
    flex-wrap: wrap;
  }

  .route-select,
  .vendor-select,
  .status-select {
    width: 250px;
    max-width: calc(100vw - 110px);
  }

  .resource-count {
    width: 100%;
    margin-left: 0;
  }

  .device-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .performance-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .detail-header {
    align-items: flex-start;
  }

  .detail-actions {
    flex-shrink: 0;
  }

  .performance-card {
    padding: 16px 12px;
  }

  :global(.quantum-device-drawer .el-drawer__body) {
    padding: 20px 16px 28px;
  }
}
</style>

<!-- Dark-mode adaptations for the background image layers, mirroring the
     dashboard page. NOT scoped so the html.dark ancestor selector works;
     all rules are wrapped in html.dark to keep the light theme untouched. -->
<style lang="scss">
html.dark {
  .quantum-overview {
    // darken the background image layer so text remains readable
    &::after {
      filter: brightness(0.35) saturate(0.7);
    }

    // The statistic texts are forced to #000 for the light theme; restore
    // a light color in dark mode so they stay readable on the dark page.
    .resource-count,
    .section-heading > span {
      color: var(--el-text-color-secondary);
    }
  }
}
</style>
