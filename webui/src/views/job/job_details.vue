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
  <div class="job-detail-container">
    <div class="header">
      <h2>作业详情</h2>
    </div>

    <el-card class="detail-card">
      <div class="detail-header">
        <h2>{{ taskDetail.job_name || '未命名' }}</h2>
        <el-tag
          :type="getJobStatusTag(taskDetail.job_status)"
          class="status-tag"
        >
          {{ getJobStatus(taskDetail.job_status) }}
        </el-tag>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item
          v-for="item in [...leftItems, ...rightItems]"
          :key="item.label"
          :label="item.label"
        >
          <pre class="detail-pre">{{ item.value }}</pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card class="source-section-card">
      <template #header>
        <div class="content-card-header">
          <span>作业内容 (代码类型: {{ taskDetail.code_type }})</span>
          <el-dropdown
            split-button
            type="primary"
            size="small"
            @click="exportContent('json')"
            @command="exportContent"
          >
            导出到 JSON
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="json">导出到 JSON</el-dropdown-item>
                <el-dropdown-item command="yaml">导出到 YAML</el-dropdown-item>
                <el-dropdown-item command="csv">导出到 CSV</el-dropdown-item>
                <el-dropdown-item command="txt">导出到 TXT</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </template>
      <el-tabs v-model="activeContentTab" class="content-tabs">
        <el-tab-pane label="输入" name="input">
          <template
            v-for="(item, index) in sourceCodeList"
            :key="'source-' + index"
          >
            <el-card class="source-code-card" shadow="hover">
              <template #header>
                <div class="card-collapse-header" @click="toggleSource(index)">
                  <span class="source-code-card-header">{{ item.name }}</span>
                  <el-icon class="collapse-icon">
                    <ArrowDown v-if="isSourceCollapsed(index)" />
                    <ArrowUp v-else />
                  </el-icon>
                </div>
              </template>
              <div v-show="!isSourceCollapsed(index)" class="source-code-body">
                <!-- Read-only Monaco viewer, the same MonacoEditor
                     component used by qasm.vue / qubo.vue. Monaco renders
                     tokenized code itself, so this page uses no v-html. -->
                <monaco-editor
                  :value="item.code"
                  :language="item.language"
                  :theme="item.language === 'json' ? 'vs' : 'qasm-light'"
                  :options="sourceEditorOptions"
                  :model-path="'job-' + jobId + '-source-' + index"
                  :show-status-bar="false"
                />
              </div>
            </el-card>
          </template>
        </el-tab-pane>
        <el-tab-pane label="输出" name="output">
          <template
            v-for="(item, index) in getJobResultsContent(taskDetail.results, taskDetail.code_type)"
            :key="'results-' + index"
          >
            <el-card class="result-card" shadow="hover">
              <template #header>
                <div class="card-collapse-header" @click="toggleResult(index)">
                  <span class="source-code-card-header">结果[{{ index }}]</span>
                  <el-icon class="collapse-icon">
                    <ArrowDown v-if="isResultCollapsed(index)" />
                    <ArrowUp v-else />
                  </el-icon>
                </div>
              </template>
              <div v-show="!isResultCollapsed(index)" class="result-body">
                <template v-if="'error' in item">
                  错误码: {{ item['error']['code'] }}
                  <br>
                  错误信息: {{ item['error']['message'] }}
                </template>
                <template v-else>
                  量子比特数: {{ item['num_qubits'] || 'N/A' }} <br>
                  性能分析(profiling): <br>
                  <pre>{{ item['profiling'] }}</pre>
                  <br>
                  结果: <br>
                  <pre>{{ item['result'] }}</pre>
                </template>
              </div>
            </el-card>
          </template>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script>
import { queryJobDetails } from '@/api/job'
import {
  convertDate,
  exportJobDetail,
  getCircuitAggregation,
  getJobSourceList,
  getJobStatus,
  getJobStatusTag,
  getJobResultsContent
} from '@/common/library'
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'
import MonacoEditor from '@/components/MonacoEditor/index.vue'
// editor.api keeps the bundle lean and does NOT include language
// contributions; pull the JSON contribution so qubo/json sources get
// highlighted too. The QASM monarch tokenizer and its themes are
// registered by the MonacoEditor component itself on import.
import 'monaco-editor/esm/vs/language/json/monaco.contribution'

