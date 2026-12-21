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
  <span
    class="ai-robot-avatar"
    :class="`is-${props.state}`"
    :style="{ width: `${props.size}px`, height: `${props.size}px` }"
    role="img"
    :aria-label="stateLabel"
  >
    <svg viewBox="0 0 128 128" aria-hidden="true">
      <title>{{ stateLabel }}</title>

      <!-- Idle invitation bubble. -->
      <g class="robot-idle-bubble">
        <path d="M91 10 H119 Q123 10 123 14 V29 Q123 33 119 33 H106 L100 39 V33 H91 Q87 33 87 29 V14 Q87 10 91 10 Z" />
        <circle cx="97" cy="22" r="2.2" />
        <circle cx="105" cy="22" r="2.2" />
        <circle cx="113" cy="22" r="2.2" />
      </g>

      <!-- Floating question marks shown while reasoning. -->
      <g class="robot-questions">
        <text class="robot-question robot-question-main" x="94" y="36">?</text>
        <text class="robot-question robot-question-small" x="110" y="20">?</text>
        <text class="robot-question robot-question-tiny" x="113" y="51">?</text>
      </g>

      <!-- Body and neck. -->
      <g class="robot-body">
        <path class="robot-shell" d="M14 128 C16 108 36 100 64 100 C92 100 112 108 114 128 Z" />
        <path class="robot-shell-detail" d="M26 114 C38 107 50 104.5 64 104.5 C78 104.5 90 107 102 114" />
        <path class="robot-light-line" d="M22 117 C28 113 34 110 40 109 M106 117 C100 113 94 110 88 109" />
        <rect class="robot-screen" x="50" y="106" width="28" height="22" rx="7" />
        <circle class="robot-core-glow" cx="64" cy="116" r="8" />
        <circle class="robot-core" cx="64" cy="116" r="4.5" />
        <rect class="robot-neck" x="58" y="91" width="12" height="12" rx="3" />
      </g>

      <!-- The idle arm rests, then gives an occasional small wave. -->
      <g class="robot-idle-hand">
        <path class="robot-arm-outline" d="M30 116 Q18 106 15 88" />
        <path class="robot-arm" d="M30 116 Q18 106 15 88" />
        <circle class="robot-shell" cx="14" cy="84" r="6" />
        <path class="robot-fingers" d="M10 80 L8 75 M14 79 L14 73 M18 81 L21 76" />
      </g>

      <!-- Head moves independently from the torso. -->
      <g class="robot-head">
        <circle class="robot-shell" cx="31" cy="58" r="9" />
        <circle class="robot-shell" cx="97" cy="58" r="9" />
        <circle class="robot-ear" cx="31" cy="58" r="4.5" />
        <circle class="robot-ear" cx="97" cy="58" r="4.5" />
        <circle class="robot-ear-light" cx="31" cy="58" r="2" />
        <circle class="robot-ear-light" cx="97" cy="58" r="2" />

        <path class="robot-shell" d="M56 26 C55 14 59 9 64 9 C69 9 73 14 72 26 Z" />
        <path class="robot-light-line" d="M64 15 L64 23" />
        <path class="robot-shell" d="M34 40 C34 28 42 22 64 22 C86 22 94 28 94 40 L94 66 C94 80 84 92 64 94 C44 92 34 80 34 66 Z" />
        <path class="robot-shell-highlight" d="M44 30 C50 25 58 24 64 24" />
        <path class="robot-shell-detail" d="M35 50 C36 55 36.5 58 37 61 M93 50 C92 55 91.5 58 91 61" />
        <path class="robot-shell-detail" d="M54 87 C58 90 70 90 74 87" />

        <path class="robot-screen" d="M42 44 C42 36 48 32 64 32 C80 32 86 36 86 44 L86 62 C86 72 78 80 64 81 C50 80 42 72 42 62 Z" />
        <circle class="robot-status-light" cx="52" cy="28" r="1.5" />
        <circle class="robot-status-light" cx="76" cy="28" r="1.5" />

        <g class="robot-eye-glow">
          <ellipse cx="53.5" cy="52.75" rx="10" ry="5" />
          <ellipse cx="74.5" cy="52.75" rx="10" ry="5" />
        </g>
        <g class="robot-eyes">
          <rect x="47" y="50" width="13" height="5.5" rx="2.75" />
          <rect x="68" y="50" width="13" height="5.5" rx="2.75" />
        </g>

        <ellipse class="robot-mouth robot-mouth-idle" cx="64" cy="70" rx="5" ry="1.4" />
        <path class="robot-mouth robot-mouth-thinking" d="M58 70 Q64 67 70 70" />
        <ellipse class="robot-mouth robot-mouth-speaking" cx="64" cy="70" rx="8" ry="2.5" />
      </g>

      <!-- Drawn above the head so the finger visibly touches the chin. -->
      <g class="robot-thinking-hand">
        <path class="robot-arm-outline" d="M98 118 Q94 101 80 90" />
        <path class="robot-arm" d="M98 118 Q94 101 80 90" />
        <circle class="robot-shell" cx="78" cy="88" r="6" />
        <path class="robot-finger-outline" d="M78 86 L75 78" />
        <path class="robot-finger" d="M78 86 L75 78" />
      </g>

      <!-- Speaking sound waves. -->
      <g class="robot-speech-waves">
        <path d="M101 57 Q107 63 101 69" />
        <path d="M107 52 Q117 63 107 74" />
      </g>
    </svg>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  state: {
    type: String,
    default: 'idle',
    validator: value => ['idle', 'thinking', 'speaking'].includes(value)
  },
  size: {
    type: Number,
    default: 48
  }
})

