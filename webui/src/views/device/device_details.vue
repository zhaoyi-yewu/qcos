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
  <div v-loading="loading" class="device-detail-container">
    <div class="header">
      <h2>设备详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>
          {{ deviceDetails.name || '未命名设备' }}
          ({{ deviceDetails.alias_name || '无别名' }})
        </h2>
        <el-tag :type="getDeviceStatusTagType(deviceDetails.status)">
          {{ getDeviceStatusDisplay(deviceDetails.status, deviceDetails.is_manual) }}
        </el-tag>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="设备名称">
          {{ deviceDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备别名">
          {{ deviceDetails.alias_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="驱动名称">
          {{ deviceDetails.driver_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="驱动版本">
          {{ driverDetails.version || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="启用">
          {{ getEnable(deviceDetails.enable) }}
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getDeviceStatusTagType(deviceDetails.status)">
            {{ getDeviceStatusDisplay(deviceDetails.status, deviceDetails.is_manual) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="技术路线">
          {{ getTechTypeDisplay() }}
        </el-descriptions-item>
        <el-descriptions-item label="量子比特数">
          {{ driverDetails.max_qubits ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="默认转译器">
          {{ getDefaultTranspiler() }}
        </el-descriptions-item>
        <el-descriptions-item label="转译器开关">
          {{ getEnable(driverDetails.enable_transpiler) }}
        </el-descriptions-item>
        <el-descriptions-item label="线路聚合开关">
          {{ getEnable(driverDetails.enable_circuit_aggregation) }}
        </el-descriptions-item>
        <el-descriptions-item label="结果获取模式">
          {{ getResultsFetchMode(driverDetails.results_fetch_mode) }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的代码类型" :span="2">
          {{ driverDetails.supported_code_types || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的转译器" :span="2">
          {{ driverDetails.supported_transpilers || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的基础量子门" :span="2">
          {{ driverDetails.supported_basis_gates || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备描述" :span="2">
          {{ deviceDetails.description || '未填写' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备配置信息" :span="2">
          <pre class="detail-pre">{{ formatConfigs(deviceDetails.configs) }}</pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getDevice } from '@/api/device'
import { getDriver } from '@/api/driver'
import {
  getEnable,
  getResultsFetchMode,
  getDeviceStatusDisplay,
  getDeviceStatusTagType,
  getTechTypeName
} from '@/common/library'
import { queryVersion } from '@/api/version'

export default {
  name: 'DeviceDetails',
  data() {
    return {
      loading: false,
      versionData: {
        version: '',
        api_version: '',
        supported_api_versions: [],
        platform_version: '',
        capabilities: {}
      },
      deviceName: this.$route.params.deviceName,
      driverDetails: {
        name: '',
        alias_name: '',
        version: '',
        description: '',
        tech_type: '',
        max_qubits: '',
        enable_transpiler: '',
        transpiler: '',
        supported_transpilers: '',
        enable_circuit_aggregation: '',
        supported_code_types: '',
        supported_basis_gates: '',
        results_fetch_mode: ''
      },
      deviceDetails: {
        name: '',
        alias_name: '',
        description: '',
        driver_name: '',
        enable: '',
        status: '',
        is_manual: false,
        configs: ''
      }
    }
  },
  watch: {
    '$route.params.deviceName'(newVal) {
      if (newVal !== this.deviceName) {
        this.deviceName = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    getEnable,
    getResultsFetchMode,
    getDeviceStatusDisplay,
    getDeviceStatusTagType,

    async queryData() {
      this.loading = true
      try {
        await this.fetchVersion()
        await this.fetchDeviceDetails()
        await this.fetchDriverDetails()
      } finally {
        this.loading = false
      }
    },

    async fetchVersion() {
      try {
        const response = await queryVersion()
        if (!response.error) {
          this.versionData = response.result
        } else {
          this.$message.error(`获取版本能力失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取版本能力失败:', error)
        this.$message.error('获取版本能力失败，请检查网络连接')
      }
    },

    async fetchDeviceDetails() {
      try {
        const response = await getDevice(this.deviceName)
        if (!response.error) {
          this.deviceDetails = response.result || {}
        } else {
          this.$message.error(`获取设备详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取设备详情失败:', error)
        this.$message.error('获取设备详情失败，请检查网络连接')
      }
    },

    async fetchDriverDetails() {
      try {
        const response = await getDriver(this.deviceDetails.driver_name)
        if (!response.error) {
          this.driverDetails = response.result || {}
        } else {
          this.$message.error(`获取驱动详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取驱动详情失败:', error)
        this.$message.error('获取驱动详情失败，请检查网络连接')
      }
    },

    getTechTypeDisplay() {
      return getTechTypeName(this.versionData, this.driverDetails.tech_type)
    },

    getDefaultTranspiler() {
      if (!this.driverDetails.transpiler) {
        return '-'
      }
      const capabilities = this.versionData?.capabilities || {}
      const transpilers = capabilities.transpilers || {}
      const transpiler = transpilers[this.driverDetails.transpiler]
      return transpiler?.alias_name || this.driverDetails.transpiler
    },

    formatConfigs(configs) {
      if (configs === null || configs === undefined || configs === '') {
        return '-'
      }
      return JSON.stringify(configs, null, 2)
    }
  }
}
</script>

<style scoped>
.device-detail-container {
  padding: 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.detail-card {
  margin-bottom: 20px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.detail-pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-all;
  font-family: inherit;
  color: var(--el-text-color-regular);
}

@media (max-width: 768px) {
  .header,
  .detail-header {
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
