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
  <div v-loading="loading" class="quantum-overview" element-loading-text="正在加载量子设备...">
    <header class="page-header">
      <div>
        <h2>量子算力资源</h2>
        <p>展示量子计算云平台纳管的算力资源，支持查看设备状态、芯片拓扑、校准参数与门保真度。</p>
      </div>
      <refresh-interval
        :default-interval="60"
        :refreshing="loading"
        @refresh="fetchDevices"
        @interval-change="fetchDevices"
      />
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
        <el-select v-model="selectedTechType" class="route-select" placeholder="全部路线" filterable>
          <el-option label="全部" value="all" />
          <el-option
            v-for="route in routeOptions"
            :key="route.value"
            :label="route.label"
            :value="route.value"
          />
        </el-select>
        <span class="filter-label">厂商：</span>
        <el-select v-model="selectedVendor" class="vendor-select" placeholder="全部厂商" filterable>
          <el-option label="全部" value="all" />
          <el-option v-for="vendor in vendors" :key="vendor" :label="vendor" :value="vendor" />
        </el-select>
        <span class="filter-label">设备状态：</span>
        <el-select v-model="selectedStatus" class="status-select" placeholder="全部状态" filterable>
          <el-option label="全部" value="all" />
          <el-option
            v-for="status in statusOptions"
            :key="status.value"
            :label="status.label"
            :value="status.value"
          />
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
            @view-details="openDetails"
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
      size="92%"
      :with-header="false"
      destroy-on-close
    >
      <div v-if="selectedDevice" class="device-detail">
        <header class="detail-header">
          <div>
            <div class="detail-title-row">
              <span class="wuyue-prefix">五岳 ·</span>
              <h2>{{ selectedDevice.displayName }}</h2>
              <el-tag :type="selectedDevice.enableTag" effect="light" round>
                {{ selectedDevice.enableLabel }}
              </el-tag>
              <el-tag :type="selectedDevice.statusTag" effect="light" round>
                {{ selectedDevice.statusLabel }}
              </el-tag>
            </div>
            <p class="calibration-time">
              <el-icon><Clock /></el-icon>
              最新校准时间：{{ selectedDevice.calibrationTime }}
            </p>
          </div>
          <el-button :icon="Close" circle text aria-label="关闭详情" @click="drawerVisible = false" />
        </header>

        <section class="detail-section basic-section">
          <h3 class="section-title">基本信息</h3>
          <div class="basic-info-grid">
            <div class="basic-info-item">
              <span>是否开启</span>
              <el-tag :type="selectedDevice.enableTag" size="small" effect="light" round>
                {{ selectedDevice.enableLabel }}
              </el-tag>
            </div>
            <div class="basic-info-item">
              <span>设备状态</span>
              <el-tag :type="selectedDevice.statusTag" size="small" effect="light" round>
                {{ selectedDevice.statusLabel }}
              </el-tag>
            </div>
            <div class="basic-info-item">
              <span>量子比特</span><strong>{{ selectedDevice.qubitCount }} qubit</strong>
            </div>
            <div class="basic-info-item">
              <span>队列任务数</span><strong>{{ selectedDevice.queueTasks }}</strong>
            </div>
            <div class="basic-info-item">
              <span>设备编号</span><strong :title="selectedDevice.chipId">{{ selectedDevice.chipId }}</strong>
            </div>
            <div class="basic-info-item">
              <span>设备可用时间</span><strong>{{ selectedDevice.availabilityText }}</strong>
            </div>
            <div class="basic-info-item system-info-item">
              <span>操作系统</span><strong>移动云五岳量子计算操作系统（QCOS）</strong>
            </div>
            <div class="basic-info-item">
              <span>技术路线</span><strong>{{ getTechTitle(selectedDevice.techType) }}</strong>
            </div>
          </div>
        </section>

        <section class="detail-section">
          <h3 class="section-title">芯片拓扑视图</h3>
          <quantum-chip-topology
            :qubits="selectedDevice.qubits"
            :couplers="selectedDevice.couplers"
            :qubit-count="selectedDevice.qubitCount"
            :device-name="selectedDevice.displayName"
          />
          <div class="fidelity-summary">
            <div class="fidelity-item">
              <div><span>单比特门保真度（Avg）</span><strong>{{ selectedDevice.fidelity1qAvg }}</strong></div>
              <div class="fidelity-track">
                <span :style="{ width: `${fidelityPercent(selectedDevice.fidelity1qValue)}%` }" />
              </div>
            </div>
            <div class="fidelity-item">
              <div><span>双比特门保真度（Avg）</span><strong>{{ selectedDevice.fidelity2qAvg }}</strong></div>
              <div class="fidelity-track">
                <span :style="{ width: `${fidelityPercent(selectedDevice.fidelity2qValue)}%` }" />
              </div>
            </div>
          </div>
        </section>

        <section class="detail-section data-section">
          <div class="data-section-header">
            <h3 class="section-title">芯片数据视图</h3>
            <el-button :icon="Download" @click="downloadData">下载</el-button>
          </div>
          <el-tabs v-model="activeDataTab" class="chip-data-tabs">
            <el-tab-pane label="基本信息" name="basic">
              <el-table :data="summaryRows" stripe max-height="340" empty-text="暂无校准数据">
                <el-table-column type="index" label="序号" width="70" align="center" />
                <el-table-column prop="parameter" label="参数" min-width="180" />
                <el-table-column prop="min" label="最小" min-width="130" />
                <el-table-column prop="max" label="最大" min-width="130" />
                <el-table-column prop="avg" label="平均" min-width="130" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="单比特门" name="single">
              <el-table :data="singleQubitRows" stripe max-height="340" empty-text="暂无单比特校准数据">
                <el-table-column prop="qubit" label="量子比特" width="110" align="center" />
                <el-table-column prop="t1" label="T1 (μs)" min-width="120" />
                <el-table-column prop="t2" label="T2 (μs)" min-width="120" />
                <el-table-column prop="singleFidelity" label="单比特门保真度" min-width="150" />
                <el-table-column prop="readoutFidelity" label="读取保真度" min-width="140" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="双比特门" name="double">
              <el-table :data="doubleQubitRows" stripe max-height="340" empty-text="暂无双比特校准数据">
                <el-table-column type="index" label="序号" width="70" align="center" />
                <el-table-column prop="connection" label="量子比特连接" min-width="190" />
                <el-table-column prop="fidelity" label="双比特门保真度" min-width="170" />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </section>
      </div>
    </el-drawer>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Clock, Close, Download } from '@element-plus/icons-vue'
