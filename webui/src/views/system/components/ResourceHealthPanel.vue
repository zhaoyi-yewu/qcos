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
  <div class="panel-wrapper resource-health-panel">
    <div class="panel-header">
      <span class="panel-title">资源健康状态</span>
      <div class="panel-toolbar" @pointerdown.stop>
        <el-tag :type="overallStatusType" size="small">
          {{ overallStatusText }}
        </el-tag>
        <el-button
          size="small"
          :icon="Refresh"
          circle
          :loading="loading"
          @click="fetchData"
        />
      </div>
    </div>

    <div v-loading="loading && !hasData" class="resource-health-body">
      <div class="resource-summary">
        <button
          v-for="resource in resourceList"
          :key="resource.id"
          type="button"
          class="summary-card"
          :class="{
            active: activeResource === resource.id,
            healthy: isResourceHealthy(resource),
            unhealthy: isResourceUnhealthy(resource)
          }"
          @click="activeResource = resource.id"
        >
          <span class="summary-title">{{ resource.title }}</span>
          <span class="summary-value">
            {{ healthyCount(resource) }} / {{ resource.rows.length }}
          </span>
          <span class="summary-detail">
            {{ resource.healthLabel }} / 总数 · 异常 {{ unhealthyCount(resource) }}
          </span>
          <span v-if="resource.collectionSuccess === 0" class="collection-error">
            指标采集失败
          </span>
          <span v-else-if="resource.queryFailed" class="collection-error">
            指标查询失败
          </span>
        </button>
      </div>

      <div class="resource-table-toolbar">
        <el-radio-group v-model="activeResource" size="small">
          <el-radio-button
            v-for="resource in resourceList"
            :key="resource.id"
            :label="resource.id"
          >
            {{ resource.title }}
          </el-radio-button>
        </el-radio-group>
        <el-checkbox v-model="unhealthyOnly" size="small">
          仅看异常
        </el-checkbox>
      </div>

      <div class="resource-table-container">
        <el-table
          :data="displayedRows"
          size="small"
          height="100%"
          :empty-text="emptyText"
          row-key="rowKey"
        >
          <el-table-column
            v-if="activeResource === 'devices'"
            prop="device"
            label="设备名称"
            min-width="150"
            show-overflow-tooltip
          />
          <el-table-column
            v-if="activeResource === 'pools'"
            prop="work_pool"
            label="工作池"
            min-width="170"
            show-overflow-tooltip
          />
          <el-table-column
            v-if="activeResource === 'pools'"
            prop="work_pool_type"
            label="类型"
            width="80"
          />
          <el-table-column
            v-if="activeResource === 'pools'"
            prop="work_pool_infra_type"
            label="设施类型"
            width="110"
            show-overflow-tooltip
          />
          <el-table-column
            v-if="activeResource === 'workers'"
            label="工作器"
            min-width="170"
            show-overflow-tooltip
          >
            <template #default="scope">
              {{ scope.row.worker || '(无工作器)' }}
            </template>
          </el-table-column>
          <el-table-column
            v-if="activeResource === 'workers' || activeResource === 'queues'"
            prop="work_pool"
            label="工作池"
            min-width="160"
            show-overflow-tooltip
          />
          <el-table-column
            v-if="activeResource === 'workers'"
            prop="device"
            label="设备"
            min-width="120"
            show-overflow-tooltip
          />
          <el-table-column
            v-if="activeResource === 'queues'"
            prop="work_queue"
            label="工作队列"
            min-width="150"
            show-overflow-tooltip
          />
          <el-table-column
            prop="status"
            label="当前状态"
            width="120"
          >
            <template #default="scope">
              <el-tag :type="healthTagType(scope.row)" size="small">
                {{ scope.row.status || 'unknown' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            label="启用状态"
            width="90"
          >
            <template #default="scope">
              <el-tag
                :type="scope.row.enabled === 'true' ? 'success' : 'info'"
                size="small"
              >
                {{ scope.row.enabled === 'true' ? '启用' : '停用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            v-if="activeResource === 'queues'"
            label="迟到任务"
            width="100"
          >
            <template #default="scope">
              {{ scope.row.lateRuns ?? '--' }}
            </template>
          </el-table-column>
          <el-table-column
            v-if="activeResource === 'pools' || activeResource === 'queues'"
            :label="activeResourceDef.healthLabel"
            width="100"
          >
            <template #default="scope">
              <el-tag :type="healthTagType(scope.row)" size="small">
                {{ healthText(scope.row) }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script>
import { Refresh } from '@element-plus/icons-vue'
import { PROMQL, queryPrometheus } from '@/api/monitor'

const RESOURCE_DEFS = [
  {
    id: 'devices',
    title: '设备',
    healthLabel: '在线',
    query: PROMQL.deviceOnline,
    collectionResource: 'device'
  },
  {
    id: 'pools',
    title: '工作池',
    healthLabel: '健康',
    query: PROMQL.workPoolHealthy,
    collectionResource: 'work_pool'
  },
  {
    id: 'workers',
    title: '工作器',
    healthLabel: '在线',
    query: PROMQL.workerOnline,
    collectionResource: 'worker'
  },
  {
    id: 'queues',
    title: '工作队列',
    healthLabel: '健康',
    query: PROMQL.workQueueHealthy,
    collectionResource: 'work_queue'
  }
]

function extractVector(response) {
  if (!response || response.status !== 'success' || !response.data) {
    return null
  }
  return (response.data.result || []).map(item => ({
    ...(item.metric || {}),
    value: Number(item.value?.[1])
  })).filter(item => Number.isFinite(item.value))
}

export default {
  name: 'ResourceHealthPanel',
  props: {
    refreshTrigger: {
      type: Number,
      default: 0
    }
  },
  data() {
    return {
      Refresh,
      loading: false,
      loadError: false,
      collectionQueryFailed: false,
      lateRunQueryFailed: false,
      activeResource: 'devices',
      unhealthyOnly: false,
      resourceList: RESOURCE_DEFS.map(def => ({
        ...def,
        rows: [],
        collectionSuccess: null,
        queryFailed: false
      }))
    }
  },
  computed: {
    activeResourceDef() {
      return this.resourceList.find(item => item.id === this.activeResource) ||
        this.resourceList[0]
    },
    displayedRows() {
      const rows = this.unhealthyOnly
        ? this.activeResourceDef.rows.filter(row => row.value !== 1)
        : this.activeResourceDef.rows
      return rows.map(row => ({
        ...row,
        rowKey: this.rowKey(row)
      }))
    },
    hasData() {
      return this.resourceList.some(resource =>
        resource.rows.length > 0 || resource.collectionSuccess !== null ||
        resource.queryFailed
      )
    },
    totalUnhealthy() {
      return this.resourceList.reduce(
        (total, resource) => total + this.unhealthyCount(resource),
        0
      )
    },
    hasCollectionFailure() {
      return this.resourceList.some(resource => resource.collectionSuccess === 0)
    },
    hasQueryFailure() {
      return this.collectionQueryFailed || this.lateRunQueryFailed ||
        this.resourceList.some(resource => resource.queryFailed)
    },
    overallStatusText() {
      if (this.loadError) return '查询失败'
      if (this.hasCollectionFailure || this.hasQueryFailure) return '数据异常'
      if (!this.hasData) return '暂无数据'
      if (this.totalUnhealthy > 0) return `${this.totalUnhealthy} 项异常`
      return '运行正常'
    },
    overallStatusType() {
      if (this.hasCollectionFailure || this.hasQueryFailure ||
        this.totalUnhealthy > 0 || (this.loadError && !this.hasData)) {
        return 'danger'
      }
      return this.hasData ? 'success' : 'info'
    },
    emptyText() {
      if (this.activeResourceDef.collectionSuccess === 0) return '指标采集失败'
      if (this.activeResourceDef.queryFailed || this.loadError) return '查询失败'
      if (this.unhealthyOnly) return '没有异常资源'
      return '暂无资源数据'
    }
  },
  watch: {
    refreshTrigger() {
      this.fetchData()
    }
  },
  mounted() {
    this.fetchData()
  },
  methods: {
    healthyCount(resource) {
      return resource.rows.filter(row => row.value === 1).length
    },
    unhealthyCount(resource) {
      return resource.rows.length - this.healthyCount(resource)
    },
    isResourceUnhealthy(resource) {
      return resource.collectionSuccess === 0 || resource.queryFailed ||
        this.unhealthyCount(resource) > 0
    },
    isResourceHealthy(resource) {
      return resource.collectionSuccess === 1 &&
        !this.isResourceUnhealthy(resource)
    },
    healthTagType(row) {
      if (row.value === 1) return 'success'
      if (row.value === -1) return 'warning'
      return 'danger'
    },
    healthText(row) {
      if (row.value === -1) return '未知'
      return row.value === 1 ? '健康' : '异常'
    },
    rowKey(row) {
      return [row.device, row.work_pool, row.worker, row.work_queue, row.status]
        .filter(value => value !== undefined)
        .join('|')
    },
    findCollectionStatus(response, resourceName) {
      const rows = extractVector(response) || []
      const match = rows.find(row => row.resource === resourceName)
      return match ? match.value : null
    },
    async fetchData() {
      if (this.loading) return
      this.loading = true
      try {
        const requests = [
          ...this.resourceList.map(resource =>
            queryPrometheus(resource.query).catch(() => null)
          ),
          queryPrometheus(PROMQL.resourceCollectionSuccess).catch(() => null),
          queryPrometheus(PROMQL.workQueueLateRuns).catch(() => null)
        ]
        const responses = await Promise.all(requests)
        const collectionResponse = responses[RESOURCE_DEFS.length]
        const lateRunResponse = responses[RESOURCE_DEFS.length + 1]
        this.collectionQueryFailed = extractVector(collectionResponse) === null
        this.lateRunQueryFailed = extractVector(lateRunResponse) === null
        const lateRunRows = extractVector(lateRunResponse) || []
        const lateRunMap = new Map(lateRunRows.map(row => [
          `${row.work_pool}|${row.work_queue}`,
          row.value
        ]))

        this.resourceList.forEach((resource, index) => {
          const rows = extractVector(responses[index])
          resource.rows = rows || []
          resource.queryFailed = rows === null
          resource.collectionSuccess = this.findCollectionStatus(
            collectionResponse,
            resource.collectionResource
          )
          if (resource.id === 'queues') {
            resource.rows.forEach(row => {
              row.lateRuns = lateRunMap.get(`${row.work_pool}|${row.work_queue}`)
            })
          }
        })
        this.loadError = responses.every(response => response === null)
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
.resource-health-panel {
  height: 100%;
  min-height: 0;
}

.panel-header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  box-sizing: border-box;
  height: 33px;
  padding: 6px 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.panel-title {
  color: var(--el-text-color-primary);
  font-size: 14px;
  font-weight: 700;
}

.panel-toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
}

.resource-health-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 10px;
  overflow: hidden;
}

.resource-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.summary-card {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 3px;
  min-width: 0;
  padding: 8px 12px;
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
}

.summary-card.healthy {
  background: var(--el-color-success-light-9);
  border-color: var(--el-color-success-light-5);
}

.summary-card.active {
  border-color: var(--el-color-primary);
}

.summary-card.unhealthy {
  background: var(--el-color-danger-light-9);
  border-color: var(--el-color-danger-light-5);
}

.summary-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.summary-value {
  font-size: 22px;
  line-height: 1.2;
  font-weight: 700;
}

.summary-card.unhealthy .summary-value,
.collection-error {
  color: var(--el-color-danger);
}

.summary-detail,
.collection-error {
  font-size: 11px;
  white-space: nowrap;
}

.resource-table-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.resource-table-container {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

@media (max-width: 1000px) {
  .resource-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