export default {
  name: 'TaskDetail',
  components: {
    MonacoEditor,
    ArrowUp,
    ArrowDown
  },
  data() {
    return {
      jobId: this.$route.params.jobId,
      taskDetail: {
        job_id: '',
        job_status: '',
        source_code: '',
        code_type: '',
        backend: '',
        driver_options: '',
        transpiler: '',
        transpiler_options: '',
        circuit_aggregation: '',
        job_priority: '',
        description: '',
        shots: '',
        dry_run: '',
        results: '',
        profiling: '',
        num_qubits: '',
        progress: 0,
        creation_date: '',
        end_date: ''
      },
      leftItems: [],
      rightItems: [],
      // active tab of the job content card: input (source code) / output (results)
      activeContentTab: 'input',
      // collapse state for source code / result cards (expanded by default)
      collapsedSource: {},
      collapsedResult: {}
    }
  },
  computed: {
    sourceCodeList() {
      return getJobSourceList(this.taskDetail.source_code, this.taskDetail.code_type)
        .map(item => ({ ...item, language: this.getLanguage(this.taskDetail.code_type) }))
    },
    // Read-only options for the source-code Monaco viewers, merged over
    // the MonacoEditor component's defaults. alwaysConsumeMouseWheel:
    // false lets the page keep scrolling once the viewer viewport
    // reaches its end.
    sourceEditorOptions() {
      return {
        readOnly: true,
        scrollbar: { alwaysConsumeMouseWheel: false }
      }
    }
  },
  watch: {
    '$route.params.jobId'(newVal) {
      if (newVal !== this.jobId) {
        this.jobId = newVal
        this.fetchTaskDetails()
      }
    }
  },
  created() {
    this.fetchTaskDetails()
  },
  mounted() {
    this.formatTaskItems()
  },
  methods: {
    getJobStatus,
    getJobStatusTag,
    getJobResultsContent,

    fetchTaskDetails() {
      // Fetch task details from the API
      queryJobDetails(this.jobId)
        .then(response => {
          if (!response.error) {
            this.taskDetail = response.result
            this.formatTaskItems()
          }
        })
        .catch(error => {
          console.error('获取任务详情失败:', error)
          this.$message.error(`获取任务详情失败：${error || '未知错误'}`)
        })
    },
    formatTaskItems() {
      // Pair fields into rows: el-descriptions with :column="2" renders
      // items sequentially, so adjacent items appear on the same row.
      this.leftItems = [
        { label: '作业ID', value: this.taskDetail.job_id, color: '#409EFF' },
        {
          label: '更新时间',
          value: convertDate(this.taskDetail.updated_at),
          color: '#409EFF'
        },
        {
          label: '提交时间',
          value: convertDate(this.taskDetail.created_at),
          color: '#409EFF'
        },
        {
          label: '完成时间',
          value: convertDate(this.taskDetail.ended_at),
          color: '#67C23A'
        },
        {
          label: '作业描述',
          value: this.taskDetail.description || '未填写',
          color: '#409EFF'
        },
        {
          label: '作业状态',
          value: getJobStatus(this.taskDetail.job_status),
          color: '#67C23A'
        },
        {
          label: '代码参数',
          value: this.taskDetail.params && Object.keys(this.taskDetail.params).length
            ? JSON.stringify(this.taskDetail.params, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        {
          label: '作业自定义选项',
          value: this.taskDetail.options && Object.keys(this.taskDetail.options).length
            ? JSON.stringify(this.taskDetail.options, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        {
          label: '转译器',
          value: this.taskDetail.transpiler || '无',
          color: '#409EFF'
        },
        {
          label: '转译器自定义选项',
          value: this.taskDetail.transpiler_options && Object.keys(this.taskDetail.transpiler_options).length
            ? JSON.stringify(this.taskDetail.transpiler_options, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        { label: '后端设备', value: this.taskDetail.backend, color: '#409EFF' },
        {
          label: '后端驱动自定义选项',
          value: this.taskDetail.driver_options && Object.keys(this.taskDetail.driver_options).length
            ? JSON.stringify(this.taskDetail.driver_options, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        {
          label: '错误缓解自定义选项',
          value: this.taskDetail.qem_options && Object.keys(this.taskDetail.qem_options).length
            ? JSON.stringify(this.taskDetail.qem_options, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        {
          label: '错误纠正自定义选项',
          value: this.taskDetail.qec_options && Object.keys(this.taskDetail.qec_options).length
            ? JSON.stringify(this.taskDetail.qec_options, null, 2)
            : '未指定',
          color: '#409EFF'
        },
        {
          label: '测量次数(shots)',
          value: this.taskDetail.shots,
          color: '#67C23A'
        },
        {
          label: '优先级',
          value: this.taskDetail.job_priority,
          color: '#67C23A'
        },
        {
          label: '运行模式',
          value: this.taskDetail.dry_run ? '模拟运行(dry-run)' : '真实运行',
          color: '#67C23A'
        },
        {
          label: '线路聚合',
          value: getCircuitAggregation(this.taskDetail.circuit_aggregation),
          color: '#67C23A'
        }
      ]
      this.rightItems = []
    },
    isSequenceTask() {
      return this.taskDetail.task_type === 'sequence_task'
    },

    // Map job code_type to a language id for display purposes.
    getLanguage(codeType) {
      if (['qasm', 'qasm2', 'qasm3'].includes(codeType)) {
        return 'qasm'
      }
      if (codeType === 'json' || codeType === 'qubo') {
        return 'json'
      }
      return 'qasm'
    },

    // Source code is rendered by the read-only MonacoEditor viewer (see
    // template); no v-html is used anywhere on this page.

    // Collapse toggles for source code and result cards (expanded by default)
    isSourceCollapsed(index) {
      return !!this.collapsedSource[index]
    },
    toggleSource(index) {
      this.collapsedSource[index] = !this.collapsedSource[index]
    },
    isResultCollapsed(index) {
      return !!this.collapsedResult[index]
    },
    toggleResult(index) {
      this.collapsedResult[index] = !this.collapsedResult[index]
    },

    // Export the job detail (input source code + output results) to a
    // local file. The split-button main action exports JSON by default;
    // the dropdown also offers YAML, CSV and TXT. The heavy lifting is
    // shared with the job list page via exportJobDetail in the library.
    exportContent(format) {
      const formatLabels = { json: 'JSON', yaml: 'YAML', csv: 'CSV', txt: 'TXT' }
      exportJobDetail(this.taskDetail, format)
      this.$message.success(`已导出到 ${formatLabels[format] || format.toUpperCase()}`)
    }
  }
}
</script>

<style scoped>
.job-detail-container {
  padding: 20px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.detail-card,
.source-section-card {
  margin-bottom: 20px;
}

/* job content card header: title on the left, export actions on the right */
.content-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.status-tag {
  font-size: 14px;
  font-weight: bold;
}

.detail-pre {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-all;
  font-family: inherit;
  color: var(--el-text-color-regular);
}

:deep(.el-tag--red ) {
  color: red;
  background: lightyellow;
  font-weight: bold;
}

:deep(.el-tag--yellow ) {
  color: yellow;
  font-weight: bold;
}

:deep(.el-tag--orange ) {
  color: orange;
  font-weight: bold;
}

:deep(.el-tag--indigo ) {
  color: indigo;
  font-weight: bold;
}

:deep(.el-tag--green ) {
  color: green;
  font-weight: bold;
}

:deep(.el-tag--blue ) {
  color: blue;
  font-weight: bold;
}

:deep(.el-tag--grey ) {
  color: grey;
  font-weight: bold;
}

/* source code card */
.source-code-card {
  margin-bottom: 20px;
}
.source-code-card:last-child {
  margin-bottom: 0;
}
.card-collapse-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  user-select: none;
}
.source-code-card-header {
  font-weight: 600;
  color: var(--el-text-color-primary);
  font-size: 14px;
}
.collapse-icon {
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

:deep(.source-code-card .el-card__header) {
  padding: 8px 15px;
}
:deep(.source-code-card .el-card__body) {
  padding: 0;
}
/* fixed height so the monaco viewer can lay out; the viewer scrolls
   internally and releases the wheel to the page at the viewport end */
.source-code-body {
  height: 420px;
  border-top: 1px solid var(--el-border-color-lighter);
}

/* result card */
.result-card {
  margin-bottom: 20px;
}
.result-card:last-child {
  margin-bottom: 0;
}
:deep(.result-card .el-card__header) {
  padding: 8px 15px;
}
.result-body {
  padding: 12px 15px;
}
.result-body pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
}

@media (max-width: 768px) {
  .header,
  .detail-header {
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
