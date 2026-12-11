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
  <article
    class="quantum-device-card"
    :class="{
      'is-inactive': device.isMuted,
      'is-warning': ['calibrating', 'maintain'].includes(device.statusKey)
    }"
    :aria-label="`${device.displayName} 设备卡片`"
    @click="$emit('view-details', device)"
  >
    <div class="card-glow" />
    <div class="card-heading">
      <div class="device-identity">
        <h3 :title="device.displayName">{{ device.displayName }}</h3>
      </div>
      <div class="card-status-tags">
        <el-tag :type="device.enableTag" size="small" effect="light" round>
          {{ device.enableLabel }}
        </el-tag>
        <el-tag :type="device.statusTag" size="small" effect="light" round>
          {{ device.statusLabel }}
        </el-tag>
      </div>
    </div>

    <div class="device-meta">
      <div><span>厂商</span><strong>{{ device.vendor }}</strong></div>
    </div>

    <div class="card-content">
      <div class="device-metrics">
        <div class="qubit-count">
          <div><strong>{{ device.qubitCount }}</strong><span>qubit</span></div>
          <span>量子比特</span>
        </div>
        <div class="metric-grid">
          <div class="metric-item">
            <span>T1(Avg)</span>
            <strong>{{ device.t1Avg }}</strong>
          </div>
          <div class="metric-item">
            <span title="单比特门保真度（平均）">单比特保真度</span>
            <strong>{{ device.fidelity1qAvg }}</strong>
          </div>
          <div class="metric-item">
            <span>T2(Avg)</span>
            <strong>{{ device.t2Avg }}</strong>
          </div>
          <div class="metric-item">
            <span title="双比特门保真度（平均）">双比特保真度</span>
            <strong>{{ device.fidelity2qAvg }}</strong>
          </div>
        </div>
      </div>

      <quantum-device-illustration :tech-type="device.techType" :device-name="device.name" />
    </div>

    <div class="card-actions">
      <button class="details-button" type="button" @click.stop="$emit('view-details', device)">
        <el-icon><InfoFilled /></el-icon>
        量子硬件详情
      </button>
      <button
        v-if="showCompose"
        class="compose-button"
        type="button"
        @click.stop="$emit('compose', device)"
      >
        <el-icon><Grid /></el-icon>
        图形化编程
      </button>
    </div>
  </article>
</template>

<script>
import { Grid, InfoFilled } from '@element-plus/icons-vue'
import QuantumDeviceIllustration from './QuantumDeviceIllustration.vue'

export default {
  name: 'QuantumDeviceCard',
  components: { Grid, InfoFilled, QuantumDeviceIllustration },
  props: {
    device: {
      type: Object,
      required: true
    },
    // Whether the graphical composer button is shown; the parent hides it
    // for devices whose driver does not support quantum-circuit jobs
    showCompose: {
      type: Boolean,
      default: true
    }
  },
  emits: ['view-details', 'compose']
}
</script>

<style lang="scss" scoped>
.quantum-device-card {
  position: relative;
  display: flex;
  min-width: 0;
  min-height: 342px;
  padding: 22px 22px 18px;
  overflow: hidden;
  flex-direction: column;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 14px;
  background:
    radial-gradient(circle at 90% 15%, rgba(73, 190, 218, 0.17), transparent 34%),
    linear-gradient(145deg, var(--el-bg-color) 20%, rgba(237, 246, 255, 0.96) 72%, rgba(234, 252, 248, 0.92));
  box-shadow: 0 8px 26px rgba(40, 83, 135, 0.08);
  cursor: pointer;
  transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;

  &:hover,
  &:focus-visible {
    border-color: var(--el-color-primary-light-5);
    box-shadow: 0 16px 36px rgba(40, 83, 135, 0.16);
    outline: none;
    transform: translateY(-4px);
  }
}

.quantum-device-card.is-inactive {
  border-color: var(--el-border-color);
  background: var(--el-fill-color-light);
  box-shadow: none;

  &:hover,
  &:focus-visible {
    border-color: var(--el-border-color);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
    transform: none;
  }

  .device-identity,
  .device-meta,
  .card-content,
  .card-actions {
    filter: grayscale(1);
    opacity: 0.72;
  }

  .card-glow {
    background: rgba(144, 147, 153, 0.12);
  }

  .device-illustration {
    opacity: 0.45;
  }

  .details-button {
    background: var(--el-text-color-placeholder);
    box-shadow: none;
  }

  .compose-button {
    background: var(--el-text-color-placeholder);
    box-shadow: none;
  }
}

.quantum-device-card.is-warning {
  border-color: var(--el-color-warning-light-3);
  background:
    radial-gradient(circle at 90% 15%, rgba(230, 162, 60, 0.18), transparent 34%),
    linear-gradient(145deg, var(--el-bg-color) 20%, var(--el-color-warning-light-8) 72%, var(--el-color-warning-light-9));
  box-shadow: 0 8px 26px rgba(230, 162, 60, 0.12);

  &:hover,
  &:focus-visible {
    border-color: var(--el-color-warning);
    box-shadow: 0 16px 36px rgba(230, 162, 60, 0.18);
  }

  .card-glow {
    background: rgba(230, 162, 60, 0.16);
  }
}

