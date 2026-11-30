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

/**
 * Query worker processes.
 *
 * @param {object|null} query Pagination, search, filter, and sort options.
 * @returns {Promise} JSON-RPC response.
 */
export function getWorkers(query = null) {
  return jsonrpcRequest('/v1/workflows', 'list_workers', {}, query)
}

/**
 * Get a worker by name.
 *
 * @param {string} workerName Worker name.
 * @returns {Promise} JSON-RPC response with the worker details.
 */
export function getWorker(workerName) {
  return jsonrpcRequest('/v1/workflows', 'get_worker', {
    worker_name: workerName
  })
}

/**
 * Query work pools and their queue details.
 *
 * @param {object|null} query Pagination, search, filter, and sort options.
 * @returns {Promise} JSON-RPC response.
 */
export function getWorkPools(query = null) {
  return jsonrpcRequest('/v1/workflows', 'list_work_pools', {}, query)
}

/**
 * Get a work pool and its queue details by name.
 *
 * @param {string} workPoolName Work pool name.
 * @returns {Promise} JSON-RPC response with the work pool details.
 */
export function getWorkPool(workPoolName) {
  return jsonrpcRequest('/v1/workflows', 'get_work_pools', {
    work_pool_names: [workPoolName]
  })
}

/**
 * Restart a specific Prefect worker.
 *
 * @param {string} workerName Worker name to restart.
 * @returns {Promise} JSON-RPC response with restart result.
 */
export function restartWorker(workerName) {
  return jsonrpcRequest('/v1/workflows', 'restart_worker', {
    worker_name: workerName
  })
}
