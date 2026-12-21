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
  <div class="alert-config-container">
    <div class="header">
      <h2>告警配置</h2>
    </div>
    <el-tabs v-model="activeTab" class="alert-config-tabs">
      <el-tab-pane label="告警规则" name="rules">
        <alert-rule-panel v-if="activeTab === 'rules'" />
      </el-tab-pane>
      <el-tab-pane label="告警目标" name="targets" lazy>
        <alert-target-panel v-if="activeTab === 'targets'" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script>
import AlertRulePanel from './components/AlertRulePanel.vue'
import AlertTargetPanel from './components/AlertTargetPanel.vue'

export default {
  name: 'AlertConfig',
  components: {
    AlertRulePanel,
    AlertTargetPanel
  },
  data() {
    return {
      activeTab: 'rules'
    }
  }
}
</script>

<style scoped>
.alert-config-container {
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color-page);
  padding: 20px;
  box-sizing: border-box;
}

.header {
  margin: 0;
}

.alert-config-tabs {
  margin-top: 8px;
}
</style>
