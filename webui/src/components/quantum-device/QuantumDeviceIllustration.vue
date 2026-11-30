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
  <svg
    class="device-illustration"
    viewBox="0 0 220 230"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    role="img"
    :aria-label="`${deviceName} ${illustrationLabel}示意图`"
  >
    <defs>
      <linearGradient :id="gradientId('metal')" x1="45" y1="25" x2="175" y2="195" gradientUnits="userSpaceOnUse">
        <stop stop-color="#7DD3FC" />
        <stop offset="0.48" stop-color="#3B82F6" />
        <stop offset="1" stop-color="#312E81" />
      </linearGradient>
      <linearGradient :id="gradientId('top')" x1="110" y1="20" x2="110" y2="90" gradientUnits="userSpaceOnUse">
        <stop stop-color="#BAE6FD" />
        <stop offset="0.45" stop-color="#3B82F6" />
        <stop offset="1" stop-color="#1E3A8A" />
      </linearGradient>
      <radialGradient :id="gradientId('glow')">
        <stop stop-color="#ECFEFF" />
        <stop offset="0.35" stop-color="#67E8F9" />
        <stop offset="0.72" stop-color="#8B5CF6" />
        <stop offset="1" stop-color="#4F46E5" stop-opacity="0" />
      </radialGradient>
      <filter :id="gradientId('shadow')" x="10" y="0" width="200" height="230" filterUnits="userSpaceOnUse">
        <feDropShadow dx="0" dy="7" stdDeviation="7" flood-color="#2453A6" flood-opacity="0.22" />
      </filter>
    </defs>

    <g v-if="normalizedTechType === 'superconducting'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <path d="M39 32C39 20 71 10 110 10C149 10 181 20 181 32V46C181 58 149 68 110 68C71 68 39 58 39 46V32Z" :fill="gradientUrl('top')" />
      <ellipse cx="110" cy="32" rx="71" ry="22" fill="#4F9BDD" />
      <ellipse cx="110" cy="27" rx="59" ry="15" fill="#2C568F" />
      <path d="M48 57H172L158 78H62L48 57Z" fill="#27468E" />
      <path d="M62 72H158V84C158 94 137 102 110 102C83 102 62 94 62 84V72Z" :fill="gradientUrl('metal')" />
      <ellipse cx="110" cy="73" rx="48" ry="12" fill="#4E97D3" />
      <path d="M74 97H146L137 113H83L74 97Z" fill="#244582" />
      <path d="M82 108H138V139C138 149 126 157 110 157C94 157 82 149 82 139V108Z" :fill="gradientUrl('metal')" />
      <ellipse cx="110" cy="110" rx="28" ry="8" fill="#5AA6DA" />
      <path d="M91 151H129L122 165H98L91 151Z" fill="#233F7C" />
      <path d="M98 161H122V181C122 188 117 193 110 193C103 193 98 188 98 181V161Z" :fill="gradientUrl('metal')" />
      <path d="M58 80V165M162 80V165M75 100V183M145 100V183" stroke="#6DA6D5" stroke-width="3" stroke-linecap="round" />
      <path d="M59 164L48 204M75 181L69 217M161 164L172 204M145 181L151 217" stroke="#7298C6" stroke-width="2" stroke-linecap="round" />
      <path d="M48 204L43 215M69 217L65 225M172 204L177 215M151 217L155 225" stroke="#A4C4DF" stroke-width="2" stroke-linecap="round" />
      <ellipse class="superconducting-core" cx="110" cy="132" rx="18" ry="38" :fill="gradientUrl('glow')" />
      <path d="M48 43V50M62 48V57M76 51V60M144 51V60M158 48V57M172 43V50" stroke="#8CD6ED" stroke-width="3" stroke-linecap="round" opacity="0.7" />
      <path d="M71 79V88M84 83V94M136 83V94M149 79V88" stroke="#8CD6ED" stroke-width="3" stroke-linecap="round" opacity="0.55" />
    </g>

    <g v-else-if="normalizedTechType === 'neutral_atom'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <path d="M43 165H177L191 194H29L43 165Z" :fill="gradientUrl('metal')" />
      <path d="M29 194H191V207H29V194Z" fill="#243B80" />
      <rect x="39" y="46" width="142" height="123" rx="25" fill="#172554" fill-opacity="0.82" stroke="#67E8F9" stroke-width="3" />
      <rect x="50" y="57" width="120" height="101" rx="18" fill="#0F2850" stroke="#38BDF8" stroke-opacity="0.55" />
      <path class="neutral-atom-lasers" d="M14 39L88 103M206 39L132 103M12 155L76 119M208 155L144 119" stroke="#F472B6" stroke-width="4" stroke-linecap="round" />
      <path d="M14 39L88 103M206 39L132 103" stroke="#FDE68A" stroke-width="1.5" stroke-linecap="round" />
      <circle cx="19" cy="39" r="11" :fill="gradientUrl('metal')" />
      <circle cx="201" cy="39" r="11" :fill="gradientUrl('metal')" />
      <circle cx="17" cy="155" r="10" :fill="gradientUrl('metal')" />
      <circle cx="203" cy="155" r="10" :fill="gradientUrl('metal')" />
      <g v-for="([x, y], index) in atomPositions" :key="index" class="atom-site">
        <circle class="atom-halo" :cx="x" :cy="y" r="14" :fill="gradientUrl('glow')" opacity="0.45" />
        <circle :cx="x" :cy="y" r="6" fill="#A5F3FC" stroke="#F0ABFC" stroke-width="2" />
      </g>
      <path d="M61 177H159M74 187H146" stroke="#8CD6ED" stroke-width="3" stroke-linecap="round" opacity="0.7" />
    </g>

    <g v-else-if="normalizedTechType === 'ion_trap'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <path d="M45 184H175L190 207H30L45 184Z" :fill="gradientUrl('metal')" />
      <path d="M52 58H75V174H52V58ZM145 58H168V174H145V58Z" fill="#2D4C9B" />
      <path d="M61 64H159M61 89H159M61 141H159M61 166H159" stroke="#7DD3FC" stroke-width="8" stroke-linecap="round" />
      <path d="M61 64H159M61 166H159" stroke="#C4B5FD" stroke-width="3" stroke-linecap="round" />
      <path class="ion-trap-field" d="M42 105H178M42 125H178" stroke="#38BDF8" stroke-width="2" stroke-dasharray="4 5" opacity="0.65" />
      <path d="M46 42V190M174 42V190" stroke="#475569" stroke-width="5" stroke-linecap="round" />
      <g v-for="(x, index) in ionPositions" :key="x" class="ion-site">
        <circle class="ion-halo" :cx="x" cy="115" r="15" :fill="gradientUrl('glow')" opacity="0.55" />
        <circle :cx="x" cy="115" r="6.5" :fill="index % 2 ? '#C4B5FD' : '#67E8F9'" stroke="#F0F9FF" stroke-width="1.5" />
      </g>
      <path d="M42 207H178" stroke="#9ED8EF" stroke-width="3" stroke-linecap="round" />
    </g>

    <g v-else-if="normalizedTechType === 'photon'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <path d="M42 39H178C184 39 189 44 189 50V177C189 184 184 189 177 189H42C35 189 30 184 30 177V50C30 44 35 39 42 39Z" :fill="gradientUrl('metal')" />
      <rect x="42" y="51" width="135" height="126" rx="12" fill="#172554" stroke="#7DD3FC" stroke-width="2" />
      <path class="photon-waveguide" d="M12 78H66C82 78 82 105 98 105H151C164 105 164 80 178 80H208" stroke="#F472B6" stroke-width="4" stroke-linecap="round" />
      <path class="photon-waveguide" d="M12 145H67C82 145 82 119 98 119H151C164 119 164 145 178 145H208" stroke="#67E8F9" stroke-width="4" stroke-linecap="round" />
      <path class="photon-waveguide photon-waveguide-vertical" d="M75 62V91C75 108 100 108 100 125V164M143 62V91C143 105 121 105 121 122V164" stroke="#FDE68A" stroke-width="3" stroke-linecap="round" />
      <circle cx="109" cy="112" r="26" stroke="#A5B4FC" stroke-width="3" />
      <circle class="photon-core" cx="109" cy="112" r="12" :fill="gradientUrl('glow')" />
      <circle cx="64" cy="78" r="5" fill="#FDE68A" />
      <circle cx="153" cy="145" r="5" fill="#F472B6" />
      <circle cx="76" cy="164" r="5" fill="#67E8F9" />
      <path d="M56 199H164M76 189V210M144 189V210" stroke="#5B85C9" stroke-width="5" stroke-linecap="round" />
      <path d="M52 62H67M151 162H166" stroke="#E0F2FE" stroke-width="3" stroke-linecap="round" />
    </g>

    <g v-else-if="normalizedTechType === 'nmr'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <rect x="45" y="27" width="130" height="169" rx="35" :fill="gradientUrl('metal')" />
      <ellipse cx="110" cy="66" rx="54" ry="25" fill="#60A5FA" />
      <ellipse cx="110" cy="66" rx="36" ry="15" fill="#172554" />
      <path d="M56 71V149C56 166 80 179 110 179C140 179 164 166 164 149V71" fill="#3158B5" fill-opacity="0.75" />
      <ellipse class="nmr-coil nmr-coil-lower" cx="110" cy="145" rx="47" ry="25" stroke="#8B5CF6" stroke-width="7" />
      <ellipse class="nmr-coil nmr-coil-middle" cx="110" cy="119" rx="49" ry="25" stroke="#67E8F9" stroke-width="6" />
      <ellipse class="nmr-coil nmr-coil-upper" cx="110" cy="94" rx="50" ry="24" stroke="#818CF8" stroke-width="5" />
      <path d="M103 43H117V144C117 151 103 151 103 144V43Z" fill="#E0F2FE" fill-opacity="0.85" stroke="#38BDF8" stroke-width="2" />
      <path d="M103 55H117" stroke="#F472B6" stroke-width="5" />
      <ellipse cx="110" cy="131" rx="13" ry="23" :fill="gradientUrl('glow')" />
      <path class="nmr-signal" d="M20 82C29 71 38 93 47 82C56 71 65 93 74 82M146 166C155 155 164 177 173 166C182 155 191 177 200 166" stroke="#F472B6" stroke-width="3" stroke-linecap="round" />
      <path d="M70 196V211M150 196V211M54 211H166" stroke="#5276B8" stroke-width="6" stroke-linecap="round" />
    </g>

    <g v-else-if="normalizedTechType === 'simulator'" :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <path d="M35 47L12 62M35 111L12 111M35 175L12 160M185 47L208 62M185 111L208 111M185 175L208 160" stroke="#67E8F9" stroke-width="3" />
      <circle cx="12" cy="62" r="6" fill="#A5F3FC" />
      <circle cx="12" cy="111" r="6" fill="#C4B5FD" />
      <circle cx="12" cy="160" r="6" fill="#A5F3FC" />
      <circle cx="208" cy="62" r="6" fill="#C4B5FD" />
      <circle cx="208" cy="111" r="6" fill="#A5F3FC" />
      <circle cx="208" cy="160" r="6" fill="#C4B5FD" />
      <rect x="40" y="24" width="140" height="181" rx="17" :fill="gradientUrl('metal')" />
      <g v-for="y in [44, 91, 138]" :key="y">
        <rect x="51" :y="y" width="118" height="37" rx="7" fill="#172554" stroke="#60A5FA" stroke-width="2" />
        <circle class="simulator-status" cx="64" :cy="y + 18" r="4" fill="#4ADE80" />
        <circle class="simulator-status simulator-status-secondary" cx="77" :cy="y + 18" r="4" fill="#FDE68A" />
        <path :d="`M94 ${y + 12}H153M94 ${y + 23}H141`" stroke="#7DD3FC" stroke-width="3" stroke-linecap="round" />
      </g>
      <rect x="88" y="88" width="44" height="43" rx="7" fill="#4F46E5" stroke="#C4B5FD" stroke-width="2" />
      <text x="110" y="117" text-anchor="middle" fill="#F0F9FF" font-size="25" font-weight="700">Q</text>
      <path d="M62 205V216M158 205V216M45 216H175" stroke="#6488C5" stroke-width="5" stroke-linecap="round" />
    </g>

    <g v-else :filter="gradientUrl('shadow')">
      <animateTransform attributeName="transform" type="translate" values="0 0; 0 -5; 0 0" dur="4.2s" repeatCount="indefinite" />
      <g class="generic-orbits">
        <ellipse cx="110" cy="111" rx="88" ry="39" stroke="#67E8F9" stroke-width="3" transform="rotate(-28 110 111)" />
        <ellipse cx="110" cy="111" rx="88" ry="39" stroke="#A78BFA" stroke-width="3" transform="rotate(28 110 111)" />
      </g>
      <circle cx="110" cy="111" r="42" :fill="gradientUrl('metal')" />
      <rect x="80" y="81" width="60" height="60" rx="13" fill="#172554" stroke="#7DD3FC" stroke-width="3" />
      <text x="110" y="122" text-anchor="middle" fill="#F0F9FF" font-size="34" font-weight="700">Q</text>
      <circle cx="38" cy="153" r="9" :fill="gradientUrl('glow')" />
      <circle cx="178" cy="63" r="9" :fill="gradientUrl('glow')" />
      <circle cx="170" cy="165" r="7" fill="#FDE68A" />
      <path d="M73 186H147M88 199H132" stroke="#6DA6D5" stroke-width="4" stroke-linecap="round" />
    </g>
  </svg>
