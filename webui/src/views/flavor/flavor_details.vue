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
  <div v-loading="loading" class="flavor-detail-container">
    <div class="header">
      <h2>资源规格详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ flavorDetails.name || '未命名资源规格' }}</h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="规格ID">
          {{ flavorDetails.id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="名称">
          {{ flavorDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="项目ID">
          {{ flavorDetails.project_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="是否公开">
          {{ flavorDetails.is_public ? '是' : '否' }}
        </el-descriptions-item>
        <el-descriptions-item label="最小量子比特数">
          {{ flavorDetails.min_qubits ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="最大量子比特数">
          {{ flavorDetails.max_qubits ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="最小单比特门保真度">
          {{ flavorDetails.gate_fidelity_1q_min ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="最小双比特门保真度">
          {{ flavorDetails.gate_fidelity_2q_min ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ flavorDetails.created_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ flavorDetails.updated_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备组" :span="2">
          {{ formatDeviceGroups(flavorDetails.device_groups) }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">
          {{ flavorDetails.description || '未填写' }}
        </el-descriptions-item>
        <el-descriptions-item label="额外属性" :span="2">
          <pre class="detail-pre">{{ formatExtraProperties(flavorDetails.extra_properties) }}</pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getFlavor } from '@/api/flavor'

export default {
  name: 'FlavorDetails',
  data() {
    return {
      loading: false,
      flavorId: this.$route.params.flavorId,
      flavorDetails: {}
    }
  },
  watch: {
    '$route.params.flavorId'(newVal) {
      if (newVal !== this.flavorId) {
        this.flavorId = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    async queryData() {
      await this.fetchFlavorDetails()
    },

    async fetchFlavorDetails() {
      this.loading = true
      try {
        const response = await getFlavor(this.flavorId)
        if (!response.error) {
          this.flavorDetails = response.result || {}
        } else {
          this.$message.error(`获取资源规格详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取资源规格详情失败:', error)
        this.$message.error('获取资源规格详情失败，请检查网络连接')
      } finally {
        this.loading = false
      }
    },

    formatDeviceGroups(deviceGroups) {
      if (!Array.isArray(deviceGroups) || deviceGroups.length === 0) {
        return '-'
      }
      return deviceGroups.join(', ')
    },

    formatExtraProperties(extraProperties) {
      if (!extraProperties || Object.keys(extraProperties).length === 0) {
        return '-'
      }
      return JSON.stringify(extraProperties, null, 2)
    }
  }
}
</script>

<style scoped>
.flavor-detail-container {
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
