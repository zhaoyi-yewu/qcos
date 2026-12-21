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
  <div v-loading="loading" class="driver-detail-container">
    <div class="header">
      <h2>驱动详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>
          {{ driverDetails.name || '未命名驱动' }}
          ({{ driverDetails.alias_name || '无别名' }})
        </h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="驱动名称">
          {{ driverDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="别名">
          {{ driverDetails.alias_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="驱动版本">
          {{ driverDetails.version || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="技术路线">
          {{ getTechTypeDisplay() }}
        </el-descriptions-item>
        <el-descriptions-item label="量子比特数">
          {{ driverDetails.max_qubits ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="结果获取模式">
          {{ getResultsFetchMode(driverDetails.results_fetch_mode) }}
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
        <el-descriptions-item label="支持的代码类型">
          {{ driverDetails.supported_code_types || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的转译器" :span="2">
          {{ driverDetails.supported_transpilers || '无' }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的基础量子门" :span="2">
          {{ driverDetails.supported_basis_gates || '无' }}
        </el-descriptions-item>
        <el-descriptions-item label="驱动描述" :span="2">
          {{ driverDetails.description || '未填写' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getDriver } from '@/api/driver'
import {
  getEnable,
  getResultsFetchMode,
  getTechTypeName
} from '@/common/library'
import { queryVersion } from '@/api/version'

export default {
  name: 'DriverDetails',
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
      driverName: this.$route.params.driverName,
      driverDetails: {
        name: '',
        alias_name: '',
        version: '',
        description: '',
        tech_type: '',
        max_qubits: '',
        enable_transpiler: '',
        supported_transpilers: '',
        transpiler: '',
        enable_circuit_aggregation: '',
        supported_code_types: '',
        supported_basis_gates: '',
        results_fetch_mode: ''
      }
    }
  },
  watch: {
    '$route.params.driverName'(newVal) {
      if (newVal !== this.driverName) {
        this.driverName = newVal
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

    async queryData() {
      this.loading = true
      try {
        await this.fetchVersion()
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

    async fetchDriverDetails() {
      try {
        const response = await getDriver(this.driverName)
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
    }
  }
}
</script>

<style scoped>
.driver-detail-container {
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

@media (max-width: 768px) {
  .header,
  .detail-header {
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