</template>

<script>
const ATOM_POSITIONS = [
  [78, 82], [110, 82], [142, 82],
  [78, 111], [110, 111], [142, 111],
  [78, 140], [110, 140], [142, 140]
]
const ION_POSITIONS = [60, 77, 94, 111, 128, 145, 162]
const TECH_TYPE_ALIASES = {
  photonic: 'photon',
  coherent_ising: 'photon',
  simulator: 'simulator',
  generic_simulator: 'simulator',
  dedicated_simulator: 'simulator'
}
const TECH_TYPE_LABELS = {
  superconducting: '超导量子计算机',
  neutral_atom: '中性原子量子计算机',
  ion_trap: '离子阱量子计算机',
  photon: '光量子计算机',
  nmr: '核磁共振量子计算机',
  simulator: '量子模拟器',
  generic: '量子计算设备'
}

export default {
  name: 'QuantumDeviceIllustration',
  props: {
    techType: {
      type: String,
      default: 'generic'
    },
    deviceName: {
      type: String,
      default: ''
    }
  },
  data() {
    return {
      atomPositions: ATOM_POSITIONS,
      ionPositions: ION_POSITIONS
    }
  },
  computed: {
    normalizedTechType() {
      return TECH_TYPE_ALIASES[this.techType] || this.techType || 'generic'
    },
    illustrationLabel() {
      return TECH_TYPE_LABELS[this.normalizedTechType] || TECH_TYPE_LABELS.generic
    },
    instanceId() {
      const text = `${this.normalizedTechType}-${this.deviceName}`
      let hash = 0
      for (let index = 0; index < text.length; index += 1) {
        hash = ((hash * 31) + text.charCodeAt(index)) >>> 0
      }
      return `quantum-device-${this.normalizedTechType}-${hash.toString(36)}`
    }
  },
  methods: {
    gradientId(name) {
      return `${this.instanceId}-${name}`
    },
    gradientUrl(name) {
      return `url(#${this.gradientId(name)})`
    }
  }
}
</script>

