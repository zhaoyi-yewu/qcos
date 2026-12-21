/**
 * Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
 *
 * qcos is licensed under Mulan PSL v2.
 * You can use this software according to the terms and conditions
 * of the Mulan PSL v2.
 * You may obtain a copy of Mulan PSL v2 at:
 *         http://license.coscl.org.cn/MulanPSL2
 * THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
 *     WITHOUT WARRANTIES OF ANY KIND,
 * EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
 * MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
 * See the Mulan PSL v2 for more details.
 */

/*
 * Pan/zoom enhancement for AI-generated visuals. TDesign Chat renders
 * markdown inside open shadow roots, so this module deliberately works at
 * the DOM level and observes both the chat host and every nested shadow root.
 */

const MIN_SCALE = 0.5
const MAX_SCALE = 5
const ZOOM_STEP = 0.25
const ENHANCED_KEY = 'aiVisualPanZoom'

const STYLE_TEXT = `
.ai-visual-panzoom {
  position: relative;
  overflow: hidden;
  max-width: 100%;
  border-radius: 6px;
  touch-action: pan-y;
}
.ai-visual-panzoom > .ai-visual-panzoom-target {
  display: block;
  max-width: 100%;
  margin: 0 auto;
  transform-origin: center center;
  transition: transform 0.16s ease;
  will-change: transform;
}
.ai-visual-panzoom.is-zoomed > .ai-visual-panzoom-target {
  cursor: grab;
  transition: none;
}
.ai-visual-panzoom.is-dragging > .ai-visual-panzoom-target {
  cursor: grabbing;
}
.ai-visual-controls {
  position: absolute;
  right: 8px;
  bottom: 8px;
  z-index: 3;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px;
  border-radius: 18px;
  background: rgba(15, 23, 42, 0.46);
  opacity: 0.68;
  backdrop-filter: blur(4px);
  transition: opacity 0.15s ease;
}
.ai-visual-controls:hover,
.ai-visual-controls:focus-within {
  opacity: 1;
}
.ai-visual-control {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.16);
  color: #fff;
  cursor: pointer;
  font: 600 18px/1 Arial, sans-serif;
}
.ai-visual-control:hover,
.ai-visual-control:focus-visible {
  background: rgba(255, 255, 255, 0.3);
  outline: none;
}
.ai-visual-control:disabled {
  cursor: not-allowed;
  opacity: 0.4;
}
.ai-visual-scale {
  min-width: 42px;
  color: #fff;
  font: 12px/1.2 Arial, sans-serif;
  text-align: center;
  user-select: none;
}
`

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value))
}

function isMermaidSvg(element) {
  if (element.tagName.toLowerCase() !== 'svg') return false
  return Boolean(element.closest('.mermaid') ||
    element.id.startsWith('mermaid') ||
    element.getAttribute('aria-roledescription') === 'mermaid')
}

function createButton(label, title, onClick) {
  const button = document.createElement('button')
  button.type = 'button'
  button.className = 'ai-visual-control'
  button.textContent = label
  button.title = title
  button.setAttribute('aria-label', title)
  button.addEventListener('click', event => {
    event.preventDefault()
    event.stopPropagation()
    onClick()
  })
  return button
}

