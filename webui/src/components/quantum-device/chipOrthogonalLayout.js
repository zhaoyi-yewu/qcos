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

const SURFACE_COORDINATES = [
  [0, 2], [1, 3], [2, 4], [1, 1], [2, 2], [3, 3], [2, 0], [3, 1],
  [4, 2], [1, 2], [2, 3], [2, 1], [3, 2], [1, 4], [4, 3], [3, 0], [0, 1]
]
const CROSSING_WEIGHT = 1

function compareIds(a, b) {
  const numberA = Number(a)
  const numberB = Number(b)
  if (Number.isFinite(numberA) && Number.isFinite(numberB)) return numberA - numberB
  return String(a).localeCompare(String(b))
}

function normalizeGraph(nodeIds, edges) {
  const ids = Array.from(new Set(nodeIds.map(String))).sort(compareIds)
  const idSet = new Set(ids)
  const normalizedEdges = edges.map(edge => ({
    source: String(edge.source),
    target: String(edge.target)
  })).filter(edge => (
    edge.source !== edge.target && idSet.has(edge.source) && idSet.has(edge.target)
  ))
  return { ids, edges: normalizedEdges }
}

function createOrderedSlots(ids) {
  const columns = Math.max(1, Math.ceil(Math.sqrt(ids.length)))
  const slots = new Map()
  const indices = new Map()
  ids.forEach((id, index) => {
    slots.set(id, { x: index % columns, y: Math.floor(index / columns) })
    indices.set(id, index)
  })
  return { slots, columns, indices }
}

function getSurfaceSlots(ids, edges) {
  if (ids.length !== SURFACE_COORDINATES.length) return null
  const idSet = new Set(ids)
  const slots = new Map()
  for (let id = 0; id < SURFACE_COORDINATES.length; id += 1) {
    if (!idSet.has(String(id))) return null
    const [x, y] = SURFACE_COORDINATES[id]
    slots.set(String(id), { x, y })
  }
  const metrics = calculateMetrics(slots, edges)
  return metrics[0] === 0 && metrics[1] === 0 ? slots : null
}

function orientation(a, b, c) {
  return Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))
}

function pointsCross(a, b, c, d) {
  return orientation(a, b, c) * orientation(a, b, d) < 0 &&
    orientation(c, d, a) * orientation(c, d, b) < 0
}

function edgesCross(edge, other, slots) {
  if ([edge.source, edge.target].some(id => id === other.source || id === other.target)) return false
  const a = slots.get(edge.source)
  const b = slots.get(edge.target)
  const c = slots.get(other.source)
  const d = slots.get(other.target)
  if (!a || !b || !c || !d) return false
  return pointsCross(a, b, c, d)
}

function isPlaced(edge, slots) {
  return slots.has(edge.source) && slots.has(edge.target)
}

function getDisplacement(ids, slots, order) {
  if (!order) return 0
  return ids.reduce((sum, id) => {
    const slot = slots.get(id)
    const positionIndex = slot.y * order.columns + slot.x
    return sum + Math.abs(positionIndex - order.indices.get(id))
  }, 0)
}

function calculateMetrics(slots, edges, order = null) {
  const placedEdges = edges.filter(edge => isPlaced(edge, slots))
  let diagonalEdges = 0
  let totalLength = 0
  let crossings = 0
  placedEdges.forEach(edge => {
    const source = slots.get(edge.source)
    const target = slots.get(edge.target)
    if (source.x !== target.x && source.y !== target.y) diagonalEdges += 1
    totalLength += Math.abs(source.x - target.x) + Math.abs(source.y - target.y)
  })
  for (let index = 0; index < placedEdges.length; index += 1) {
    for (let otherIndex = index + 1; otherIndex < placedEdges.length; otherIndex += 1) {
      if (edgesCross(placedEdges[index], placedEdges[otherIndex], slots)) crossings += 1
    }
  }
  const ids = order ? Array.from(order.indices.keys()) : []
  return [crossings, diagonalEdges, totalLength, getDisplacement(ids, slots, order)]
}