const stateLabel = computed(() => ({
  idle: 'AI 机器人待机中，等待你发起聊天',
  thinking: 'AI 机器人正在思考',
  speaking: 'AI 机器人正在回答'
}[props.state]))
</script>

<style scoped>
.ai-robot-avatar {
  display: inline-block;
  flex-shrink: 0;
  position: relative;
  vertical-align: top;
}

.ai-robot-avatar svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  /* The robot as a whole never moves: no translate, rotate or scale on
     the body, the head or the avatar container (explicit user request).
     Life comes from the LOCAL parts only - facial expressions (blinks,
     yawns, talking mouth), floating question marks and waving hands. */
}

.robot-shell {
  fill: #a8b8ca;
  stroke: #3a4556;
  stroke-width: 2;
}

.robot-shell-detail,
.robot-shell-highlight,
.robot-light-line,
.robot-fingers {
  fill: none;
  stroke-linecap: round;
}

.robot-shell-detail {
  stroke: #3a4556;
  stroke-width: 1.2;
  opacity: 0.72;
}

.robot-shell-highlight {
  stroke: #fff;
  stroke-width: 2;
  opacity: 0.45;
}

.robot-light-line {
  stroke: #22d3ee;
  stroke-width: 1.3;
  opacity: 0.85;
}

.robot-screen,
.robot-ear {
  fill: #1c242f;
  stroke: #0e141c;
  stroke-width: 1.4;
}

.robot-neck {
  fill: #2a3340;
  stroke: #3a4556;
  stroke-width: 1.2;
}

.robot-ear-light,
.robot-status-light,
.robot-core {
  fill: #22d3ee;
}

.robot-core {
  stroke: #0891b2;
  stroke-width: 1;
}

.robot-core-glow,
.robot-eye-glow {
  fill: #22d3ee;
  opacity: 0.2;
}

.robot-eyes {
  fill: #7ee8fa;
  stroke: #0891b2;
  stroke-width: 0.8;
  transform-origin: 64px 53px;
}

.robot-mouth,
.robot-thinking-hand,
.robot-idle-hand,
.robot-questions,
.robot-speech-waves,
.robot-idle-bubble {
  display: none;
}

.robot-mouth {
  fill: #7ee8fa;
  stroke: #0891b2;
  stroke-width: 1;
  transform-origin: 64px 70px;
}

.robot-mouth-thinking {
  fill: none;
  stroke: #7ee8fa;
  stroke-width: 2;
  stroke-linecap: round;
}

.robot-arm-outline,
.robot-arm,
.robot-finger-outline,
.robot-finger {
  fill: none;
  stroke-linecap: round;
}

.robot-arm-outline {
  stroke: #3a4556;
  stroke-width: 9;
}

.robot-arm {
  stroke: #a8b8ca;
  stroke-width: 6;
}

