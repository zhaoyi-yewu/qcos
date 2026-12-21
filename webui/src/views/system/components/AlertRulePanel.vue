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
  <div class="alert-rule-panel">
    <PageTable
      ref="pageTableRef"
      :fetch-data="fetchAlertRules"
      search-placeholder="全局搜索：告警名称 / 分组 / 表达式 …"
      row-key="id"
      @selection-change="handleSelectionChange"
    >
      <template #toolbar-actions>
        <el-button
          type="primary"
          size="small"
          :icon="Plus"
          @click="openCreateDialog"
        >
          新增规则
        </el-button>
        <el-button
          size="small"
          :icon="Download"
          :loading="importing"
          @click="handleImportDefaults"
        >
          导入默认规则
        </el-button>
        <el-button
          size="small"
          :icon="Refresh"
          :loading="syncing"
          @click="handleSync"
        >
          同步到监控系统
        </el-button>
        <el-button
          size="small"
          :icon="View"
          @click="handleShowPrometheusRules"
        >
          已加载规则
        </el-button>
        <el-button
          type="danger"
          size="small"
          :icon="Delete"
          :disabled="deletableRows.length === 0"
          @click="handleBatchDelete"
        >
          批量删除 ({{ deletableRows.length }})
        </el-button>
      </template>
      <el-table-column
        type="selection"
        class-name="center-column"
        fixed="left"
        width="50"
        :selectable="isRowDeletable"
      />
      <filterable-table-column
        prop="alert_name"
        label="告警名称"
        fixed="left"
        min-width="220"
        class-name="left-column"
        sortable="custom"
        show-overflow-tooltip
      />
      <filterable-table-column
        prop="group_name"
        label="规则分组"
        sortable="custom"
      />
      <el-table-column
        label="级别"
        width="90"
      >
        <template #default="scope">
          <el-tag :type="severityTagType(ruleSeverity(scope.row))" size="small">
            {{ ruleSeverity(scope.row) }}
          </el-tag>
        </template>
      </el-table-column>
      <filterable-table-column
        prop="expr"
        label="PromQL 表达式"
        min-width="260"
        class-name="left-column"
        show-overflow-tooltip
      />
      <filterable-table-column
        prop="for_duration"
        label="持续时间"
        width="90"
      >
        <template #default="scope">
          {{ scope.row.for_duration || '0m' }}
        </template>
      </filterable-table-column>
      <filterable-table-column
        prop="is_default"
        label="来源"
        width="90"
      >
        <template #default="scope">
          <el-tag :type="scope.row.is_default ? 'info' : 'success'" size="small">
            {{ scope.row.is_default ? '默认' : '自定义' }}
          </el-tag>
        </template>
      </filterable-table-column>
      <el-table-column
        label="启用"
        class-name="center-column"
        width="80"
      >
        <template #default="scope">
          <el-switch
            :model-value="scope.row.enabled"
            :loading="scope.row._toggling === true"
            @change="(value) => handleToggleEnabled(scope.row, value)"
          />
        </template>
      </el-table-column>
      <filterable-table-column
        prop="updated_at"
        label="更新时间"
        sortable="custom"
      />
      <el-table-column
        label="操作"
        class-name="center-column"
        fixed="right"
        width="140"
      >
        <template #default="scope">
          <el-tooltip content="查看详情" placement="top">
            <el-button
              link
              :icon="View"
              @click="openDetailDialog(scope.row)"
            />
          </el-tooltip>
          <el-tooltip
            :content="scope.row.is_default ? '默认规则仅支持启用/禁用' : '编辑'"
            placement="top"
          >
            <el-button
              link
              type="primary"
              :icon="Edit"
              :disabled="scope.row.is_default"
              @click="openUpdateDialog(scope.row)"
            />
          </el-tooltip>
          <el-tooltip
            :content="scope.row.is_default ? '默认规则不可删除，可禁用' : '删除'"
            placement="top"
          >
            <el-button
              link
              type="danger"
              :icon="Delete"
              :disabled="scope.row.is_default"
              @click="handleDelete(scope.row)"
            />
          </el-tooltip>
        </template>
      </el-table-column>
    </PageTable>

    <!-- create/update alert rule dialog -->
    <el-dialog
      v-model="showFormDialog"
      :title="formMode === 'create' ? '新增告警规则' : '编辑告警规则'"
      width="720px"
      align-center
      draggable
      @close="resetFormDialog"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="110px"
        label-position="right"
      >
        <el-form-item label="规则分组" prop="group_name">
          <el-input
            v-model="formData.group_name"
            placeholder="例如 qcos-user（字母、数字、_、-、.）"
          />
        </el-form-item>
        <el-form-item label="告警名称" prop="alert_name">
          <el-input
            v-model="formData.alert_name"
            placeholder="例如 QcosJobBacklog（须符合 Prometheus 告警命名）"
          />
        </el-form-item>
        <el-form-item label="PromQL" prop="expr">
          <el-input
            v-model="formData.expr"
            type="textarea"
            :rows="3"
            placeholder='例如 sum(total{status="queued"}) > 50'
          />
        </el-form-item>
        <el-form-item label="持续时间" prop="for_duration">
          <el-input
            v-model="formData.for_duration"
            placeholder="例如 5m；留空表示立即触发"
            style="width: 200px"
          />
          <span class="form-hint">格式：数字 + s/m/h/d/w/y</span>
        </el-form-item>
        <el-form-item label="告警级别" prop="severity">
          <el-select v-model="formData.severity" style="width: 200px">
            <el-option label="critical" value="critical" />
            <el-option label="warning" value="warning" />
            <el-option label="info" value="info" />
          </el-select>
        </el-form-item>
        <el-form-item label="摘要" prop="summary">
          <el-input
            v-model="formData.summary"
            placeholder="annotations.summary，支持 {{ $labels.xxx }} 模板"
          />
        </el-form-item>
        <el-form-item label="详细描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="annotations.description，支持 {{ $labels.xxx }}、{{ $value }} 模板"
          />
        </el-form-item>
        <el-form-item label="额外标签" prop="extraLabelsText">
          <el-input
            v-model="formData.extraLabelsText"
            type="textarea"
            :rows="2"
            placeholder='可选，JSON 对象，例如 {"team": "qcos"}'
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showFormDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- read-only rule detail dialog -->
    <el-dialog
      v-model="showDetailDialog"
      title="告警规则详情"
      width="720px"
      align-center
      draggable
    >
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="告警名称">
          {{ detailRule.alert_name }}
        </el-descriptions-item>
        <el-descriptions-item label="规则分组">
          {{ detailRule.group_name }}
        </el-descriptions-item>
        <el-descriptions-item label="来源">
          {{ detailRule.is_default ? '默认规则' : '自定义规则' }}
        </el-descriptions-item>
        <el-descriptions-item label="启用">
          {{ detailRule.enabled ? '是' : '否' }}
        </el-descriptions-item>
        <el-descriptions-item label="持续时间">
          {{ detailRule.for_duration || '0m' }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ detailRule.updated_at }}
        </el-descriptions-item>
      </el-descriptions>
      <div class="detail-block">
        <div class="detail-label">PromQL 表达式</div>
        <pre class="detail-pre">{{ detailRule.expr }}</pre>
      </div>
      <div class="detail-block">
        <div class="detail-label">Labels</div>
        <pre class="detail-pre">{{ formatJson(detailRule.labels) }}</pre>
      </div>
      <div class="detail-block">
        <div class="detail-label">Annotations</div>
        <pre class="detail-pre">{{ formatJson(detailRule.annotations) }}</pre>
      </div>
    </el-dialog>

    <!-- rule groups currently loaded by Prometheus -->
    <el-dialog
      v-model="showPrometheusDialog"
      title="已加载规则"
      width="720px"
      align-center
      draggable
    >
      <el-alert
        v-if="prometheusError"
        type="error"
        :closable="false"
        :title="prometheusError"
        style="margin-bottom: 12px"
      />
      <el-table :data="prometheusGroups" size="small" max-height="420">
        <el-table-column prop="name" label="规则分组" min-width="180" />
        <el-table-column prop="file" label="规则文件" min-width="260" show-overflow-tooltip />
        <el-table-column label="规则数" width="90">
          <template #default="scope">
            {{ (scope.row.rules || []).length }}
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import {
  Plus,
  Delete,
  Edit,
  View,
  Download,
  Refresh
} from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable'
import FilterableTableColumn from '@/components/PageTable/FilterableTableColumn.vue'
import {
  getAlertRules,
  createAlertRule,
  updateAlertRule,
  deleteAlertRules,
  importDefaultAlertRules,
  syncAlertRules,
  getPrometheusAlertRules
} from '@/api/alerts'

