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
  <div class="ai-agent-settings-container">
    <div class="header">
      <div>
        <h2>AI智能体设置</h2>
        <p class="page-description">
          配置可在量子AI智能体中使用的浏览器直连模型，当前用户：{{ userStore.name || '-' }}
        </p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openAddDialog">
        新增配置
      </el-button>
    </div>

    <el-alert
      title="配置与当前 QCOS 用户绑定，仅保存在当前浏览器中"
      type="info"
      :closable="false"
      show-icon
      class="storage-notice"
    >
      <template #default>
        API 密钥以明文保存在浏览器本地存储中，请勿在公共设备上保存敏感密钥。
        对话内容、附件和密钥由浏览器直接发送至配置的模型服务，不经过 Node.js/QCOS 后台。
        自定义模型不具备 QCOS MCP 工具，不能用于真实作业提交、执行或管理操作。
        模型服务需允许浏览器跨域访问；HTTPS 页面还需满足浏览器的混合内容安全限制。
      </template>
    </el-alert>

    <el-card class="provider-card" shadow="never">
      <el-table :data="providerStore.profiles" empty-text="暂无自定义模型，请点击“新增配置”">
        <el-table-column prop="name" label="配置名称" min-width="150" />
        <el-table-column label="API提供商" min-width="170">
          <template #default="{ row }">
            {{ providerLabel(row.provider) }}
          </template>
        </el-table-column>
        <el-table-column prop="model" label="模型" min-width="170" show-overflow-tooltip />
        <el-table-column label="推理强度" width="100">
          <template #default="{ row }">
            {{ reasoningEffortLabel(row.reasoningEffort) }}
          </template>
        </el-table-column>
        <el-table-column label="上下文窗口" width="120">
          <template #default="{ row }">
            {{ row.contextWindow ? `${row.contextWindow} Tokens` : '未配置' }}
          </template>
        </el-table-column>
        <el-table-column label="基础URL" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.baseUrl || '服务商默认地址' }}
          </template>
        </el-table-column>
        <el-table-column label="图片分析" width="90">
          <template #default="{ row }">
            <el-tag :type="row.supportsVision ? 'success' : 'info'" size="small">
              {{ row.supportsVision ? '支持' : '不支持' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" :icon="Edit" @click="openEditDialog(row)">
              编辑
            </el-button>
            <el-button link type="danger" :icon="Delete" @click="removeProfile(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog
      v-model="dialogVisible"
      :title="editingId ? '编辑AI提供商' : '新增AI提供商'"
      width="600px"
      align-center
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="130px"
        label-position="right"
      >
        <el-form-item label="配置名称" prop="name">
          <el-input
            v-model.trim="formData.name"
            placeholder="例如：cmss/zhanlu"
            maxlength="64"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="API提供商" prop="provider">
          <el-select v-model="formData.provider" class="full-width">
            <el-option
              v-for="option in providerOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="baseUrlLabel" prop="baseUrl">
          <el-input
            v-model.trim="formData.baseUrl"
            :placeholder="baseUrlPlaceholder"
            clearable
          />
          <div class="field-tip">{{ baseUrlTip }}</div>
        </el-form-item>
        <el-form-item label="API密钥" prop="apiKey">
          <el-input
            v-model="formData.apiKey"
            type="password"
            show-password
            autocomplete="new-password"
            :placeholder="apiKeyRequired ? '请输入API密钥' : '本地无认证服务可留空'"
          />
        </el-form-item>
        <el-form-item label="模型" prop="model">
          <el-input
            v-model.trim="formData.model"
            placeholder="请输入上游模型名称，例如：moma/glm-5.3"
            maxlength="200"
          />
        </el-form-item>
        <el-form-item label="推理强度">
          <el-select v-model="formData.reasoningEffort" class="full-width">
            <el-option
              v-for="option in reasoningEffortOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
          <div class="field-tip">{{ reasoningEffortTip }}</div>
        </el-form-item>
        <el-form-item label="上下文窗口">
          <el-input-number
            v-model="formData.contextWindow"
            class="full-width"
            :min="1"
            :step="1024"
            :precision="0"
            controls-position="right"
            placeholder="例如：131072"
          />
          <div class="field-tip">
            填写模型实际支持的最大 Token 数；留空时聊天工具栏显示“未知”
          </div>
        </el-form-item>
        <el-form-item label="支持图片分析">
          <el-switch v-model="formData.supportsVision" />
          <span class="switch-tip">开启后，该模型允许在AI智能体中接收图片</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Delete, Edit, Plus } from '@element-plus/icons-vue'
import { useAiProviderStore, PROVIDER_OPTIONS } from '@/store/modules/aiProvider'
import { useUserStore } from '@/store/modules/user'

const REASONING_EFFORT_OPTIONS = [
  { label: '默认（不发送）', value: '' },
  { label: '低', value: 'low' },
  { label: '中', value: 'medium' },
  { label: '高', value: 'high' }
]

function emptyForm() {
  return {
    name: '',
    provider: 'openai_compatible',
    baseUrl: '',
    apiKey: '',
    model: '',
    reasoningEffort: '',
    contextWindow: null,
    supportsVision: false
  }
}

export default {
  name: 'AiAgentSettings',
  setup() {
    const providerStore = useAiProviderStore()
    const userStore = useUserStore()
    return { providerStore, userStore }
  },
  data() {
    return {
      Plus: markRaw(Plus),
      Edit: markRaw(Edit),
      Delete: markRaw(Delete),
      providerOptions: PROVIDER_OPTIONS,
      reasoningEffortOptions: REASONING_EFFORT_OPTIONS,
      dialogVisible: false,
      editingId: null,
      submitting: false,
      formData: emptyForm(),
      formRules: {
        name: [
          { required: true, message: '请输入配置名称', trigger: 'blur' }
        ],
        provider: [
          { required: true, message: '请选择API提供商', trigger: 'change' }
        ],
        baseUrl: [
          { validator: this.validateBaseUrl, trigger: 'blur' }
        ],
        apiKey: [
          { validator: this.validateApiKey, trigger: 'blur' }
        ],
        model: [
          { required: true, message: '请输入模型名称', trigger: 'blur' }
        ]
      }
    }
  },
  computed: {
    baseUrlLabel() {
      return this.formData.provider === 'anthropic'
        ? 'Anthropic基础URL'
        : 'OpenAI基础URL'
    },
    baseUrlPlaceholder() {
      if (this.formData.provider === 'openai_compatible') {
        return '例如：http://127.0.0.1:15721/v1'
      }
      return '留空使用服务商默认地址'
    },
    baseUrlTip() {
      if (this.formData.provider === 'openai_compatible') {
        return '兼容服务必填，地址应包含服务商要求的API路径前缀'
      }
      return '使用私有网关或代理服务时填写'
    },
    reasoningEffortTip() {
      if (!this.formData.reasoningEffort) {
        return '不发送推理参数，由模型服务使用默认行为'
      }
      return this.formData.provider === 'anthropic'
        ? '映射为思考预算：低 1024 / 中 2048 / 高 4096 tokens，需模型支持扩展思考'
        : '发送 reasoning_effort 参数，需当前模型服务支持该参数'
    },
    apiKeyRequired() {
      return ['openai', 'anthropic'].includes(this.formData.provider)
    }
  },
  methods: {
    reasoningEffortLabel(value) {
      if (!value) return '默认'
      return this.reasoningEffortOptions.find(
        item => item.value === value
      )?.label || value
    },
    providerLabel(provider) {
      return this.providerOptions.find(item => item.value === provider)?.label || provider
    },
    validateBaseUrl(rule, value, callback) {
      const normalized = (value || '').trim()
      if (!normalized) {
        if (this.formData.provider === 'openai_compatible') {
          callback(new Error('OpenAI Compatible服务必须填写基础URL'))
        } else {
          callback()
        }
        return
      }
      try {
        const url = new URL(normalized)
        if (!['http:', 'https:'].includes(url.protocol)) {
          callback(new Error('基础URL仅支持HTTP或HTTPS协议'))
          return
        }
        if (url.username || url.password) {
          callback(new Error('基础URL不能包含用户名或密码'))
          return
        }
        callback()
      } catch {
        callback(new Error('请输入合法的基础URL'))
      }
    },
    validateApiKey(rule, value, callback) {
      if (this.apiKeyRequired && !value) {
        callback(new Error('该API提供商必须填写API密钥'))
      } else {
        callback()
      }
    },
    openAddDialog() {
      this.editingId = null
      this.formData = emptyForm()
      this.dialogVisible = true
    },
    openEditDialog(profile) {
      this.editingId = profile.id
      this.formData = {
        name: profile.name,
        provider: profile.provider,
        baseUrl: profile.baseUrl || '',
        apiKey: profile.apiKey || '',
        model: profile.model,
        reasoningEffort: profile.reasoningEffort || '',
        contextWindow: profile.contextWindow || null,
        supportsVision: !!profile.supportsVision
      }
      this.dialogVisible = true
    },
    resetForm() {
      this.editingId = null
      this.formData = emptyForm()
      this.$refs.formRef?.resetFields()
    },
    async submitForm() {
      try {
        await this.$refs.formRef.validate()
      } catch {
        return
      }
      this.submitting = true
      try {
        const payload = { ...this.formData }
        if (this.editingId) {
          this.providerStore.updateProfile(this.editingId, payload)
        } else {
          this.providerStore.addProfile(payload)
        }
        this.$message.success('AI提供商配置已保存')
        this.dialogVisible = false
      } catch (error) {
        this.$message.error(error.message || '保存配置失败')
      } finally {
        this.submitting = false
      }
    },
    async removeProfile(profile) {
      try {
        await this.$confirm(
          `确定删除配置“${profile.name}”吗？删除后无法再选择该模型。`,
          '删除AI提供商',
          { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
        )
      } catch {
        return
      }
      try {
        this.providerStore.removeProfile(profile.id)
        this.$message.success('配置已删除')
      } catch (error) {
        this.$message.error(error.message || '删除配置失败')
      }
    }
  }
}
</script>

<style scoped>
.ai-agent-settings-container {
  padding: 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.header h2 {
  margin: 0;
}

.page-description {
  margin: 8px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.storage-notice {
  margin-bottom: 16px;
}

.storage-notice :deep(.el-alert__description) {
  line-height: 1.6;
}

.provider-card {
  margin-bottom: 20px;
}

.full-width {
  width: 100%;
}

.field-tip,
.switch-tip {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.5;
}

.field-tip {
  margin-top: 4px;
}

.switch-tip {
  margin-left: 12px;
}

@media (max-width: 768px) {
  .ai-agent-settings-container {
    padding: 12px;
  }

  .header {
    align-items: flex-start;
  }
}
</style>
