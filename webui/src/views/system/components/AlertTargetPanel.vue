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
  <div class="alert-target-panel">
    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="Alertmanager 默认将告警推送到本机 QCOS（http://127.0.0.1:18400/v1/alerts/webhook），此处启用的目标都会收到通知。"
      style="margin-bottom: 12px"
    />
    <PageTable
      ref="pageTableRef"
      :fetch-data="fetchAlertTargets"
      search-placeholder="全局搜索：目标名称 / 类型 …"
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
          新增目标
        </el-button>
        <el-button
          type="danger"
          size="small"
          :icon="Delete"
          :disabled="selectedRows.length === 0"
          @click="handleBatchDelete"
        >
          批量删除 ({{ selectedRows.length }})
        </el-button>
      </template>
      <el-table-column
        type="selection"
        class-name="center-column"
        fixed="left"
        width="50"
      />
      <filterable-table-column
        prop="name"
        label="目标名称"
        fixed="left"
        min-width="160"
        class-name="left-column"
        sortable="custom"
        show-overflow-tooltip
      />
      <filterable-table-column
        prop="target_type"
        label="类型"
        width="110"
      >
        <template #default="scope">
          <el-tag :type="targetTypeTagType(scope.row.target_type)" size="small">
            {{ targetTypeLabel(scope.row.target_type) }}
          </el-tag>
        </template>
      </filterable-table-column>
      <el-table-column
        label="配置摘要"
        min-width="240"
        class-name="left-column"
        show-overflow-tooltip
      >
        <template #default="scope">
          {{ configSummary(scope.row) }}
        </template>
      </el-table-column>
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
        width="150"
      >
        <template #default="scope">
          <el-tooltip content="编辑" placement="top">
            <el-button
              link
              type="primary"
              :icon="Edit"
              @click="openUpdateDialog(scope.row)"
            />
          </el-tooltip>
          <el-tooltip content="发送测试通知" placement="top">
            <el-button
              link
              type="success"
              :icon="Promotion"
              :loading="scope.row._testing === true"
              @click="handleTest(scope.row)"
            />
          </el-tooltip>
          <el-tooltip content="删除" placement="top">
            <el-button
              link
              type="danger"
              :icon="Delete"
              @click="handleDelete(scope.row)"
            />
          </el-tooltip>
        </template>
      </el-table-column>
    </PageTable>

    <!-- create/update alert target dialog -->
    <el-dialog
      v-model="showFormDialog"
      :title="formMode === 'create' ? '新增告警目标' : '编辑告警目标'"
      width="760px"
      align-center
      draggable
      @close="resetFormDialog"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="130px"
        label-position="right"
      >
        <el-form-item label="目标名称" prop="name">
          <el-input v-model="formData.name" placeholder="例如 ops-email" />
        </el-form-item>
        <el-form-item label="目标类型" prop="target_type">
          <el-select v-model="formData.target_type" style="width: 240px">
            <el-option label="邮箱（SMTP）" value="email" />
            <el-option label="钉钉机器人" value="dingtalk" />
            <el-option label="Webhook" value="webhook" />
          </el-select>
        </el-form-item>
        <el-form-item label="启用目标" prop="enabled">
          <el-switch
            v-model="formData.enabled"
            active-text="启用"
            inactive-text="停用"
          />
          <span class="form-hint">仅启用的目标会收到告警通知</span>
        </el-form-item>

        <!-- email (SMTP) settings; short fields share rows to keep the
             dialog compact, long fields (receivers, templates) span fully -->
        <template v-if="formData.target_type === 'email'">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="SMTP 服务器" prop="smtp_host">
                <el-input v-model="formData.smtp_host" placeholder="例如 smtp.example.com" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="SMTP 端口" prop="smtp_port">
                <el-input-number v-model="formData.smtp_port" :min="1" :max="65535" />
                <div class="form-hint form-hint-block">
                  SSL 通常 465，STARTTLS 通常 587，明文 25
                </div>
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="发件人地址" prop="smtp_from">
                <el-input v-model="formData.smtp_from" placeholder="例如 qcos@example.com" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="SMTP 账号" prop="smtp_username">
                <el-input v-model="formData.smtp_username" placeholder="可选，需要认证时填写" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="SMTP 密码" prop="smtp_password">
                <el-input
                  v-model="formData.smtp_password"
                  type="password"
                  show-password
                  autocomplete="new-password"
                  placeholder="加密存储；编辑时保持掩码表示不修改"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="加密方式">
                <el-checkbox v-model="formData.use_ssl">SSL（SMTP_SSL）</el-checkbox>
                <el-checkbox v-model="formData.use_tls" :disabled="formData.use_ssl">
                  STARTTLS
                </el-checkbox>
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="收件人" prop="receiversText">
            <el-input
              v-model="formData.receiversText"
              type="textarea"
              :rows="2"
              placeholder="多个邮箱用逗号或换行分隔"
            />
          </el-form-item>
          <el-form-item label="邮件主题模板" prop="subject_template">
            <el-input
              v-model="formData.subject_template"
              placeholder="默认：【QCOS告警】[$status] $alertname ($severity)"
            />
          </el-form-item>
        </template>

        <!-- DingTalk robot settings -->
        <template v-else-if="formData.target_type === 'dingtalk'">
          <el-form-item label="机器人地址" prop="webhook_url">
            <el-input
              v-model="formData.webhook_url"
              placeholder="https://oapi.dingtalk.com/robot/send?access_token=..."
            />
            <div class="form-hint">含 access_token，将加密存储；编辑时保持掩码表示不修改</div>
          </el-form-item>
          <el-form-item label="加签密钥" prop="secret">
            <el-input
              v-model="formData.secret"
              type="password"
              show-password
              autocomplete="new-password"
              placeholder="可选，钉钉机器人安全设置的加签 secret"
            />
          </el-form-item>
          <el-form-item label="@手机号" prop="atMobilesText">
            <el-input
              v-model="formData.atMobilesText"
              placeholder="可选，多个手机号用逗号分隔"
            />
          </el-form-item>
          <el-form-item label="@所有人">
            <el-switch v-model="formData.at_all" />
          </el-form-item>
          <el-form-item label="每分钟上限">
            <el-input-number
              v-model="formData.rate_limit_per_minute"
              :min="0"
              :max="100"
              style="width: 240px"
            />
            <div class="form-hint">每分钟最多发送的告警条数，超出部分将被丢弃；0 表示不限制，默认 20（钉钉机器人配额）</div>
          </el-form-item>
        </template>

        <!-- generic webhook settings -->
        <template v-else-if="formData.target_type === 'webhook'">
          <el-form-item label="Webhook URL" prop="url">
            <el-input v-model="formData.url" placeholder="https://example.com/qcos-notify" />
          </el-form-item>
          <el-form-item label="请求方法" prop="method">
            <el-select v-model="formData.method" style="width: 240px">
              <el-option label="POST" value="POST" />
              <el-option label="PUT" value="PUT" />
            </el-select>
          </el-form-item>
          <el-form-item label="请求头" prop="headersText">
            <el-input
              v-model="formData.headersText"
              type="textarea"
              :rows="3"
              placeholder='可选，JSON 对象，例如 {"Authorization": "Bearer xxx"}；敏感值将加密存储'
            />
          </el-form-item>
        </template>

        <el-form-item label="消息内容模板" prop="template">
          <el-input
            v-model="formData.template"
            type="textarea"
            :rows="6"
            placeholder="留空使用默认模板"
          />
          <el-button
            class="template-help-button"
            link
            type="primary"
            :icon="QuestionFilled"
            @click="showTemplateHelpDialog = true"
          >
            查看可用模板变量与告警示例
          </el-button>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          class="test-config-button"
          type="success"
          plain
          :icon="Promotion"
          :loading="testingForm"
          @click="handleTestForm"
        >
          测试
        </el-button>
        <el-button @click="showFormDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- template variables and example help dialog -->
    <el-dialog
      v-model="showTemplateHelpDialog"
      title="模板变量与告警示例"
      width="640px"
      align-center
      draggable
      append-to-body
    >
      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="模板支持 $var 或 ${var} 两种写法；消息内容模板留空时使用下方默认模板。"
      />
      <div class="help-section-title">可用模板变量</div>
      <el-table :data="templateVariables" size="small" border>
        <el-table-column prop="name" label="变量" width="150" />
        <el-table-column prop="desc" label="说明" />
      </el-table>
      <div class="help-section-title">告警示例模板（默认）</div>
      <div class="template-example">
        <el-button
          class="template-copy-button"
          link
          type="primary"
          size="small"
          :icon="CopyDocument"
          @click="handleCopyExampleTemplate"
        >
          复制
        </el-button>
        <pre class="template-default">{{ defaultTemplate }}</pre>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Plus, Delete, Edit, Promotion, QuestionFilled, CopyDocument } from '@element-plus/icons-vue'
