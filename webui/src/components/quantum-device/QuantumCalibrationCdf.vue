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
  <section class="cdf-section">
    <h3>累积分布</h3>
    <div class="cdf-card">
      <h4>T1 / T2E / T2* CDF</h4>
      <sized-chart v-if="timeSeries.length" :option="timeChartOption" />
      <el-empty v-else description="暂无弛豫时间分布数据" :image-size="70" />
    </div>
    <div class="cdf-card">
      <h4>Gate &amp; readout error CDF</h4>
      <sized-chart v-if="errorSeries.length" :option="errorChartOption" />
      <el-empty v-else description="暂无门与读取错误分布数据" :image-size="70" />
    </div>
  </section>
</template>

<script>
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import {
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent
} from 'echarts/components'
import SizedChart from '@/components/SizedChart/index.vue'

use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent
])

const TIME_COLORS = ['#2a9d8f', '#3478b9', '#8b46b8']
const ERROR_COLORS = ['#c58b2a', '#b13b4b', '#2b9db4', '#7e57c2']

export default {
  name: 'QuantumCalibrationCdf',
  components: { SizedChart },
  props: {
    qubits: {
      type: Array,
      default: () => []
    },
    couplers: {
      type: Array,
      default: () => []
    }
  },
  computed: {
    timeSeries() {
      return [
        this.buildSeries('T1', this.qubits, ['t1'], TIME_COLORS[0]),
        this.buildSeries('T2E', this.qubits, ['t2', 't2_echo', 't2e'], TIME_COLORS[1]),
        this.buildSeries('T2*', this.qubits, ['t2_star', 't2star'], TIME_COLORS[2])
      ].filter(Boolean)
    },
    errorSeries() {
      return [
        this.buildErrorSeries('F_SQ', this.qubits, ['xeb_fidelity'], ERROR_COLORS[0]),
        this.buildErrorSeries('F_CZ', this.couplers, ['cz_fidelity'], ERROR_COLORS[1]),
        this.buildErrorSeries('F₀₀', this.qubits, ['readout_fidelity_0'], ERROR_COLORS[2]),
        this.buildErrorSeries('F₁₁', this.qubits, ['readout_fidelity_1'], ERROR_COLORS[3])
      ].filter(Boolean)
    },
    timeChartOption() {
      return this.buildChartOption(this.timeSeries, 'Time (μs)')
    },
    errorChartOption() {
      return this.buildChartOption(this.errorSeries, 'Error (%)')
    }
  },
  methods: {
    toNumber(value) {
      if (value === null || value === undefined || value === '') return null
      const number = Number(value)
      return Number.isFinite(number) ? number : null
    },
    getValues(items, fields) {
      return items.map(item => {
        for (const field of fields) {
          const value = this.toNumber(item[field])
          if (value !== null) return value
        }
        return null
      }).filter(value => value !== null)
    },
    buildSeries(name, items, fields, color, transform = value => value) {
      const values = this.getValues(items, fields)
        .map(transform)
        .filter(value => value !== null && value > 0)
        .sort((a, b) => a - b)
      if (!values.length) return null
      const data = values.map((value, index) => [value, (index + 1) / values.length])
      const middle = Math.floor(values.length / 2)
      const median = values.length % 2
        ? values[middle]
        : (values[middle - 1] + values[middle]) / 2
      return { name, color, data, median }
    },
    buildErrorSeries(name, items, fields, color) {
      return this.buildSeries(name, items, fields, color, value => {
        const error = (1 - value) * 100
        return Number.isFinite(error) && error > 0 ? error : null
      })
    },
    formatAxisValue(value) {
      const number = this.toNumber(value)
      if (number === null) return '-'
      if (number >= 100) return number.toFixed(0)
      if (number >= 1) return number.toFixed(2)
      return Number(number.toPrecision(3)).toString()
    },
    buildChartOption(series, xAxisName) {
      return {
        animation: false,
        color: series.map(item => item.color),
        grid: { top: 24, right: 28, bottom: 82, left: 58 },
        legend: { bottom: 6, icon: 'circle', itemWidth: 8, itemHeight: 8 },
        tooltip: {
          trigger: 'axis',
          formatter: params => {
            if (!params.length) return ''
            const lines = [`${xAxisName}: ${this.formatAxisValue(params[0].value[0])}`]
            params.forEach(item => {
              lines.push(`${item.marker}${item.seriesName}: ${Number(item.value[1]).toFixed(3)}`)
            })
            return lines.join('<br>')
          }
        },
        xAxis: {
          type: 'log',
          name: xAxisName,
          nameLocation: 'middle',
          nameGap: 34,
          axisLabel: { formatter: value => this.formatAxisValue(value) },
          splitLine: { show: true, lineStyle: { type: 'dashed', opacity: 0.35 }}
        },
        yAxis: {
          type: 'value',
          min: 0,
          max: 1,
          interval: 0.25,
          axisLabel: { formatter: value => Number(value).toFixed(2).replace(/0$/, '') },
          splitLine: { lineStyle: { type: 'dashed', opacity: 0.45 }}
        },
        series: series.map(item => ({
          name: item.name,
          type: 'line',
          step: 'end',
          showSymbol: false,
          data: item.data,
          lineStyle: { width: 2, color: item.color },
          itemStyle: { color: item.color },
          markLine: {
            silent: true,
            symbol: 'none',
            label: { show: false },
            lineStyle: { color: item.color, opacity: 0.28, width: 1 },
            data: [{ xAxis: item.median }]
          }
        }))
      }
    }
  }
}
</script>

<style lang="scss" scoped>
.cdf-section {
  margin-top: 24px;

  > h3 {
    margin: 0 0 16px;
    font-size: 17px;
    font-weight: 600;
  }
}

.cdf-card {
  height: 350px;
  margin-bottom: 20px;
  padding: 18px 20px 12px;
  box-sizing: border-box;
  border: 1px solid var(--el-border-color-extra-light);
  border-radius: 10px;
  background: var(--el-bg-color);

  h4 {
    height: 24px;
    margin: 0;
    color: var(--el-text-color-primary);
    font-size: 14px;
    font-weight: 500;
  }

  :deep(.sized-chart-host) {
    height: 290px;
  }

  :deep(.el-empty) {
    height: 285px;
    padding: 24px 0;
  }
}
</style>