:global(html.dark) .quantum-device-card.is-inactive {
  background: var(--el-fill-color-dark);
}

:global(html.dark) .quantum-device-card.is-warning {
  background:
    radial-gradient(circle at 90% 15%, rgba(230, 162, 60, 0.14), transparent 34%),
    linear-gradient(145deg, var(--el-bg-color) 20%, rgba(63, 50, 29, 0.96) 72%, rgba(54, 46, 31, 0.92));
}

.card-glow {
  position: absolute;
  top: -52px;
  right: -38px;
  width: 170px;
  height: 170px;
  border-radius: 50%;
  background: rgba(85, 199, 180, 0.12);
  filter: blur(10px);
  pointer-events: none;
}

.card-heading {
  position: relative;
  z-index: 3;
  display: flex;
  min-width: 0;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.card-status-tags {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 6px;
}

.device-identity {
  display: flex;
  min-width: 0;
  align-items: center;
  color: var(--el-text-color-primary);
  font-size: 17px;

  h3 {
    min-width: 0;
    margin: 0;
    overflow: hidden;
    font-size: 17px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.device-meta {
  position: relative;
  z-index: 3;
  display: flex;
  margin-top: 13px;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px 22px;
  color: var(--el-text-color-primary);
  font-size: 14px;

  > div {
    display: flex;
    gap: 12px;
  }

  span {
    color: var(--el-text-color-secondary);
  }

  strong {
    font-weight: 500;
  }
}

.card-content {
  position: relative;
  display: flex;
  min-height: 196px;
  flex: 1;
  align-items: flex-end;
}

.device-metrics {
  position: relative;
  z-index: 2;
  top: 6px;
  display: grid;
  width: 100%;
  padding-top: 8px;
  grid-template-columns: minmax(92px, 0.72fr) minmax(210px, 1.65fr);
  gap: 14px;
}

.qubit-count {
  display: flex;
  width: fit-content;
  padding-left: 2px;
  flex-direction: column;
  align-items: flex-end;
  justify-content: center;
  color: var(--el-text-color-secondary);
  font-size: 13px;

  > div {
    display: flex;
    align-items: baseline;
    gap: 5px;
  }

  strong {
    color: var(--el-text-color-primary);
    font-size: 38px;
    font-weight: 700;
    line-height: 1.1;
  }

  > div span {
    color: var(--el-text-color-primary);
    font-size: 14px;
  }
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 14px;
}

.metric-item {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;

  span {
    overflow: hidden;
    color: var(--el-text-color-secondary);
    font-size: 12px;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  strong {
    color: var(--el-text-color-primary);
    font-size: 16px;
    font-weight: 500;
  }
}

.device-illustration {
  position: absolute;
  z-index: 1;
  top: -30px;
  right: -8px;
  width: 150px;
  opacity: 0.9;
  pointer-events: none;
}

.card-actions {
  position: relative;
  z-index: 2;
  display: flex;
  margin-top: 20px;
  align-items: center;
  gap: 10px;
}

.compose-button {
  display: flex;
  min-height: 42px;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border: 0;
  border-radius: 6px;
  background: linear-gradient(100deg, #1f9e8e, #35bda8);
  box-shadow: 0 5px 14px rgba(31, 158, 142, 0.2);
  color: #fff;
  cursor: pointer;
  font-size: 14px;
  white-space: nowrap;
  transition: filter 0.2s ease;

  &:hover,
  &:focus-visible {
    filter: brightness(1.08);
    outline: none;
  }
}

.details-button {
  position: relative;
  display: flex;
  min-width: 0;
  min-height: 42px;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 0;
  border-radius: 6px;
  background: linear-gradient(100deg, #2458b8, #2878d4);
  box-shadow: 0 5px 14px rgba(37, 99, 190, 0.2);
  color: #fff;
  cursor: pointer;
  font-size: 14px;
  white-space: nowrap;
  transition: filter 0.2s ease;

  &:hover,
  &:focus-visible {
    filter: brightness(1.08);
    outline: none;
  }
}

:global(html.dark) .quantum-device-card {
  background:
    radial-gradient(circle at 90% 15%, rgba(73, 190, 218, 0.12), transparent 34%),
    linear-gradient(145deg, var(--el-bg-color) 20%, rgba(27, 46, 70, 0.96) 72%, rgba(24, 55, 57, 0.92));
}

@media (max-width: 560px) {
  .quantum-device-card {
    padding: 18px 16px 16px;
  }

  .device-metrics {
    grid-template-columns: 78px minmax(0, 1fr);
    gap: 10px;
  }

  .metric-grid {
    gap: 8px 10px;
  }

  .metric-item span {
    white-space: normal;
  }

  .device-illustration {
    top: -24px;
    right: -25px;
    width: 145px;
    opacity: 0.6;
  }
}
</style>
