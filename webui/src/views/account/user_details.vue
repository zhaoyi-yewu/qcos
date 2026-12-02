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
  <div v-loading="loading" class="user-detail-container">
    <div class="header">
      <h2>用户详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ userDetails.user_name || '未命名' }}</h2>
        <el-button
          type="primary"
          size="small"
          :icon="Edit"
          @click="openUpdateDialog"
        >
          更新信息
        </el-button>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="用户ID">
          {{ userDetails.id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="用户名">
          {{ userDetails.user_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="所属项目ID">
          {{ userDetails.project_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="角色">
          <div class="description-content">
            {{ formatRoles(userDetails.roles) }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="启用">
          {{ formatBool(userDetails.is_enabled) }}
        </el-descriptions-item>
        <el-descriptions-item label="锁定">
          {{ formatBool(userDetails.is_locked) }}
        </el-descriptions-item>
        <el-descriptions-item label="密码到期天数">
          {{ userDetails.password_expiry_days ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="最后登录">
          {{ userDetails.last_login || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="密码修改时间">
          {{ userDetails.password_changed_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="锁定截止时间">
          {{ userDetails.locked_until || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ userDetails.created_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="更新时间">
          {{ userDetails.updated_at || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="描述" :span="2">
          <div class="description-content">
            {{ userDetails.description || '未填写' }}
          </div>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-dialog
      v-model="showUpdateDialog"
      title="更新用户"
      width="600px"
      align-center
      draggable
      @close="resetUpdateForm"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
        label-position="right"
      >
        <el-form-item label="用户名">
          <el-input
            :model-value="formData.user_name"
            disabled
          />
        </el-form-item>

        <el-form-item label="所属项目ID">
          <el-input
            :model-value="formData.project_id"
            disabled
          />
        </el-form-item>

        <el-form-item label="新密码" prop="new_password">
          <el-input
            v-model="formData.new_password"
            type="password"
            show-password
            placeholder="留空则不修改密码"
            maxlength="128"
          />
        </el-form-item>

        <el-form-item label="确认新密码" prop="confirm_password">
          <el-input
            v-model="formData.confirm_password"
            type="password"
            show-password
            placeholder="请再次输入新密码"
            maxlength="128"
          />
        </el-form-item>

        <el-form-item label="角色" prop="roles">
          <el-select
            v-model="formData.roles"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="请选择或输入角色名称"
            style="width: 100%"
            :loading="roleLoading"
          >
            <el-option
              v-for="role in roleOptions"
              :key="role.id"
              :label="role.role_name"
              :value="role.role_name"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="密码到期天数" prop="password_expiry_days">
          <el-input-number
            v-model="formData.password_expiry_days"
            :min="0"
            :step="1"
            controls-position="right"
            placeholder="0 表示不限制"
          />
        </el-form-item>

        <el-form-item label="是否启用" prop="is_enabled">
          <el-switch v-model="formData.is_enabled" />
        </el-form-item>

        <el-form-item label="是否锁定" prop="is_locked">
          <el-switch v-model="formData.is_locked" />
        </el-form-item>

        <el-form-item label="描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入用户描述（可选）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showUpdateDialog = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitUpdateForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { markRaw } from 'vue'
import { Edit } from '@element-plus/icons-vue'
import { getUser, updateUser, getRoles, changePassword } from '@/api/account'

export default {
  name: 'UserDetails',
  data() {
    return {
      loading: false,
      userId: this.$route.params.userId,
      userDetails: {
        id: '',
        project_id: '',
        user_name: '',
        roles: null,
        is_enabled: false,
        is_locked: false,
        password_expiry_days: null,
        last_login: null,
        password_changed_at: '',
        locked_until: null,
        description: '',
        created_at: '',
        updated_at: ''
      },
      // update dialog state
      Edit: markRaw(Edit),
      showUpdateDialog: false,
      submitting: false,
      roleLoading: false,
      roleOptions: [],
      formData: {
        user_name: '',
        project_id: '',
        new_password: '',
        confirm_password: '',
        roles: [],
        password_expiry_days: null,
        is_enabled: true,
        is_locked: false,
        description: ''
      },
      formRules: {
        new_password: [
          { validator: (rule, value, callback) => {
            if (value === '' || value === null || value === undefined) {
              callback()
            } else if (value.length > 128) {
              callback(new Error('密码长度不能超过 128 个字符'))
            } else {
              callback()
            }
          }, trigger: 'blur' }
        ],
        confirm_password: [
          { validator: (rule, value, callback) => {
            const newPwd = this.formData.new_password
            if (!newPwd) {
              callback()
            } else if (value !== newPwd) {
              callback(new Error('两次输入的密码不一致'))
            } else {
              callback()
            }
          }, trigger: 'blur' }
        ]
      }
    }
  },
  watch: {
    '$route.params.userId'(newVal) {
      if (newVal !== this.userId) {
        this.userId = newVal
        this.queryData()
      }
    }
  },
  created() {
    this.queryData()
  },
  methods: {
    formatRoles(roles) {
      if (!roles) return '-'
      if (Array.isArray(roles)) {
        return roles.join(', ') || '-'
      }
      if (typeof roles === 'object') {
        return Object.keys(roles).join(', ') || '-'
      }
      return String(roles)
    },

    formatBool(val) {
      if (val === true) return '是'
      if (val === false) return '否'
      return '-'
    },

    async queryData() {
      this.loading = true
      try {
        await this.fetchUserDetails()
      } finally {
        this.loading = false
      }
    },

    async fetchUserDetails() {
      try {
        const response = await getUser(this.userId)
        if (!response.error) {
          this.userDetails = response.result
        } else {
          this.$message.error(`获取用户详情失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('获取用户详情失败:', error)
        this.$message.error('获取用户详情失败，请检查网络连接')
      }
    },

    // normalize roles value to an array for multi-select binding
    normalizeRoles(roles) {
      if (!roles) return []
      if (Array.isArray(roles)) return [...roles]
      if (typeof roles === 'object') return Object.keys(roles)
      return [String(roles)]
    },

    // fetch role options for the select dropdown
    async fetchRoleOptions() {
      this.roleLoading = true
      try {
        const response = await getRoles()
        if (!response.error) {
          const roles = response.result
          this.roleOptions = []
          for (const roleId in roles) {
            this.roleOptions.push(roles[roleId])
          }
        }
      } catch (error) {
        console.error('获取角色列表失败:', error)
      } finally {
        this.roleLoading = false
      }
    },

    // open the update dialog with current user details pre-filled
    openUpdateDialog() {
      const d = this.userDetails
      this.formData = {
        user_name: d.user_name || '',
        project_id: d.project_id || '',
        new_password: '',
        confirm_password: '',
        roles: this.normalizeRoles(d.roles),
        password_expiry_days: d.password_expiry_days ?? null,
        is_enabled: !!d.is_enabled,
        is_locked: !!d.is_locked,
        description: d.description || ''
      }
      if (this.roleOptions.length === 0) {
        this.fetchRoleOptions()
      }
      this.showUpdateDialog = true
    },

    // reset update form when dialog closes
    resetUpdateForm() {
      this.formData = {
        user_name: '',
        project_id: '',
        new_password: '',
        confirm_password: '',
        roles: [],
        password_expiry_days: null,
        is_enabled: true,
        is_locked: false,
        description: ''
      }
      if (this.$refs.formRef) {
        this.$refs.formRef.resetFields()
      }
    },

    // submit update user request
    async submitUpdateForm() {
      try {
        await this.$refs.formRef.validate()
      } catch {
        return
      }

      this.submitting = true
      try {
        const payload = {
          user_id: this.userId,
          roles: this.formData.roles,
          is_enabled: this.formData.is_enabled,
          is_locked: this.formData.is_locked
        }
        if (this.formData.password_expiry_days !== null) {
          payload.password_expiry_days = this.formData.password_expiry_days
        }
        if (this.formData.description) {
          payload.description = this.formData.description
        }
        const response = await updateUser(payload)

        // change password separately when new_password is filled
        if (!response.error && this.formData.new_password) {
          const pwdResp = await changePassword({
            user_id: this.userId,
            new_password: this.formData.new_password
          })
          if (pwdResp.error) {
            this.$message.warning(`用户信息已更新，但修改密码失败：${pwdResp.message || '未知错误'}`)
            this.showUpdateDialog = false
            await this.queryData()
            this.submitting = false
            return
          }
        }

        if (!response.error) {
          this.$message.success('用户更新成功')
          this.showUpdateDialog = false
          await this.queryData()
        } else {
          this.$message.error(`更新用户失败：${response.message || '未知错误'}`)
        }
      } catch (error) {
        console.error('更新用户失败:', error)
        this.$message.error('更新用户失败，请检查网络连接')
      } finally {
        this.submitting = false
      }
    }
  }
}
</script>

<style scoped>
.user-detail-container {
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