<style scoped>
.device-illustration {
  display: block;
}

.superconducting-core,
.photon-core,
.atom-halo,
.ion-halo {
  transform-box: fill-box;
  transform-origin: center;
}

.superconducting-core {
  animation: core-breathe 3.2s ease-in-out infinite;
}

.photon-core {
  animation: core-breathe 2.4s ease-in-out infinite;
}

.neutral-atom-lasers,
.photon-waveguide {
  stroke-dasharray: 18 8;
  animation: optical-flow 2.6s linear infinite;
}

.photon-waveguide-vertical {
  animation-direction: reverse;
  animation-duration: 3.2s;
}

.atom-halo {
  animation: particle-pulse 3s ease-in-out infinite;
}

.atom-site:nth-of-type(3n + 2) .atom-halo {
  animation-delay: -1s;
}

.atom-site:nth-of-type(3n) .atom-halo {
  animation-delay: -2s;
}

.ion-trap-field {
  animation: field-flow 1.8s linear infinite;
}

.ion-halo {
  animation: particle-pulse 2.6s ease-in-out infinite;
}

.ion-site:nth-of-type(even) .ion-halo {
  animation-delay: -1.3s;
}

.nmr-coil {
  animation: coil-pulse 3.6s ease-in-out infinite;
}

.nmr-coil-middle {
  animation-delay: -1.2s;
}