import RefreshInterval from '@/components/RefreshInterval/index.vue'
import QuantumDeviceCard from '@/components/quantum-device/QuantumDeviceCard.vue'
import QuantumChipTopology from '@/components/quantum-device/QuantumChipTopology.vue'
import { getDevices } from '@/api/device'
import { queryVersion } from '@/api/version'
import {
  getDeviceStatusTagType,
  getDeviceStatusDisplay,
  getEnable,
  getStatus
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
const DEVICE_STATUS_OPTIONS = [
  ...DEVICE_STATUS_VALUES.map(value => ({ value, label: getStatus(value) })),
  { value: 'disabled', label: '已禁用' }
]
const KNOWN_VENDORS = [
  '逻辑比特', '量旋科技', '中科酷原', '国仪量子', '启科量子', '北京量子院',
  '玻色量子', '国基量子', '幺正量子', 'Qiskit', 'QuTiP', 'Stim', 'QCOS'
]

export default {
  name: 'QuantumDeviceOverview',
  components: { QuantumDeviceCard, QuantumChipTopology, Clock, RefreshInterval },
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
      activeDataTab: 'basic',
      versionData: {},
      Close: markRaw(Close),
      Download: markRaw(Download)
    }
  },
  computed: {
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
    summaryRows() {
      if (!this.selectedDevice) return []
      const device = this.selectedDevice
      const readoutValues = device.qubits.flatMap(item => {
        const values = [item.readout_fidelity_0, item.readout_fidelity_1]
          .map(value => this.toNumber(value))
          .filter(value => value !== null)
        return values.length ? [this.averageNumbers(values)] : []
      })
      return [
        this.buildSummaryRow('T1 (μs)', this.getMetricValues(device.qubits, 't1'), 'time', device.t1Value),
        this.buildSummaryRow('T2 (μs)', this.getMetricValues(device.qubits, 't2'), 'time', device.t2Value),
        this.buildSummaryRow(
          '单比特门保真度',
          this.getMetricValues(device.qubits, 'xeb_fidelity'),
          'fidelity',
          device.fidelity1qValue
        ),
        this.buildSummaryRow(
          '双比特门保真度',
          this.getMetricValues(device.couplers, 'cz_fidelity'),
          'fidelity',
          device.fidelity2qValue
        ),
        this.buildSummaryRow('读取保真度', readoutValues, 'fidelity')
      ]
    },
    singleQubitRows() {
      if (!this.selectedDevice) return []
      return this.selectedDevice.qubits.map((item, index) => {
        const readoutValues = [item.readout_fidelity_0, item.readout_fidelity_1]
          .map(value => this.toNumber(value))
          .filter(value => value !== null)
        return {
          qubit: this.formatQubitId(item.qubit_id ?? item.id ?? index),
          t1: this.formatTimeValue(item.t1),
          t2: this.formatTimeValue(item.t2),
          singleFidelity: this.formatFidelityValue(item.xeb_fidelity),
          readoutFidelity: readoutValues.length
            ? this.formatFidelityValue(this.averageNumbers(readoutValues))
            : '-'
        }
      })
    },
    doubleQubitRows() {
      if (!this.selectedDevice) return []
      return this.selectedDevice.couplers.map((item, index) => {
        const pair = Array.isArray(item.qubits) ? item.qubits : []
        return {
          connection: pair.length === 2
            ? `${this.formatQubitId(pair[0])} — ${this.formatQubitId(pair[1])}`
            : `连接 ${index + 1}`,
          fidelity: this.formatFidelityValue(item.cz_fidelity)
        }
      })
    }
  },
  created() {
    this.fetchVersion()
    this.fetchDevices()
  },
  methods: {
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
        chipId: String(configs.chip_name || details.chip_name || device.name || fallbackName || '-'),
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
    averageNumbers(values) {
      if (!values.length) return null
      return values.reduce((sum, value) => sum + value, 0) / values.length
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
    buildSummaryRow(parameter, values, type, avgFallback = null) {
      const formatter = type === 'time' ? this.formatTimeValue : this.formatFidelityValue
      return {
        parameter,
        min: values.length ? formatter(Math.min(...values)) : '-',
        max: values.length ? formatter(Math.max(...values)) : '-',
        avg: values.length ? formatter(this.averageNumbers(values)) : formatter(avgFallback)
      }
    },
    fidelityPercent(value) {
      const number = this.toNumber(value)
      return number === null ? 0 : Math.max(0, Math.min(100, number * 100))
    },
    formatQubitId(value) {
      const text = String(value)
      return text.toUpperCase().startsWith('Q') ? text : `Q${text}`
    },
    openDetails(device) {
      this.selectedDevice = device
      this.activeDataTab = 'basic'
      this.drawerVisible = true
    },
    downloadData() {
      let headers = []
      let rows = []
      if (this.activeDataTab === 'single') {
        headers = ['量子比特', 'T1 (μs)', 'T2 (μs)', '单比特门保真度', '读取保真度']
        rows = this.singleQubitRows.map(item => [
          item.qubit, item.t1, item.t2, item.singleFidelity, item.readoutFidelity
        ])
      } else if (this.activeDataTab === 'double') {
        headers = ['量子比特连接', '双比特门保真度']
        rows = this.doubleQubitRows.map(item => [item.connection, item.fidelity])
      } else {
        headers = ['参数', '最小', '最大', '平均']
        rows = this.summaryRows.map(item => [item.parameter, item.min, item.max, item.avg])
      }
      const escapeCell = value => `"${String(value ?? '').replace(/"/g, '""')}"`
      const csv = [headers, ...rows].map(row => row.map(escapeCell).join(',')).join('\r\n')
      const blob = new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      const filename = String(this.selectedDevice.displayName).replace(/[\\/:*?"<>|]/g, '_')
      link.href = url
      link.download = `${filename}-${this.activeDataTab}-chip-data.csv`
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
  min-height: calc(100vh - 50px);
  padding: 24px;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 95% 0%, rgba(61, 185, 203, 0.08), transparent 25%),
    var(--el-bg-color-page);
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

.resource-count {
  margin-left: auto;
  color: var(--el-text-color-secondary);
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
    color: var(--el-text-color-secondary);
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

.detail-header {
  display: flex;
  margin: -8px -4px 22px;
  padding: 0 4px 20px;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.detail-title-row {
  display: flex;
  min-width: 0;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;

  h2 {
    margin: 0;
    font-size: 23px;
    font-weight: 600;
  }
}

.wuyue-prefix {
  font-size: 20px;
  font-weight: 500;
}

.calibration-time {
  display: flex;
  margin: 12px 0 0;
  align-items: center;
  gap: 7px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.detail-section {
  margin-bottom: 25px;
}

.section-title {
  margin: 0 0 16px;
  color: var(--el-text-color-primary);
  font-size: 17px;
  font-weight: 600;
}

.basic-section {
  padding-bottom: 2px;
}

.basic-info-grid {
  display: grid;
  padding: 6px 0;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 55px;
}

.basic-info-item {
  display: grid;
  min-width: 0;
  min-height: 42px;
  align-items: center;
  grid-template-columns: 105px minmax(0, 1fr);
  gap: 12px;

  > span {
    color: var(--el-text-color-secondary);
    font-size: 13px;
    text-align: right;
  }

  strong {
    min-width: 0;
    overflow: hidden;
    font-size: 14px;
    font-weight: 500;
    text-overflow: ellipsis;
  }
}

.fidelity-summary {
  display: grid;
  margin-top: 22px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 40px;
}

.fidelity-item {
  > div:first-child {
    display: flex;
    margin-bottom: 9px;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    color: var(--el-text-color-secondary);
    font-size: 13px;

    strong {
      color: var(--el-text-color-primary);
      font-weight: 500;
    }
  }
}

.fidelity-track {
  height: 8px;
  overflow: hidden;
  border-radius: 8px;
  background: var(--el-fill-color-light);

  span {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, #35c9b3, #2869db 58%, #694bd8);
    transition: width 0.35s ease;
  }
}

.data-section {
  padding-top: 2px;
}

.data-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.chip-data-tabs {
  margin-top: -5px;
}

:global(.el-drawer.quantum-device-drawer) {
  max-width: 1180px;
}

:global(.quantum-device-drawer .el-drawer__body) {
  padding: 24px 28px 32px;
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

  .basic-info-grid,
  .fidelity-summary {
    grid-template-columns: 1fr;
  }

  .basic-info-grid {
    gap: 0;
  }

  .fidelity-summary {
    gap: 18px;
  }

  :global(.quantum-device-drawer .el-drawer__body) {
    padding: 20px 16px 28px;
  }
}
</style>