.robot-finger-outline {
  stroke: #3a4556;
  stroke-width: 6;
}

.robot-finger {
  stroke: #d5e0eb;
  stroke-width: 3.5;
}

.robot-fingers {
  stroke: #3a4556;
  stroke-width: 1.5;
}

.robot-question {
  fill: var(--td-brand-color, #0052d9);
  font-family: Arial, sans-serif;
  font-weight: 700;
}

.robot-question-main {
  font-size: 29px;
}

.robot-question-small {
  font-size: 20px;
}

.robot-question-tiny {
  font-size: 16px;
}

.robot-idle-bubble path {
  fill: var(--td-bg-color-container, #fff);
  stroke: var(--td-brand-color, #0052d9);
  stroke-width: 1.5;
}

.robot-idle-bubble circle {
  fill: var(--td-brand-color, #0052d9);
}

.robot-speech-waves {
  fill: none;
  stroke: var(--td-brand-color, #0052d9);
  stroke-width: 2.5;
  stroke-linecap: round;
}

/*
 * Idle: body and head stay perfectly still. Local life only:
 * blinks + glancing eyes, an occasional yawn, the waving hand and the
 * invitation bubble; the core glow breathes (opacity).
 */
.is-idle .robot-core-glow {
  animation: robot-core-pulse 3.4s ease-in-out infinite;
}

.is-idle .robot-eyes {
  animation: robot-idle-eyes 4s ease-in-out infinite;
}

.is-idle .robot-mouth-idle {
  display: block;
  animation: robot-idle-yawn 8s ease-in-out infinite;
}

.is-idle .robot-idle-hand {
  display: block;
  transform-origin: 30px 116px;
  animation: robot-idle-wave 3.6s ease-in-out infinite;
}

.is-idle .robot-idle-bubble {
  display: block;
  animation: robot-idle-invitation 6s ease-in-out infinite;
}

/* Thinking: hand raised to the chin tapping it, squinting eyes and
   floating question marks - all local parts; head/body never move. */
.is-thinking .robot-eyes {
  animation: robot-thinking-eyes 2.4s ease-in-out infinite;
}

.is-thinking .robot-mouth-thinking,
.is-thinking .robot-thinking-hand,
.is-thinking .robot-questions {
  display: block;
}

.is-thinking .robot-thinking-hand {
  transform-origin: 98px 118px;
  animation: robot-chin-tap 0.85s ease-in-out infinite;
}

.is-thinking .robot-question-main {
  animation: robot-question-float 1s ease-in-out infinite;
}

.is-thinking .robot-question-small {
  animation: robot-question-float 1s 0.15s ease-in-out infinite;
}

.is-thinking .robot-question-tiny {
  animation: robot-question-float 1s 0.3s ease-in-out infinite;
}

/* Speaking: talking mouth, blinking eyes, flashing waves and a fast
   core pulse. The avatar and the head remain completely still. */
.is-speaking .robot-eyes {
  animation: robot-speaking-blink 2s ease-in-out infinite;
}

.is-speaking .robot-mouth-speaking {
  display: block;
  animation: robot-speaking-mouth 0.24s ease-in-out infinite alternate;
}

.is-speaking .robot-speech-waves {
  display: block;
  animation: robot-speaking-waves 0.72s ease-in-out infinite;
}

.is-speaking .robot-core-glow {
  animation: robot-core-pulse 0.8s ease-in-out infinite;
}

/*
 * Keyframes below animate LOCAL parts only - facial expressions, the
 * floating question marks and the waving hands. Nothing ever moves the
 * avatar container, the svg root or the head: no whole-body translate,
 * rotate or scale (explicit user request).
 */

/* Core glow breathing. Slow while idle, fast while speaking. */
@keyframes robot-core-pulse {
  0%, 100% { opacity: 0.12; }
  50% { opacity: 0.5; }
}

/*
 * Idle eyes: stop-and-jump gaze with a blink at every stop, four blinks
 * per loop. Saccade-style jumps read instantly at the small 40-48px
 * bubble size, where slow gliding is invisible (128-unit viewBox scales
 * down to 0.375). Facial expression only - body/head never move.
 */
@keyframes robot-idle-eyes {
  0%, 12% { transform: translateX(0) scaleY(1); }
  15%, 18% { transform: translateX(0) scaleY(0.1); }
  30%, 42% { transform: translateX(-5px) scaleY(1); }
  45%, 48% { transform: translateX(-5px) scaleY(0.1); }
  58%, 66% { transform: translateX(0) scaleY(1); }
  69%, 72% { transform: translateX(0) scaleY(0.1); }
  82%, 92% { transform: translateX(5px) scaleY(1); }
  95%, 97% { transform: translateX(5px) scaleY(0.1); }
  100% { transform: translateX(0) scaleY(1); }
}

/* Occasional yawn - the mouth stretches vertically in place. */
@keyframes robot-idle-yawn {
  0%, 40%, 62%, 100% { transform: scaleY(1); }
  48%, 54% { transform: scaleY(3.4); }
}

/*
 * The idle hand waves hello in three big swings per 3.6s loop with only
 * a short pause. -45deg swings move the hand tip ~20 viewBox units,
 * which stays clearly visible after the 0.375 down-scale to 40-48px.
 * Rotation pivoted at the wrist (local part, kept per user request).
 */
@keyframes robot-idle-wave {
  0%, 12% { transform: rotate(0deg); }
  20%, 30% { transform: rotate(-45deg); }
  25%, 33% { transform: rotate(-14deg); }
  38%, 46% { transform: rotate(-42deg); }
  42%, 50% { transform: rotate(-12deg); }
  55%, 63% { transform: rotate(-45deg); }
  60%, 68% { transform: rotate(-14deg); }
  82%, 100% { transform: rotate(0deg); }
}

/* Idle invitation bubble: visible for a third of every 6s loop. */
@keyframes robot-idle-invitation {
  0%, 52%, 92%, 100% { opacity: 0; }
  60%, 86% { opacity: 1; }
}

/* Thinking: squinting eyes with a regular blink. */
@keyframes robot-thinking-eyes {
  0%, 38%, 44%, 88%, 94%, 100% { transform: translateX(-1px) scaleY(0.8); }
  41%, 91% { transform: translateX(-1px) scaleY(0.1); }
  60%, 74% { transform: translateX(1.5px) scaleY(1); }
}

/* Thinking: the finger taps the chin - rotation pivoted at the wrist. */
@keyframes robot-chin-tap {
  0%, 100% { transform: rotate(2deg); }
  50% { transform: rotate(-8deg); }
}

/* Thinking: question marks float up and down - ±11 units stays visible
   at the 0.375 down-scale of the 40-48px bubble. */
@keyframes robot-question-float {
  0%, 100% { opacity: 0.25; transform: translateY(11px) scale(0.85); }
  50% { opacity: 1; transform: translateY(-11px) scale(1.15); }
}

/* Speaking: double blink every 2s loop. */
@keyframes robot-speaking-blink {
  0%, 10%, 13%, 50%, 60%, 63%, 100% { transform: scaleY(1); }
  11%, 61% { transform: scaleY(0.12); }
}

/* Speaking: the mouth opens and closes around its own centre. */
@keyframes robot-speaking-mouth {
  from { transform: scale(0.9, 0.35); }
  to { transform: scale(1.1, 2.8); }
}

/* Speaking sound waves flashing. */
@keyframes robot-speaking-waves {
  0%, 100% { opacity: 0.15; }
  50% { opacity: 1; }
}

/*
 * RDP sessions report prefers-reduced-motion: reduce by default, so a
 * blanket animation kill here would freeze the avatar for remote users.
 * The local state animations (expressions, floating question marks,
 * waving hands) never move the whole figure, so they stay enabled under
 * reduce; only the fast strobe-like flashing is disabled.
 */
@media (prefers-reduced-motion: reduce) {
  .is-speaking .robot-speech-waves,
  .is-speaking .robot-core-glow,
  .is-idle .robot-core-glow {
    animation: none !important;
  }

  /* Waves settle statically visible so the state reads without motion. */
  .is-speaking .robot-speech-waves {
    opacity: 0.85;
  }

  .ai-robot-avatar *,
  .ai-robot-avatar *::before,
  .ai-robot-avatar *::after {
    transition: none !important;
  }
}
</style>