.nmr-coil-upper {
  animation-delay: -2.4s;
}

.nmr-signal {
  stroke-dasharray: 10 6;
  animation: signal-flow 2.2s linear infinite;
}

.simulator-status {
  animation: status-blink 2.8s ease-in-out infinite;
}

.simulator-status-secondary {
  animation-delay: -1.4s;
}

.generic-orbits {
  transform-box: view-box;
  transform-origin: 110px 111px;
  animation: orbit-spin 18s linear infinite;
}

@keyframes core-breathe {
  0%,
  100% {
    opacity: 0.6;
    transform: scale(0.9);
  }

  50% {
    opacity: 1;
    transform: scale(1.12);
  }
}

@keyframes particle-pulse {
  0%,
  100% {
    opacity: 0.3;
    transform: scale(0.85);
  }

  50% {
    opacity: 0.8;
    transform: scale(1.15);
  }
}

@keyframes optical-flow {
  to {
    stroke-dashoffset: -52;
  }
}

@keyframes field-flow {
  to {
    stroke-dashoffset: -18;
  }
}

@keyframes signal-flow {
  to {
    stroke-dashoffset: -32;
  }
}

@keyframes coil-pulse {
  0%,
  100% {
    stroke-opacity: 0.45;
  }

  50% {
    stroke-opacity: 1;
  }
}

@keyframes status-blink {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.3;
  }
}

@keyframes orbit-spin {
  to {
    transform: rotate(360deg);
  }
}

</style>
