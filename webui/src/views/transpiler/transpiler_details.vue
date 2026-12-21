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
  <div class="transpiler-detail-container">
    <div class="header">
      <h2>转译器详情</h2>
    </div>
    <el-card class="detail-card">
      <div class="detail-header">
        <h2>
          {{ transpilerDetails.name || '未命名' }}
          ({{ transpilerDetails.alias_name || '无别名' }})
        </h2>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="转译器名称">
          {{ transpilerDetails.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="别名">
          {{ transpilerDetails.alias_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="启用">
          {{ getEnable(transpilerDetails.enable) }}
        </el-descriptions-item>
        <el-descriptions-item label="支持的代码类型">
          {{ transpilerDetails.supported_code_types || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="转译器选项" :span="2">
          <pre class="detail-pre">{{ transpilerDetails.transpiler_options || '无' }}</pre>
        </el-descriptions-item>
        <el-descriptions-item label="转译器选项schema" :span="2">
          <pre class="detail-pre">{{ transpilerDetails.transpiler_options_schema || '无' }}</pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script>
import { getTranspiler } from '@/api/transpiler'
import { getEnable } from '@/common/library'

export default {
  name: 'TranspilerDetails',
  data() {
    return {
      transpilerName: this.$route.params.transpilerName,
      transpilerDetails: {
        name: '',
        alias_name: '',
        enable: '',
        supported_code_types: '',
        transpiler_options: '',
        transpiler_options_schema: ''
      }
    }
  },
  watch: {
    '$route.params.transpilerName'(newVal) {
      if (newVal !== this.transpilerName) {
        this.transpilerName = newVal
        this.fetchTranspilerDetails()
      }
    }
  },
  created() {
    this.fetchTranspilerDetails()
  },
  methods: {
    getEnable,
    fetchTranspilerDetails() {
      // Fetch transpiler details from the API
      getTranspiler(this.transpilerName)
        .then(response => {
          if (!response.error) {
            this.transpilerDetails = response.result
          }
        })
        .catch(error => {
          console.error('获取转译器详情失败:', error)
          this.$message.error(`获取转译器详情失败：${error || '未知错误'}`)
        })
    }
  }
}
</script>

<style scoped>
.transpiler-detail-container {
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

.detail-pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-all;
  overflow-wrap: anywhere;
}

@media (max-width: 768px) {
  .header,
  .detail-header {
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
