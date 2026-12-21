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

import { jsonrpcRequest } from '@/api/jsonrpc'

// ==================== Alert rules (/v1/alerts) ====================

/**
 * Create a user alert rule.
 *
 * @param {object} data - {group_name, alert_name, expr, for_duration,
 *   labels, annotations, enabled}
 * @returns {Promise} axios response promise
 */
export function createAlertRule(data) {
  return jsonrpcRequest('/v1/alerts', 'create_alert_rule', data)
}

/**
 * Update an alert rule. Default rules only accept `enabled`.
 *
 * @param {object} data - {rule_id, ...fields to update}
 * @returns {Promise} axios response promise
 */
export function updateAlertRule(data) {
  return jsonrpcRequest('/v1/alerts', 'update_alert_rule', data)
}

/**
 * Get alert rules with pagination/search/filter/sort support.
 *
 * @param {object|null} query - {pagination, search, filters, sort}
 * @returns {Promise} axios response promise
 */
export function getAlertRules(query = null) {
  return jsonrpcRequest('/v1/alerts', 'get_alert_rules', {}, query)
}

/**
 * Delete user alert rules (batch).
 *
 * @param {string[]} ruleIds - alert rule UUIDs
 * @returns {Promise} axios response promise
 */
export function deleteAlertRules(ruleIds) {
  return jsonrpcRequest('/v1/alerts', 'delete_alert_rules', {
    rule_ids: ruleIds
  })
}

/**
 * Import the default alert rules from qcos-default-alerts.yml (idempotent).
 *
 * @returns {Promise} axios response promise
 */
export function importDefaultAlertRules() {
  return jsonrpcRequest('/v1/alerts', 'import_default_alert_rules', {})
}

/**
 * Re-materialize enabled rules and reload Prometheus.
 *
 * @returns {Promise} axios response promise
 */
export function syncAlertRules() {
  return jsonrpcRequest('/v1/alerts', 'sync_alert_rules', {})
}

/**
 * Get rule groups currently loaded by Prometheus.
 *
 * @returns {Promise} axios response promise
 */
export function getPrometheusAlertRules() {
  return jsonrpcRequest('/v1/alerts', 'get_prometheus_alert_rules', {})
}

// ==================== Alert targets (/v1/alerts) ====================

/**
 * Create an alert notification target.
 *
 * @param {object} data - {name, target_type, enabled, config, template,
 *   subject_template}
 * @returns {Promise} axios response promise
 */
export function createAlertTarget(data) {
  return jsonrpcRequest('/v1/alerts', 'create_alert_target', data)
}

/**
 * Update an alert notification target. Secret config values submitted
 * with the mask placeholder keep their stored value.
 *
 * @param {object} data - {target_id, ...fields to update}
 * @returns {Promise} axios response promise
 */
export function updateAlertTarget(data) {
  return jsonrpcRequest('/v1/alerts', 'update_alert_target', data)
}

/**
 * Get alert notification targets (secrets masked by the server).
 *
 * @param {object|null} query - {pagination, search, filters, sort}
 * @returns {Promise} axios response promise
 */
export function getAlertTargets(query = null) {
  return jsonrpcRequest('/v1/alerts', 'get_alert_targets', {}, query)
}

/**
 * Delete alert notification targets (batch).
 *
 * @param {string[]} targetIds - alert target UUIDs
 * @returns {Promise} axios response promise
 */
export function deleteAlertTargets(targetIds) {
  return jsonrpcRequest('/v1/alerts', 'delete_alert_targets', {
    target_ids: targetIds
  })
}

/**
 * Send a test notification to an alert target.
 *
 * @param {string} targetId - alert target UUID
 * @returns {Promise} axios response promise
 */
export function testAlertTarget(targetId) {
  return jsonrpcRequest('/v1/alerts', 'test_alert_target', {
    target_id: targetId
  })
}

/**
 * Send a test notification using an ad-hoc (possibly unsaved) target
 * configuration, e.g. the values currently present in the edit form.
 *
 * @param {object} data - {target_type, config, template,
 *   subject_template, target_id?}. When target_id references a stored
 *   target, masked secret values are resolved from the stored config.
 * @returns {Promise} axios response promise
 */
export function testAlertTargetConfig(data) {
  return jsonrpcRequest('/v1/alerts', 'test_alert_target', data)
}
