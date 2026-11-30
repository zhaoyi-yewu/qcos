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
  <div v-loading="loading" class="device-group-detail-container">
    <div class="header">
      <h2>设备组详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ groupDetails.name || '未命名设备组' }}</h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="设备组ID">
          {{ groupDetails.id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备组名称">
          {{ groupDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="所属项目ID">
          {{ groupDetails.project_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="是否公开">
          {{ formatBool(groupDetails.is_public) }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ groupDetails.created_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ groupDetails.updated_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备名称列表" :span="2">
          {{ formatDeviceNames(groupDetails.device_names) }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">
          {{ groupDetails.description || '未填写' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getDeviceGroup } from '@/api/device'

export default {
  name: 'DeviceGroupDetails',
  data() {
    return {
      loading: false,
      groupId: this.$route.params.groupId,
      groupDetails: {
        id: '',
        name: '',
        project_id: '',
        description: '',
        device_names: null,
        is_public: false,
        created_at: '',
        updated_at: ''
      }
    }
  },
  watch: {
    '$route.params.groupId'(newVal) {
      if (newVal !== this.groupId) {
        this.groupId = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    formatDeviceNames(deviceNames) {
      if (!deviceNames) return '-'
      if (Array.isArray(deviceNames)) {
        if (deviceNames.length === 0) return '[]'
        return deviceNames.join(', ')
      }
      return String(deviceNames)
    },

    formatBool(val) {
      if (val === true) return '是'
      if (val === false) return '否'
      return '-'
    },

    async queryData() {
      await this.fetchGroupDetails()
    },

    async fetchGroupDetails() {
      this.loading = true
      try {
        const response = await getDeviceGroup(this.groupId)
        if (!response.error) {
          this.groupDetails = response.result || {}
        } else {
          this.$message.error(`获取设备组详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取设备组详情失败:', error)
        this.$message.error('获取设备组详情失败，请检查网络连接')
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.device-group-detail-container {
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
