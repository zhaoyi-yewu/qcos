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
  <div v-loading="loading" class="project-detail-container">
    <div class="header">
      <h2>项目详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ projectDetails.name || '未命名' }}</h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="项目ID">
          {{ projectDetails.id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="项目名称">
          {{ projectDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="项目描述" :span="2">
          <div class="description-content">
            {{ projectDetails.description || '未填写' }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ projectDetails.created_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ projectDetails.updated_at || '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getProject } from '@/api/account'

export default {
  name: 'ProjectDetails',
  data() {
    return {
      loading: false,
      projectId: this.$route.params.projectId,
      projectDetails: {
        id: '',
        name: '',
        description: '',
        created_at: '',
        updated_at: ''
      }
    }
  },
  watch: {
    '$route.params.projectId'(newVal) {
      if (newVal !== this.projectId) {
        this.projectId = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    async queryData() {
      this.loading = true
      try {
        await this.fetchProjectDetails()
      } finally {
        this.loading = false
      }
    },

    async fetchProjectDetails() {
      try {
        const response = await getProject(this.projectId)
        if (!response.error) {
          this.projectDetails = response.result
        } else {
          this.$message.error(`获取项目详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取项目详情失败:', error)
        this.$message.error('获取项目详情失败，请检查网络连接')
      }
    }
  }
}
</script>

<style scoped>
.project-detail-container {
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