function calculateLocalMetrics(involved, slots, order, relatedEdges, crossingCandidates) {
  let diagonalEdges = 0
  let totalLength = 0
  let crossings = 0
  relatedEdges.forEach(edge => {
    const source = slots.get(edge.source)
    const target = slots.get(edge.target)
    if (source.x !== target.x && source.y !== target.y) diagonalEdges += 1
    totalLength += Math.abs(source.x - target.x) + Math.abs(source.y - target.y)
    crossingCandidates.get(edge).forEach(other => {
      const otherSource = slots.get(other.source)
      const otherTarget = slots.get(other.target)
      if (pointsCross(source, target, otherSource, otherTarget)) crossings += CROSSING_WEIGHT
    })
  })
  return [crossings, diagonalEdges, totalLength, getDisplacement(Array.from(involved), slots, order)]
}

function isBetter(candidate, current) {
  for (let index = 0; index < current.length; index += 1) {
    if (candidate[index] !== current[index]) return candidate[index] < current[index]
  }
  return false
}

function improveOrderedSlots(slots, ids, edges, columns, indices) {
  const count = ids.length
  const rounds = count <= 40 ? 6 : count <= 120 ? 4 : 0
  const order = { columns, indices }
  const incidentEdges = new Map(ids.map(id => [id, []]))
  edges.forEach(edge => {
    incidentEdges.get(edge.source).push(edge)
    incidentEdges.get(edge.target).push(edge)
  })
  const crossingCandidates = new Map(edges.map(edge => [edge, edges.filter(other => (
    edge !== other && ![edge.source, edge.target].some(id => id === other.source || id === other.target)
  ))]))
  for (let round = 0; round < rounds; round += 1) {
    let improved = false
    for (let index = 0; index < count - 1; index += 1) {
      for (let otherIndex = index + 1; otherIndex < count; otherIndex += 1) {
        const id = ids[index]
        const otherId = ids[otherIndex]
        const involved = new Set([id, otherId])
        const relatedEdges = Array.from(new Set([
          ...incidentEdges.get(id),
          ...incidentEdges.get(otherId)
        ]))
        const current = calculateLocalMetrics(involved, slots, order, relatedEdges, crossingCandidates)
        const position = slots.get(id)
        slots.set(id, slots.get(otherId))
        slots.set(otherId, position)
        const candidate = calculateLocalMetrics(involved, slots, order, relatedEdges, crossingCandidates)
        if (isBetter(candidate, current)) {
          improved = true
        } else {
          const currentPosition = slots.get(id)
          slots.set(id, slots.get(otherId))
          slots.set(otherId, currentPosition)
        }
      }
    }
    if (!improved) break
  }
}

export function computeChipLayout(nodeIds, edges, options = {}) {
  const spacing = options.spacing || 72
  const { ids, edges: normalizedEdges } = normalizeGraph(nodeIds, edges)
  const ordered = createOrderedSlots(ids)
  const originalSlots = new Map(Array.from(ordered.slots, ([id, slot]) => [id, { ...slot }]))
  const initialMetrics = calculateMetrics(ordered.slots, normalizedEdges)
  let slots = ordered.slots
  let usedSurfaceTemplate = false

  if (initialMetrics[0] !== 0 || initialMetrics[1] !== 0) {
    const surfaceSlots = getSurfaceSlots(ids, normalizedEdges)
    if (surfaceSlots) {
      slots = surfaceSlots
      usedSurfaceTemplate = true
    } else {
      improveOrderedSlots(slots, ids, normalizedEdges, ordered.columns, ordered.indices)
    }
  }

  const positions = {}
  ids.forEach(id => {
    const slot = slots.get(id)
    positions[id] = { x: slot.x * spacing, y: slot.y * spacing }
  })
  const metrics = calculateMetrics(slots, normalizedEdges)
  const reordered = ids.some(id => {
    const slot = slots.get(id)
    const original = originalSlots.get(id)
    return slot.x !== original.x || slot.y !== original.y
  })
  return {
    positions,
    stats: {
      crossings: metrics[0],
      nonOrthogonalEdges: metrics[1],
      totalLength: metrics[2],
      edgeCount: normalizedEdges.length,
      usedSurfaceTemplate,
      reordered
    }
  }
}