const ALERT_NAME_REGEX = /^[a-zA-Z_][a-zA-Z0-9_]*$/
const FOR_DURATION_REGEX = /^\d+[smhdwy]$/

export default {
  name: 'AlertRulePanel',
  components: {
    PageTable,
    FilterableTableColumn
  },
  data() {
    return {
      Plus: markRaw(Plus),
      Delete: markRaw(Delete),
      Edit: markRaw(Edit),
      View: markRaw(View),
      Download: markRaw(Download),
      Refresh: markRaw(Refresh),
      selectedRows: [],
      importing: false,
      syncing: false,
      formMode: 'create',
      showFormDialog: false,
      submitting: false,
      editingRuleId: null,
      formData: {
        group_name: 'qcos-user',
        alert_name: '',
        expr: '',
        for_duration: '5m',
        severity: 'warning',
        summary: '',
        description: '',
        extraLabelsText: ''
      },
      formRules: {
        group_name: [
          { required: true, message: '请输入规则分组', trigger: 'blur' }
        ],
        alert_name: [
          { required: true, message: '请输入告警名称', trigger: 'blur' },
          {
            validator: (rule, value, callback) => {
              if (!ALERT_NAME_REGEX.test(value || '')) {
                callback(new Error('告警名称须匹配 [a-zA-Z_][a-zA-Z0-9_]*'))
              } else {
                callback()
              }
            },
            trigger: 'blur'
          }
        ],
        expr: [
          { required: true, message: '请输入 PromQL 表达式', trigger: 'blur' }
        ],
        for_duration: [
          {
            validator: (rule, value, callback) => {
              if (value && !FOR_DURATION_REGEX.test(value)) {
                callback(new Error('格式应为数字 + s/m/h/d/w/y，例如 5m'))
              } else {
                callback()
              }
            },
            trigger: 'blur'
          }
        ],
        extraLabelsText: [
          {
            validator: (rule, value, callback) => {
              if (!value || !value.trim()) {
                callback()
                return
              }
              try {
                const parsed = JSON.parse(value)
                if (typeof parsed !== 'object' || Array.isArray(parsed)) {
                  callback(new Error('额外标签必须是 JSON 对象'))
                } else {
                  callback()
                }
              } catch (e) {
                callback(new Error('额外标签不是合法的 JSON'))
              }
            },
            trigger: 'blur'
          }
        ]
      },
      showDetailDialog: false,
      detailRule: {},
      showPrometheusDialog: false,
      prometheusGroups: [],
      prometheusError: ''
    }
  },
  computed: {
    // Only user rules can be deleted; default rules are disable-only.
    deletableRows() {
      return this.selectedRows.filter(row => !row.is_default)
    }
  },
  methods: {
    async fetchAlertRules(params) {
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
      return await getAlertRules(query)
    },

    ruleSeverity(row) {
      return (row.labels && row.labels.severity) || 'info'
    },

    severityTagType(severity) {
      if (severity === 'critical') return 'danger'
      if (severity === 'warning') return 'warning'
      return 'info'
    },

    isRowDeletable(row) {
      return !row.is_default
    },

    handleSelectionChange(selection) {
      this.selectedRows = selection
    },

    formatJson(value) {
      if (!value) return '{}'
      try {
        return JSON.stringify(value, null, 2)
      } catch (e) {
        return String(value)
      }
    },

    buildPayload() {
      const labels = { severity: this.formData.severity }
      if (this.formData.extraLabelsText && this.formData.extraLabelsText.trim()) {
        Object.assign(labels, JSON.parse(this.formData.extraLabelsText))
      }
      const annotations = {}
      if (this.formData.summary) {
        annotations.summary = this.formData.summary
      }
      if (this.formData.description) {
        annotations.description = this.formData.description
      }
      return {
        group_name: this.formData.group_name,
        alert_name: this.formData.alert_name,
        expr: this.formData.expr,
        for_duration: this.formData.for_duration || '',
        labels,
        annotations,
        enabled: true
      }
    },

    openCreateDialog() {
      this.formMode = 'create'
      this.editingRuleId = null
      this.formData = {
        group_name: 'qcos-user',
        alert_name: '',
        expr: '',
        for_duration: '5m',
        severity: 'warning',
        summary: '',
        description: '',
        extraLabelsText: ''
      }
      this.showFormDialog = true
    },

    openUpdateDialog(row) {
      this.formMode = 'update'
      this.editingRuleId = row.id
      const labels = { ...(row.labels || {}) }
      const severity = labels.severity || 'warning'
      delete labels.severity
      this.formData = {
        group_name: row.group_name,
        alert_name: row.alert_name,
        expr: row.expr,
        for_duration: row.for_duration || '',
        severity,
        summary: (row.annotations && row.annotations.summary) || '',
        description: (row.annotations && row.annotations.description) || '',
        extraLabelsText: Object.keys(labels).length > 0
          ? JSON.stringify(labels)
          : ''
      }
      this.showFormDialog = true
    },

    resetFormDialog() {
      this.editingRuleId = null
      if (this.$refs.formRef) {
        this.$refs.formRef.resetFields()
      }
    },

    openDetailDialog(row) {
      this.detailRule = row
      this.showDetailDialog = true
    },

    async submitForm() {
      try {
        await this.$refs.formRef.validate()
      } catch {
        return
      }
      this.submitting = true
      try {
        const payload = this.buildPayload()
        let response
        if (this.formMode === 'create') {
          response = await createAlertRule(payload)
        } else {
          delete payload.enabled
          payload.rule_id = this.editingRuleId
          response = await updateAlertRule(payload)
        }
        if (!response.error) {
          this.$message.success(
            this.formMode === 'create' ? '告警规则创建成功' : '告警规则更新成功'
          )
          this.showFormDialog = false
          this.$refs.pageTableRef.refresh()
        } else {
          this.$message.error(`保存失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('保存告警规则失败:', error)
        this.$message.error('保存告警规则失败，请检查网络连接')
      } finally {
        this.submitting = false
      }
    },

    async handleToggleEnabled(row, value) {
      row._toggling = true
      try {
        const response = await updateAlertRule({
          rule_id: row.id,
          enabled: value
        })
        if (!response.error) {
          row.enabled = value
          this.$message.success(value ? '规则已启用' : '规则已禁用')
        } else {
          this.$message.error(`操作失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('切换规则状态失败:', error)
        this.$message.error('操作失败，请检查网络连接')
      } finally {
        row._toggling = false
      }
    },

    handleDelete(row) {
      this.$confirm(
        `确定要删除告警规则 ${row.group_name}/${row.alert_name} 吗？`,
        '删除确认',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(async() => {
        await this.deleteRules([row.id])
      }).catch(() => {})
    },

    handleBatchDelete() {
      const rows = this.deletableRows
      if (rows.length === 0) {
        this.$message.warning('默认规则不可删除，请选择自定义规则')
        return
      }
      const names = rows.map(row => row.alert_name).join(', ')
      this.$confirm(
        `确定要删除选中的 ${rows.length} 条自定义规则（${names}）吗？`,
        '批量删除确认',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(async() => {
        await this.deleteRules(rows.map(row => row.id))
      }).catch(() => {})
    },

    async deleteRules(ruleIds) {
      try {
        const response = await deleteAlertRules(ruleIds)
        if (!response.error) {
          const results = (response.result && response.result.results) || []
          const failed = results.filter(item => !item.success)
          if (failed.length > 0) {
            this.$message.error(`部分规则删除失败：${failed[0].error || '未知错误'}`)
          } else {
            this.$message.success('删除成功')
          }
          this.$refs.pageTableRef.refresh()
        } else {
          this.$message.error(`删除失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('删除告警规则失败:', error)
        this.$message.error('删除失败，请检查网络连接')
      }
    },

    handleImportDefaults() {
      this.$confirm(
        '将从默认规则文件导入系统告警规则（已存在的规则保持不变），是否继续？',
        '导入默认规则',
        {
          confirmButtonText: '导入',
          cancelButtonText: '取消',
          type: 'info'
        }
      ).then(async() => {
        this.importing = true
        try {
          const response = await importDefaultAlertRules()
          if (!response.error) {
            const result = response.result || {}
            this.$message.success(
              `导入完成：新增 ${result.imported} 条，已存在 ${result.skipped} 条`
            )
            if (result.sync_success === false) {
              this.$message.warning(
                `Prometheus 同步失败：${result.sync_error || '未知错误'}`
              )
            }
            this.$refs.pageTableRef.refresh()
          } else {
            this.$message.error(`导入失败：${response.message || '未知错误'}`)
          }
        } catch (error) {
          console.error('导入默认规则失败:', error)
          this.$message.error('导入失败，请检查网络连接')
        } finally {
          this.importing = false
        }
      }).catch(() => {})
    },

    async handleSync() {
      this.syncing = true
      try {
        const response = await syncAlertRules()
        if (!response.error) {
          const result = response.result || {}
          if (result.success) {
            this.$message.success('已同步到监控系统')
          } else {
            this.$message.error(`同步失败：${result.error || '未知错误'}`)
          }
        } else {
          this.$message.error(`同步失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('同步告警规则失败:', error)
        this.$message.error('同步失败，请检查网络连接')
      } finally {
        this.syncing = false
      }
    },

    async handleShowPrometheusRules() {
      this.showPrometheusDialog = true
      this.prometheusGroups = []
      this.prometheusError = ''
      try {
        const response = await getPrometheusAlertRules()
        if (!response.error) {
          const result = response.result || {}
          this.prometheusGroups = result.groups || []
          this.prometheusError = result.error || ''
        } else {
          this.prometheusError = response.message || '查询失败'
        }
      } catch (error) {
        console.error('查询 Prometheus 规则失败:', error)
        this.prometheusError = '查询失败，请检查网络连接'
      }
    }
  }
}
</script>

<style scoped>
.alert-rule-panel {
  display: flex;
  flex-direction: column;
}

/* Match the form label font/weight used by other QCOS forms. */
:deep(.el-form-item__label) {
  font-family: var(--el-font-family);
  font-weight: 500;
}

.form-hint {
  margin-left: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.detail-block {
  margin-top: 12px;
}

.detail-label {
  font-weight: 600;
  margin-bottom: 6px;
}

.detail-pre {
  margin: 0;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
