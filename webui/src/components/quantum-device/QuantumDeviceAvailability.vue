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
  <section class="availability-section">
    <el-table :data="metricRows" border empty-text="暂无设备可用率指标">
      <el-table-column prop="label" label="指标" min-width="200" />
      <el-table-column prop="value" label="当前数值" min-width="140">
        <template #default="{ row }">
          <strong :class="{ 'has-value': row.raw !== null }">{{ row.value }}</strong>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="指标说明" min-width="260" />
    </el-table>

    <div class="availability-chart-card">
      <h3>可用率与保真度</h3>
      <sized-chart v-if="hasData" :option="chartOption" />
      <el-empty v-else description="暂无可视化指标数据" :image-size="70" />
    </div>
  </section>
</template>

<script>
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import SizedChart from '@/components/SizedChart/index.vue'

use([CanvasRenderer, LineChart, GridComponent, LegendComponent, TooltipComponent])

const METRIC_DEFINITIONS = [
  {
    key: 'availability_hourly',
    label: '当前小时可用率',
    shortLabel: '当前小时',
    description: '当前小时内设备在线采样次数占总采样次数的比例',
    group: 'availability'
  },
  {
    key: 'availability_total',
    label: '历史累计可用率',
    shortLabel: '历史累计',
    description: '全部历史小时记录与当前小时实时采样合并计算的可用率',
    group: 'availability'
  },
  {
    key: 'avg_1q_fidelity',
    label: '平均单比特门保真度',
    shortLabel: '单比特门',
    description: '由比特校准数据计算的平均单比特门保真度',
    group: 'fidelity'
  },
  {
    key: 'avg_2q_fidelity',
    label: '平均双比特门保真度',
    shortLabel: '双比特门',
    description: '由耦合器校准数据计算的平均双比特门保真度',
    group: 'fidelity'
  }
]

export default {
  name: 'QuantumDeviceAvailability',
  components: { SizedChart },
  props: {
    metrics: {
      type: Object,
      default: () => ({})
    }
  },
  computed: {
    metricRows() {
      return METRIC_DEFINITIONS.map(definition => {
        const raw = this.toNumber(this.metrics[definition.key])
        return {
          ...definition,
          raw,
          value: raw === null ? '-' : this.formatPercent(raw)
        }
      })
    },
    hasData() {
      return this.metricRows.some(row => row.raw !== null)
    },
    chartOption() {
      const categories = METRIC_DEFINITIONS.map(item => item.shortLabel)
      const buildSeries = (name, group, color) => ({
        name,
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        connectNulls: false,
        data: this.metricRows.map(row => row.group === group && row.raw !== null
          ? Number((row.raw * 100).toFixed(5))
          : null),
        lineStyle: { width: 3, color },
        itemStyle: { color },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: `${color}35` },
              { offset: 1, color: `${color}08` }
            ]
          }
        }
      })
      return {
        animation: false,
        grid: { top: 58, right: 30, bottom: 48, left: 68 },
        legend: { top: 4, icon: 'circle', itemWidth: 9, itemHeight: 9 },
        tooltip: {
          trigger: 'axis',
          formatter: params => {
            const rows = params.filter(item => item.value !== null && item.value !== undefined)
            if (!rows.length) return ''
            return [rows[0].name, ...rows.map(item =>
              `${item.marker}${item.seriesName}: ${Number(item.value).toFixed(3)}%`
            )].join('<br>')
          }
        },
        xAxis: {
          type: 'category',
          data: categories,
          boundaryGap: true,
          axisTick: { show: false },
          axisLabel: { interval: 0 }
        },
        yAxis: {
          type: 'value',
          min: 0,
          max: 100,
          name: '百分比',
          axisLabel: { formatter: '{value}%' },
          splitLine: { lineStyle: { type: 'dashed', opacity: 0.45 }}
        },
        series: [
          buildSeries('可用率', 'availability', '#3478b9'),
          buildSeries('平均保真度', 'fidelity', '#2a9d8f')
        ]
      }
    }
  },
  methods: {
    toNumber(value) {
      if (value === null || value === undefined || value === '') return null
      const number = Number(value)
      return Number.isFinite(number) ? number : null
    },
    formatPercent(value) {
      return `${(value * 100).toFixed(3)}%`
    }
  }
}
</script>

<style lang="scss" scoped>
.availability-chart-card {
  height: 350px;
  margin-top: 24px;
  padding: 18px 20px 12px;
  box-sizing: border-box;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 10px;
  background: var(--el-bg-color);

  h3 {
    height: 24px;
    margin: 0;
    font-size: 16px;
    font-weight: 600;
  }

  :deep(.sized-chart-host) {
    height: 286px;
  }
}

.has-value {
  color: var(--el-color-primary);
}
</style>