import PageTable from '@/components/PageTable'
import FilterableTableColumn from '@/components/PageTable/FilterableTableColumn.vue'
import {
  getAlertTargets,
  createAlertTarget,
  updateAlertTarget,
  deleteAlertTargets,
  testAlertTarget,
  testAlertTargetConfig
} from '@/api/alerts'

// Keep in sync with senders.DEFAULT_ALERT_TEMPLATE on the backend.
const DEFAULT_TEMPLATE = '【QCOS告警】[$status] $alertname\n' +
  '级别: $severity\n实例: 实验室 - $instance\n摘要: $summary\n' +
  '详情: $description\n开始时间: $startsAt\n结束时间: $endsAt'

export default {
  name: 'AlertTargetPanel',
  components: {
    PageTable,
    FilterableTableColumn
  },
  data() {
    return {
      Plus: markRaw(Plus),
      Delete: markRaw(Delete),
      Edit: markRaw(Edit),
      Promotion: markRaw(Promotion),
      QuestionFilled: markRaw(QuestionFilled),
      CopyDocument: markRaw(CopyDocument),
      defaultTemplate: DEFAULT_TEMPLATE,
      templateVariables: [
        { name: '$status', desc: '告警状态（firing/resolved）' },
        { name: '$alertname', desc: '告警名称' },
        { name: '$severity', desc: '告警级别（默认 info）' },
        { name: '$instance', desc: '告警实例' },
        { name: '$summary', desc: '告警摘要（annotation）' },
        { name: '$description', desc: '告警详情（annotation）' },
        { name: '$startsAt', desc: '告警开始时间' },
        { name: '$endsAt', desc: '告警结束时间' },
        { name: '$generatorURL', desc: '告警来源链接' },
        { name: '$fingerprint', desc: '告警指纹' },
        { name: '$receiver', desc: '接收器名称' },
        { name: '$externalURL', desc: 'Alertmanager 外部地址' },
        { name: '$alertCount', desc: '本组告警数量' }
      ],
      showTemplateHelpDialog: false,
      selectedRows: [],
      formMode: 'create',
      showFormDialog: false,
      submitting: false,
      testingForm: false,
      editingTargetId: null,
      formData: this.emptyFormData(),
      formRules: {
        name: [
          { required: true, message: '请输入目标名称', trigger: 'blur' }
        ],
        target_type: [
          { required: true, message: '请选择目标类型', trigger: 'change' }
        ],
        smtp_host: [
          { required: true, message: '请输入 SMTP 服务器', trigger: 'blur' }
        ],
        smtp_from: [
          { required: true, message: '请输入发件人地址', trigger: 'blur' }
        ],
        receiversText: [
          { required: true, message: '请输入收件人邮箱', trigger: 'blur' }
        ],
        webhook_url: [
          { required: true, message: '请输入钉钉机器人地址', trigger: 'blur' }
        ],
        url: [
          { required: true, message: '请输入 Webhook URL', trigger: 'blur' }
        ],
        headersText: [
          {
            validator: (rule, value, callback) => {
              if (!value || !value.trim()) {
                callback()
                return
              }
              try {
                const parsed = JSON.parse(value)
                if (typeof parsed !== 'object' || Array.isArray(parsed)) {
                  callback(new Error('请求头必须是 JSON 对象'))
                } else {
                  callback()
                }
              } catch (e) {
                callback(new Error('请求头不是合法的 JSON'))
              }
            },
            trigger: 'blur'
          }
        ]
      }
    }
  },
  methods: {
    emptyFormData() {
      return {
        name: '',
        target_type: 'email',
        enabled: false,
        smtp_host: '',
        smtp_port: 25,
        smtp_from: '',
        smtp_username: '',
        smtp_password: '',
        use_ssl: false,
        use_tls: false,
        receiversText: '',
        subject_template: '',
        webhook_url: '',
        secret: '',
        atMobilesText: '',
        at_all: false,
        rate_limit_per_minute: 20,
        url: '',
        method: 'POST',
        headersText: '',
        template: ''
      }
    },

    async handleCopyExampleTemplate() {
      const content = this.defaultTemplate
      let copied = false
      if (navigator.clipboard && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(content)
          copied = true
        } catch {
          copied = false
        }
      }
      if (!copied) {
        try {
          copied = this.copyExampleWithFallback(content)
        } catch {
          copied = false
        }
      }
      if (copied) {
        this.$message.success('示例模板已复制')
      } else {
        this.$message.error('复制失败，请手动复制')
      }
    },

    // execCommand fallback supports QCOS deployments served over plain HTTP
    copyExampleWithFallback(content) {
      const activeElement = document.activeElement
      const textarea = document.createElement('textarea')
      textarea.value = content
      textarea.setAttribute('readonly', 'readonly')
      textarea.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;'
      document.body.appendChild(textarea)
      let copied = false
      try {
        textarea.focus()
        textarea.select()
        textarea.setSelectionRange(0, textarea.value.length)
        copied = document.execCommand('copy')
      } finally {
        textarea.remove()
        if (activeElement && typeof activeElement.focus === 'function') {
          activeElement.focus()
        }
      }
      return copied
    },

    async fetchAlertTargets(params) {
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
      return await getAlertTargets(query)
    },

    targetTypeLabel(type) {
      const labels = {
        email: '邮箱',
        dingtalk: '钉钉',
        webhook: 'Webhook'
      }
      return labels[type] || type
    },

    targetTypeTagType(type) {
      const types = {
        email: 'primary',
        dingtalk: 'success',
        webhook: 'warning'
      }
      return types[type] || 'info'
    },

    // Short, non-sensitive summary of the target configuration.
    configSummary(row) {
      const config = row.config || {}
      if (row.target_type === 'email') {
        const receivers = config.receivers || []
        const count = Array.isArray(receivers)
          ? receivers.length
          : String(receivers).split(',').length
        return `${config.smtp_host || '-'}:${config.smtp_port || 25}，收件人 ${count} 个`
      }
      if (row.target_type === 'dingtalk') {
        return `机器人 ${config.webhook_url || '-'}`
      }
      if (row.target_type === 'webhook') {
        return `${config.method || 'POST'} ${config.url || '-'}`
      }
      return '-'
    },

    handleSelectionChange(selection) {
      this.selectedRows = selection
    },

    buildConfig() {
      const data = this.formData
      if (data.target_type === 'email') {
        const receivers = data.receiversText
          .split(/[\n,]/)
          .map(addr => addr.trim())
          .filter(addr => addr)
        return {
          smtp_host: data.smtp_host,
          smtp_port: data.smtp_port,
          smtp_from: data.smtp_from,
          smtp_username: data.smtp_username,
          smtp_password: data.smtp_password,
          use_ssl: data.use_ssl,
          use_tls: data.use_tls,
          receivers
        }
      }
      if (data.target_type === 'dingtalk') {
        const atMobiles = data.atMobilesText
          .split(/[\n,]/)
          .map(mobile => mobile.trim())
          .filter(mobile => mobile)
        return {
          webhook_url: data.webhook_url,
          secret: data.secret,
          at_mobiles: atMobiles,
          at_all: data.at_all,
          rate_limit_per_minute: data.rate_limit_per_minute
        }
      }
      return {
        url: data.url,
        method: data.method,
        headers: data.headersText && data.headersText.trim()
          ? JSON.parse(data.headersText)
          : {}
      }
    },

    openCreateDialog() {
      this.formMode = 'create'
      this.editingTargetId = null
      this.formData = this.emptyFormData()
      this.showFormDialog = true
    },

    openUpdateDialog(row) {
      this.formMode = 'update'
      this.editingTargetId = row.id
      const config = row.config || {}
      const receivers = config.receivers || []
      const atMobiles = config.at_mobiles || []
      this.formData = {
        ...this.emptyFormData(),
        name: row.name,
        target_type: row.target_type,
        enabled: row.enabled,
        smtp_host: config.smtp_host || '',
        smtp_port: config.smtp_port || 25,
        smtp_from: config.smtp_from || '',
        smtp_username: config.smtp_username || '',
        smtp_password: config.smtp_password || '',
        use_ssl: !!config.use_ssl,
        use_tls: !!config.use_tls,
        receiversText: Array.isArray(receivers)
          ? receivers.join(', ')
          : String(receivers),
        subject_template: row.subject_template || '',
        webhook_url: config.webhook_url || '',
        secret: config.secret || '',
        atMobilesText: Array.isArray(atMobiles) ? atMobiles.join(', ') : '',
        at_all: !!config.at_all,
        rate_limit_per_minute: config.rate_limit_per_minute ?? 20,
        url: config.url || '',
        method: config.method || 'POST',
        headersText: config.headers && Object.keys(config.headers).length > 0
          ? JSON.stringify(config.headers)
          : '',
        template: row.template || ''
      }
      this.showFormDialog = true
    },

    resetFormDialog() {
      this.editingTargetId = null
      if (this.$refs.formRef) {
        this.$refs.formRef.resetFields()
      }
    },

    async submitForm() {
      try {
        await this.$refs.formRef.validate()
      } catch {
        return
      }
      this.submitting = true
      try {
        const payload = {
          name: this.formData.name,
          target_type: this.formData.target_type,
          enabled: this.formData.enabled,
          config: this.buildConfig(),
          template: this.formData.template || null,
          subject_template: this.formData.subject_template || null
        }
        let response
        if (this.formMode === 'create') {
          response = await createAlertTarget(payload)
        } else {
          payload.target_id = this.editingTargetId
          response = await updateAlertTarget(payload)
        }
        if (!response.error) {
          this.$message.success(
            this.formMode === 'create' ? '告警目标创建成功' : '告警目标更新成功'
          )
          this.showFormDialog = false
          this.$refs.pageTableRef.refresh()
        } else {
          this.$message.error(`保存失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('保存告警目标失败:', error)
        this.$message.error('保存告警目标失败，请检查网络连接')
      } finally {
        this.submitting = false
      }
    },

    async handleToggleEnabled(row, value) {
      row._toggling = true
      try {
        const response = await updateAlertTarget({
          target_id: row.id,
          enabled: value
        })
        if (!response.error) {
          row.enabled = value
          this.$message.success(value ? '目标已启用' : '目标已停用')
        } else {
          this.$message.error(`操作失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('切换目标状态失败:', error)
        this.$message.error('操作失败，请检查网络连接')
      } finally {
        row._toggling = false
      }
    },

    // Send a test notification using the values currently in the form,
    // without saving the target first. When editing a stored target,
    // target_id is included so masked secrets resolve server-side.
    async handleTestForm() {
      try {
        await this.$refs.formRef.validate()
      } catch {
        return
      }
      this.testingForm = true
      try {
        const payload = {
          target_type: this.formData.target_type,
          config: this.buildConfig(),
          template: this.formData.template || null,
          subject_template: this.formData.subject_template || null
        }
        if (this.formMode === 'update' && this.editingTargetId) {
          payload.target_id = this.editingTargetId
        }
        const response = await testAlertTargetConfig(payload)
        if (!response.error) {
          const result = response.result || {}
          if (result.success) {
            this.$message.success('测试通知发送成功，请查收')
          } else {
            this.$message.error(`测试发送失败：${result.error || '未知错误'}`)
          }
        } else {
          this.$message.error(`测试发送失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('测试当前配置失败:', error)
        this.$message.error('测试发送失败，请检查网络连接')
      } finally {
        this.testingForm = false
      }
    },

    async handleTest(row) {
      row._testing = true
      try {
        const response = await testAlertTarget(row.id)
        if (!response.error) {
          const result = response.result || {}
          if (result.success) {
            this.$message.success(`测试通知已发送到 ${row.name}`)
          } else {
            this.$message.error(`测试发送失败：${result.error || '未知错误'}`)
          }
        } else {
          this.$message.error(`测试发送失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('测试告警目标失败:', error)
        this.$message.error('测试发送失败，请检查网络连接')
      } finally {
        row._testing = false
      }
    },

    handleDelete(row) {
      this.$confirm(`确定要删除告警目标 ${row.name} 吗？`, '删除确认', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(async() => {
        await this.deleteTargets([row.id])
      }).catch(() => {})
    },

    handleBatchDelete() {
      const rows = this.selectedRows
      if (rows.length === 0) {
        this.$message.warning('请先选择要删除的告警目标')
        return
      }
      const names = rows.map(row => row.name).join(', ')
      this.$confirm(
        `确定要删除选中的 ${rows.length} 个告警目标（${names}）吗？`,
        '批量删除确认',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(async() => {
        await this.deleteTargets(rows.map(row => row.id))
      }).catch(() => {})
    },

    async deleteTargets(targetIds) {
      try {
        const response = await deleteAlertTargets(targetIds)
        if (!response.error) {
          const results = (response.result && response.result.results) || []
          const failed = results.filter(item => !item.success)
          if (failed.length > 0) {
            this.$message.error(`部分目标删除失败：${failed[0].error || '未知错误'}`)
          } else {
            this.$message.success('删除成功')
          }
          this.$refs.pageTableRef.refresh()
        } else {
          this.$message.error(`删除失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('删除告警目标失败:', error)
        this.$message.error('删除失败，请检查网络连接')
      }
    }
  }
}
</script>

<style scoped>
.alert-target-panel {
  display: flex;
  flex-direction: column;
}

/* Keep every form label (including 目标类型) on the same font and
   weight, matching the other QCOS forms. */
:deep(.el-form-item__label) {
  font-family: var(--el-font-family);
  font-weight: 500;
}

.form-hint {
  margin-left: 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* Variant used inside half-width form columns where the hint must
   wrap to its own line instead of sitting beside the input. */
.form-hint-block {
  display: block;
  margin-left: 0;
  line-height: 1.4;
}

/* Pin the form-level test button to the left of the dialog footer. */
.test-config-button {
  float: left;
}

.template-help-button {
  margin-top: 6px;
}

.help-section-title {
  margin: 16px 0 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.template-example {
  position: relative;
}

.template-copy-button {
  position: absolute;
  top: 6px;
  right: 8px;
  z-index: 1;
}

.template-default {
  margin: 0;
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  font-size: 12px;
  white-space: pre-wrap;
}
</style>