function enhanceVisual(target) {
  if (!target.isConnected || target[ENHANCED_KEY]) return target[ENHANCED_KEY]

  const wrapper = document.createElement('div')
  wrapper.className = 'ai-visual-panzoom'
  wrapper.title = '点击按钮或按住 Ctrl 滚轮缩放，放大后拖动移动，双击复位'
  target.parentNode.insertBefore(wrapper, target)
  wrapper.appendChild(target)
  target.classList.add('ai-visual-panzoom-target')
  target.setAttribute('draggable', 'false')

  const state = { scale: 1, x: 0, y: 0 }
  let drag = null

  const scaleLabel = document.createElement('span')
  scaleLabel.className = 'ai-visual-scale'
  const controls = document.createElement('div')
  controls.className = 'ai-visual-controls'
  wrapper.appendChild(controls)

  const clampTranslation = () => {
    const rect = wrapper.getBoundingClientRect()
    const maxX = Math.max(0, rect.width * (state.scale - 1) / 2)
    const maxY = Math.max(0, rect.height * (state.scale - 1) / 2)
    state.x = clamp(state.x, -maxX, maxX)
    state.y = clamp(state.y, -maxY, maxY)
  }

  const apply = () => {
    clampTranslation()
    target.style.transform = `translate(${state.x}px, ${state.y}px) scale(${state.scale})`
    wrapper.classList.toggle('is-zoomed', state.scale > 1)
    scaleLabel.textContent = `${Math.round(state.scale * 100)}%`
    zoomOut.disabled = state.scale <= MIN_SCALE
    zoomIn.disabled = state.scale >= MAX_SCALE
    resetButton.disabled = state.scale === 1 && state.x === 0 && state.y === 0
  }

  const setScale = value => {
    state.scale = clamp(Math.round(value * 100) / 100, MIN_SCALE, MAX_SCALE)
    apply()
  }

  const reset = () => {
    state.scale = 1
    state.x = 0
    state.y = 0
    wrapper.classList.remove('is-dragging')
    drag = null
    apply()
  }

  const zoomIn = createButton('+', '放大', () => setScale(state.scale + ZOOM_STEP))
  const zoomOut = createButton('−', '缩小', () => setScale(state.scale - ZOOM_STEP))
  const resetButton = createButton('↺', '复位', reset)
  controls.append(zoomOut, scaleLabel, zoomIn, resetButton)

  const onWheel = event => {
    // Ctrl+wheel is intentional to preserve normal chat scrolling. Once
    // zoomed, plain wheel zooms while the pointer is over the visual.
    if (!event.ctrlKey && state.scale === 1) return
    event.preventDefault()
    setScale(state.scale + (event.deltaY < 0 ? ZOOM_STEP : -ZOOM_STEP))
  }

  const onPointerDown = event => {
    if (state.scale <= 1 || event.button !== 0 ||
      event.target.closest('.ai-visual-controls')) return
    event.preventDefault()
    drag = { pointerId: event.pointerId, x: event.clientX, y: event.clientY, startX: state.x, startY: state.y }
    wrapper.setPointerCapture(event.pointerId)
    wrapper.classList.add('is-dragging')
  }

  const onPointerMove = event => {
    if (!drag || drag.pointerId !== event.pointerId) return
    state.x = drag.startX + event.clientX - drag.x
    state.y = drag.startY + event.clientY - drag.y
    apply()
  }

  const onPointerUp = event => {
    if (!drag || drag.pointerId !== event.pointerId) return
    if (wrapper.hasPointerCapture(event.pointerId)) wrapper.releasePointerCapture(event.pointerId)
    drag = null
    wrapper.classList.remove('is-dragging')
  }

  const onDoubleClick = event => {
    if (event.target.closest('.ai-visual-controls')) return
    event.preventDefault()
    reset()
  }

  wrapper.addEventListener('wheel', onWheel, { passive: false })
  wrapper.addEventListener('pointerdown', onPointerDown)
  wrapper.addEventListener('pointermove', onPointerMove)
  wrapper.addEventListener('pointerup', onPointerUp)
  wrapper.addEventListener('pointercancel', onPointerUp)
  wrapper.addEventListener('dblclick', onDoubleClick)
  apply()

  const instance = {
    target,
    wrapper,
    getState: () => ({ ...state }),
    reset,
    destroy() {
      wrapper.removeEventListener('wheel', onWheel)
      wrapper.removeEventListener('pointerdown', onPointerDown)
      wrapper.removeEventListener('pointermove', onPointerMove)
      wrapper.removeEventListener('pointerup', onPointerUp)
      wrapper.removeEventListener('pointercancel', onPointerUp)
      wrapper.removeEventListener('dblclick', onDoubleClick)
      target.classList.remove('ai-visual-panzoom-target')
      target.style.transform = ''
      target.style.willChange = ''
      target.removeAttribute('draggable')
      if (wrapper.parentNode) {
        wrapper.parentNode.insertBefore(target, wrapper)
        wrapper.remove()
      }
      delete target[ENHANCED_KEY]
    }
  }
  target[ENHANCED_KEY] = instance
  return instance
}

export function enableAiAgentVisualPanZoom(host) {
  if (!host) return () => {}

  const instances = new Set()
  const observedRoots = new WeakSet()
  const styledRoots = new WeakSet()
  let scanScheduled = false

  const ensureStyle = root => {
    if (styledRoots.has(root)) return
    const style = document.createElement('style')
    style.textContent = STYLE_TEXT
    style.dataset.aiVisualPanzoom = 'true'
    if (root instanceof ShadowRoot) root.prepend(style)
    else document.head.appendChild(style)
    styledRoots.add(root)
  }

  const scanRoot = root => {
    // Chat items can be replaced while streaming or deleting messages.
    // Dispose detached visuals instead of retaining them for the session.
    instances.forEach(instance => {
      if (!instance.target.isConnected) {
        instance.destroy()
        instances.delete(instance)
      }
    })
    if (!observedRoots.has(root)) {
      observedRoots.add(root)
      observer.observe(root, { childList: true, subtree: true })
    }
    root.querySelectorAll('*').forEach(element => {
      if (element.shadowRoot) scanRoot(element.shadowRoot)
    })

    root.querySelectorAll('.cherry img, .cherry svg, .t-chat__item__content--base img')
      .forEach(target => {
        if (target.tagName.toLowerCase() === 'svg' && !isMermaidSvg(target)) return
        // Avatars and message-action icons are not content images.
        if (target.closest('.t-chat__avatar, .message-actions')) return
        ensureStyle(root)
        const instance = enhanceVisual(target)
        if (instance) instances.add(instance)
      })
  }

  const scheduleScan = () => {
    if (scanScheduled) return
    scanScheduled = true
    requestAnimationFrame(() => {
      scanScheduled = false
      scanRoot(host)
    })
  }

  const observer = new MutationObserver(scheduleScan)
  scanRoot(host)

  return () => {
    observer.disconnect()
    instances.forEach(instance => instance.destroy())
    instances.clear()
  }
}
