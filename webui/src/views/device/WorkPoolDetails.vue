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
  <div v-loading="loading" class="work-pool-detail-container">
    <div class="header">
      <h2>工作池详情</h2>
      <el-button :icon="Back" @click="backToWorkPools">
        返回工作池列表
      </el-button>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ workPoolDetails.work_pool_name || '未命名工作池' }}</h2>
        <el-tag :type="getStatusTagType(workPoolDetails.status)">
          {{ workPoolDetails.status || '未知' }}
        </el-tag>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="工作池名称">
          {{ workPoolDetails.work_pool_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="工作池类型">
          {{ workPoolDetails.work_pool_type || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设施类型">
          {{ workPoolDetails.work_pool_infra_type || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="并发限制">
          {{ formatConcurrencyLimit(workPoolDetails.concurrency_limit) }}
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          {{ workPoolDetails.status || '未知' }}
        </el-descriptions-item>
        <el-descriptions-item label="健康状态">
          <el-tag :type="getHealthTagType(workPoolDetails.healthy)">
            {{ getHealthDisplay(workPoolDetails.healthy) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="启用状态">
          <el-tag :type="workPoolDetails.enable ? 'success' : 'info'">
            {{ workPoolDetails.enable ? '启用' : '暂停' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="队列名称" :span="2">
          {{ formatQueueNames(workPoolDetails.queue_names) }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card class="queue-card">
      <template #header>
        <span>工作队列（{{ queues.length }}）</span>
      </template>
      <el-table :data="queues" border empty-text="暂无工作队列">
        <el-table-column
          prop="queue_name"
          label="队列名称"
          min-width="180"
          show-overflow-tooltip
        />
        <el-table-column label="并发限制" width="110" align="center">
          <template #default="scope">
            {{ formatConcurrencyLimit(scope.row.concurrency_limit) }}
          </template>
        </el-table-column>
        <el-table-column
          prop="priority"
          label="优先级"
          width="90"
          align="center"
        />
        <el-table-column label="状态" width="110" align="center">
          <template #default="scope">
            <el-tag :type="getStatusTagType(scope.row.status)">
              {{ scope.row.status || '未知' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="启用状态" width="100" align="center">
          <template #default="scope">
            <el-tag :type="scope.row.enable ? 'success' : 'info'">
              {{ scope.row.enable ? '启用' : '暂停' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="健康状态" width="100" align="center">
          <template #default="scope">
            <el-tag :type="getHealthTagType(scope.row.healthy)">
              {{ getHealthDisplay(scope.row.healthy) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="late_runs_count"
          label="延迟运行数"
          width="120"
          align="center"
        >
          <template #default="scope">
            {{ scope.row.late_runs_count ?? '-' }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { ElMessage } from 'element-plus'
import { Back } from '@element-plus/icons-vue'
import { getWorkPool } from '@/api/workflow'

function createEmptyWorkPool() {
  return {
    work_pool_name: '',
    work_pool_type: '',
    work_pool_infra_type: '',
    concurrency_limit: null,
    status: '',
    healthy: null,
    enable: false,
    queue_names: [],
    queues: []
  }
}

export default {
  name: 'WorkPoolDetails',
  data() {
    return {
      loading: false,
      Back: markRaw(Back),
      workPoolName: this.$route.params.workPoolName,
      workPoolDetails: createEmptyWorkPool()
    }
  },
  computed: {
    queues() {
      return Array.isArray(this.workPoolDetails.queues)
        ? this.workPoolDetails.queues
        : []
    }
  },
  watch: {
    '$route.params.workPoolName'(newVal) {
      if (newVal !== this.workPoolName) {
        this.workPoolName = newVal
        this.fetchWorkPoolDetails()
      }
    }
  },
  created() {
    this.fetchWorkPoolDetails()
  },
  methods: {
    async fetchWorkPoolDetails() {
      this.loading = true
      this.workPoolDetails = createEmptyWorkPool()
      try {
        const response = await getWorkPool(this.workPoolName)
        const workPools = response.result?.work_pools
        if (!response.error && Array.isArray(workPools) && workPools.length) {
          this.workPoolDetails = workPools[0]
        } else {
          ElMessage.error(`获取工作池详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取工作池详情失败:', error)
        ElMessage.error('获取工作池详情失败，请检查网络连接')
      } finally {
        this.loading = false
      }
    },

    backToWorkPools() {
      this.$router.push({ name: 'workPoolTree' })
    },

    formatConcurrencyLimit(value) {
      return value === null || value === undefined ? '不限' : value
    },

    formatQueueNames(queueNames) {
      if (!Array.isArray(queueNames) || queueNames.length === 0) {
        return '-'
      }
      return queueNames.join(', ')
    },

    getStatusTagType(status) {
      if (status === 'ready') return 'success'
      if (status === 'paused') return 'info'
      return 'danger'
    },

    getHealthTagType(healthy) {
      if (healthy === true) return 'success'
      if (healthy === false) return 'danger'
      return 'info'
    },

    getHealthDisplay(healthy) {
      if (healthy === true) return '健康'
      if (healthy === false) return '异常'
      return '未知'
    }
  }
}
</script>

<style scoped>
.work-pool-detail-container {
  padding: 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.detail-card,
.queue-card {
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
