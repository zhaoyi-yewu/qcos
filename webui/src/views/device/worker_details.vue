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
  <div v-loading="loading" class="worker-detail-container">
    <div class="header">
      <h2>工作器详情</h2>
      <el-button
        type="warning"
        :icon="Refresh"
        :loading="restarting"
        @click="handleRestartWorker(workerDetails.worker_name)"
      >
        重启工作器
      </el-button>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ workerDetails.worker_name || '未命名工作器' }}</h2>
        <el-tag :type="getWorkerStatusTagType(workerDetails.worker_status)">
          {{ getWorkerStatusDisplay(workerDetails.worker_status) }}
        </el-tag>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="工作器名称">
          {{ workerDetails.worker_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="工作池">
          {{ workerDetails.work_pool || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="设备名称">
          {{ workerDetails.device_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="工作器状态">
          <el-tag :type="getWorkerStatusTagType(workerDetails.worker_status)">
            {{ getWorkerStatusDisplay(workerDetails.worker_status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="进程ID" :span="2">
          {{ workerDetails.pid ?? '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getWorker, restartWorker } from '@/api/workflow'

export default {
  name: 'WorkerDetails',
  data() {
    return {
      loading: false,
      restarting: false,
      // expose the Refresh icon to the template via data (markRaw); it is
      // only used as an :icon value, not as a component tag
      Refresh: markRaw(Refresh),
      workerName: this.$route.params.workerName,
      workerDetails: {
        worker_name: '',
        work_pool: '',
        device_name: '',
        worker_status: '',
        pid: ''
      }
    }
  },
  watch: {
    '$route.params.workerName'(newVal) {
      if (newVal !== this.workerName) {
        this.workerName = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    getWorkerStatusDisplay(status) {
      if (status === 'online') return '在线'
      return '离线'
    },
    getWorkerStatusTagType(status) {
      if (status === 'online') return 'success'
      return 'info'
    },

    async queryData() {
      await this.fetchWorkerDetails()
    },

    async fetchWorkerDetails() {
      this.loading = true
      try {
        const response = await getWorker(this.workerName)
        if (!response.error && response.result) {
          this.workerDetails = response.result
        } else {
          this.$message.error(`获取工作器详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取工作器详情失败:', error)
        this.$message.error('获取工作器详情失败，请检查网络连接')
      } finally {
        this.loading = false
      }
    },

    handleRestartWorker(workerName) {
      if (!workerName) {
        ElMessage.warning('工作器名称无效，无法重启')
        return
      }
      ElMessageBox.confirm(
        `确定要重启工作器 "${workerName}" 吗？重启期间该工作器上的作业将受到影响。`,
        '重启工作器',
        {
          confirmButtonText: '确定重启',
          cancelButtonText: '取消',
          type: 'warning'
        }
      )
        .then(() => {
          this.doRestartWorker(workerName)
        })
        .catch(() => {})
    },

    async doRestartWorker(workerName) {
      this.restarting = true
      try {
        const response = await restartWorker(workerName)
        if (!response.error) {
          ElMessage.success(`工作器 "${workerName}" 重启指令已发送`)
          // refresh details after a short delay to pick up status change
          setTimeout(() => {
            this.fetchWorkerDetails()
          }, 2000)
        } else {
          ElMessage.error(`重启工作器失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('重启工作器失败:', error)
        ElMessage.error('重启工作器失败，请检查网络连接')
      } finally {
        this.restarting = false
      }
    }
  }
}
</script>

<style scoped>
.worker-detail-container {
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
