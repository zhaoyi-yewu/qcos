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
  <div v-loading="loading" class="role-detail-container">
    <div class="header">
      <h2>角色详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ roleDetails.role_name || '未命名' }}</h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="角色ID">
          {{ roleDetails.id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="角色名称">
          {{ roleDetails.role_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">
          <div class="description-content">
            {{ roleDetails.description || '未填写' }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="权限" :span="2">
          <div class="description-content">
            {{ formatPermissions(roleDetails.permissions) }}
          </div>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getRole } from '@/api/account'

export default {
  name: 'RoleDetails',
  data() {
    return {
      loading: false,
      roleId: this.$route.params.roleId,
      roleDetails: {
        id: '',
        role_name: '',
        permissions: null,
        description: ''
      }
    }
  },
  watch: {
    '$route.params.roleId'(newVal) {
      if (newVal !== this.roleId) {
        this.roleId = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    formatPermissions(permissions) {
      if (!permissions) return '-'
      if (Array.isArray(permissions)) {
        return permissions.join(', ') || '-'
      }
      if (typeof permissions === 'object') {
        return Object.keys(permissions).join(', ') || '-'
      }
      return String(permissions)
    },

    async queryData() {
      this.loading = true
      try {
        await this.fetchRoleDetails()
      } finally {
        this.loading = false
      }
    },

    async fetchRoleDetails() {
      try {
        const response = await getRole(this.roleId)
        if (!response.error) {
          this.roleDetails = response.result
        } else {
          this.$message.error(`获取角色详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取角色详情失败:', error)
        this.$message.error('获取角色详情失败，请检查网络连接')
      }
    }
  }
}
</script>

<style scoped>
.role-detail-container {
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

.description-content {
  white-space: pre-line;
  word-break: break-all;
}

@media (max-width: 768px) {
  .header,
  .detail-header {
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
