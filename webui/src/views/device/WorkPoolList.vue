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
  <div class="work-pool-list-container">
    <div class="header">
      <h2>工作池列表</h2>
    </div>
    <PageTable
      :fetch-data="fetchWorkPools"
      search-placeholder="全局搜索：工作池名称 / 类型 / 状态 …"
      row-key="work_pool_name"
    >
      <filterable-table-column
        prop="work_pool_name"
        label="工作池名称"
        fixed="left"
        min-width="180"
        class-name="center-column"
        sortable="custom"
      >
        <template #default="scope">
          <el-link
            type="primary"
            @click="viewWorkPoolDetails(scope.row.work_pool_name)"
          >
            {{ scope.row.work_pool_name }}
          </el-link>
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="work_pool_type"
        label="工作池类型"
        class-name="center-column"
        sortable="custom"
      />
      <filterable-table-column
        prop="work_pool_infra_type"
        label="设施类型"
        class-name="center-column"
        sortable="custom"
      />
      <filterable-table-column
        prop="concurrency_limit"
        label="并发限制"
        class-name="center-column"
        sortable="custom"
      >
        <template #default="scope">
          {{ formatConcurrencyLimit(scope.row.concurrency_limit) }}
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="status"
        label="状态"
        class-name="center-column"
        sortable="custom"
      >
        <template #default="scope">
          <el-tag :type="getStatusTagType(scope.row.status)">
            {{ scope.row.status || '未知' }}
          </el-tag>
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="healthy"
        label="健康状态"
        class-name="center-column"
      >
        <template #default="scope">
          <el-tag :type="getHealthTagType(scope.row.healthy)">
            {{ getHealthDisplay(scope.row.healthy) }}
          </el-tag>
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="enable"
        label="启用状态"
        class-name="center-column"
      >
        <template #default="scope">
          <el-tag :type="scope.row.enable ? 'success' : 'info'">
            {{ scope.row.enable ? '启用' : '暂停' }}
          </el-tag>
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="queue_names"
        label="工作队列"
        min-width="220"
        class-name="queue-names-column"
        show-overflow-tooltip
      >
        <template #default="scope">
          <div
            class="queue-health-cell"
            :class="getQueueHealthClass(scope.row.queues)"
          >
            {{ formatQueueNames(scope.row.queue_names) }}
          </div>
        </template>
      </filterable-table-column>
      <el-table-column
        label="操作"
        class-name="center-column"
        fixed="right"
        width="70"
      >
        <template #default="scope">
          <el-tooltip content="查看详情" placement="top">
            <el-button
              link
              :icon="View"
              @click="viewWorkPoolDetails(scope.row.work_pool_name)"
            />
          </el-tooltip>
        </template>
      </el-table-column>
    </PageTable>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { View } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable'
import FilterableTableColumn from '@/components/PageTable/FilterableTableColumn.vue'
import { getWorkPools } from '@/api/workflow'

export default {
  name: 'WorkPoolList',
  components: {
    PageTable,
    FilterableTableColumn
  },
  data() {
    return {
      View: markRaw(View)
    }
  },
  methods: {
    async fetchWorkPools(params) {
      const query = {
        pagination: {
          page: params.page,
          page_size: params.page_size
        }
      }
      if (params.search) {
        query.search = params.search
      }
      if (params.filters) {
        query.filters = params.filters
      }
      if (params.sort) {
        query.sort = params.sort
      }
      return await getWorkPools(query)
    },

    viewWorkPoolDetails(workPoolName) {
      this.$router.push({
        name: 'WorkPoolDetails',
        params: { workPoolName }
      })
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

    getQueueHealthClass(queues) {
      if (!Array.isArray(queues) || queues.length === 0) {
        return ''
      }
      const hasUnhealthyQueue = queues.some(queue => (
        queue.healthy !== true ||
        queue.enable !== true ||
        queue.status !== 'ready'
      ))
      return hasUnhealthyQueue
        ? 'queue-health-cell--unhealthy'
        : 'queue-health-cell--healthy'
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
.work-pool-list-container {
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color-page);
  padding: 20px;
  box-sizing: border-box;
}

.header {
  margin: 0;
}

:deep(.queue-names-column) {
  padding: 0;
}

:deep(.queue-names-column .cell) {
  padding: 0;
  text-align: left;
}

.queue-health-cell {
  min-height: 40px;
  padding: 8px 12px;
  box-sizing: border-box;
  line-height: 24px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.queue-health-cell--healthy {
  background: var(--el-color-success-light-9);
}

.queue-health-cell--unhealthy {
  background: var(--el-color-danger-light-9);
}
</style>
