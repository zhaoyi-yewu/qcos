/*
 * ----------------------------------------------------------------------
 * Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
 *
 * qcos is licensed under Mulan PSL v2.
 * You can use this software according to the terms and conditions
 * of the Mulan PSL v2.
 * You may obtain a copy of Mulan PSL v2 at:
 *          http://license.coscl.org.cn/MulanPSL2
 * THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
 *      WITHOUT WARRANTIES OF ANY KIND,
 * EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
 * MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
 * See the Mulan PSL v2 for more details.
 * ----------------------------------------------------------------------
 */

#include "mapping/component_routing.h"

#include <algorithm>
#include <functional>
#include <numeric>
#include <optional>
#include <queue>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#include "mapping/dense_layout.h"
#include "mapping/vf2_layout.h"

// component_routing 命名空间用于隔离多连通分量专用算法，避免污染 qcos
// 根命名空间，也避免与 mapping_utils 中的通用图工具重名。
namespace qcos::component_routing {

namespace {

struct ComponentEdges {
  std::vector<std::pair<int, int>> edges;
  std::vector<double> fidelities;
};

// assignment 之后真正接收逻辑比特的物理分量任务。
// candidate 中可能还有空分量；这里只保留实际参与布局的分量。
struct ComponentLayoutTask {
  std::vector<int> logic_qubits;
  std::vector<int> phy_qubits;
};

/**
 * @brief 用 BFS 将无向边图拆分为多个连通分量
 *
 * 输入是无向边和必须纳入结果的节点，输出是按节点 ID 排序的连通分量。
 *
 * 示例：
 *   edges = {{0,1}, {1,2}, {4,5}}
 *   nodes = {3}
 *   输出  = {{0,1,2}, {3}, {4,5}}
 *
 * @param edges 无向边列表。
 * @param nodes 必须纳入结果的节点，可包含孤立节点。
 * @return 连通分量列表，分量内部和分量之间均按最小节点 ID 排序。
 */
std::vector<std::vector<int>> split_components(
    const std::vector<std::pair<int, int>>& edges,
    const std::vector<int>& nodes) {
  std::set<int> all_nodes(nodes.begin(), nodes.end());
  std::unordered_map<int, std::vector<int>> adjacency;
  for (const auto& [node_a, node_b] : edges) {
    // 自环不会改变连通性，直接忽略。
    if (node_a == node_b) continue;
    all_nodes.insert(node_a);
    all_nodes.insert(node_b);
    // 输入边按无向边处理，因此双向插入邻接关系。
    adjacency[node_a].push_back(node_b);
    adjacency[node_b].push_back(node_a);
  }

  std::vector<std::vector<int>> components;
  std::unordered_set<int> visited;
  for (int start_node : all_nodes) {
    // 每个未访问节点都开启一次 BFS，得到一个连通分量。
    if (visited.count(start_node)) continue;

    std::vector<int> component;
    std::queue<int> bfs_queue;
    bfs_queue.push(start_node);
    visited.insert(start_node);
    while (!bfs_queue.empty()) {
      int current_node = bfs_queue.front();
      bfs_queue.pop();
      component.push_back(current_node);

      auto adjacency_it = adjacency.find(current_node);
      if (adjacency_it == adjacency.end()) continue;
      for (int neighbor : adjacency_it->second) {
        // insert 返回 false 表示邻居已访问过。
        if (visited.insert(neighbor).second) bfs_queue.push(neighbor);
      }
    }

    // 分量内部和分量之间都排序，保证输出结果稳定。
    std::sort(component.begin(), component.end());
    components.push_back(std::move(component));
  }

  std::sort(components.begin(), components.end(),
            [](const std::vector<int>& left_component,
               const std::vector<int>& right_component) {
              return left_component.front() < right_component.front();
            });
  return components;
}

}  // namespace

/**
 * @brief 将物理耦合图拆分为多个连通分量
 *
 * 输入是物理耦合边和可选的孤立物理比特，输出是物理连通分量列表。
 *
 * 示例：
 *   coupling_list = {{0,1}, {2,3}}
 *   phy_nodes = {}
 *   输出           = {{0,1}, {2,3}}
 *
 * @param coupling_list 输入：物理耦合边。
 * @param phy_nodes 输入：额外物理比特，可包含孤立比特。
 * @return 物理连通分量列表。
 */
std::vector<std::vector<int>> split_phy_components(
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<int>& phy_nodes) {
  return split_components(coupling_list, phy_nodes);
}

namespace {

/**
 * @brief 根据电路交互关系拆分逻辑连通分量
 *
 * 输入是逻辑门序列和逻辑比特总数，输出是逻辑交互图的连通分量。
 *
 * 示例：
 *   gate_ops = {cx(0,1), cx(2,3)}
 *   logic_qubit_num = 5
 *   输出 = {{0,1}, {2,3}, {4}}
 *
 * 其中 q4 即使没有出现在门中，也会作为独立逻辑分量保留，
 * 因为它可能只被 measure 使用。
 *
 * @param gate_ops 输入：全局逻辑门序列。
 * @param logic_qubit_num 输入：逻辑比特总数。
 * @return 逻辑连通分量列表。
 */
std::vector<std::vector<int>> split_logic_components(
    const std::vector<GateOperation>& gate_ops, int logic_qubit_num) {
  if (logic_qubit_num <= 0) return {};

  std::vector<std::pair<int, int>> interaction_edges;
  for (const auto& gate : gate_ops) {
    // 门的所有相邻 targets 互相连接，2q 门即等价于一条交互边。
    for (size_t i = 0; i + 1 < gate.targets.size(); ++i) {
      interaction_edges.emplace_back(gate.targets[i], gate.targets[i + 1]);
    }
  }

  // logic_qubit_num 保证未被门使用的逻辑比特也形成独立分量。
  std::vector<int> logic_nodes(logic_qubit_num);
  std::iota(logic_nodes.begin(), logic_nodes.end(), 0);
  return split_components(interaction_edges, logic_nodes);
}

/**
 * @brief 用容量回溯法把逻辑分量分配到物理分量
 *
 * 输入是逻辑分量和物理分量，返回逻辑分量到物理分量的映射；
 * 如果找不到可行分配，返回 std::nullopt。
 *
 * 示例：
 *   logic_sets  = {{0,1}, {2,3}}
 *   phy_sets = {{0,1}, {2,3}}
 *   assignment    = {0, 1}
 *
 * 含义：
 *   逻辑分量 {0,1} -> 物理分量 {0,1}
 *   逻辑分量 {2,3} -> 物理分量 {2,3}
 *
 * @param logic_sets 输入：逻辑连通分量列表。
 * @param phy_sets 输入：物理连通分量列表。
 * @return assignment，下标为 logic_sets 下标，值为 phy_sets
 *         下标；无可行分配时返回 std::nullopt。
 */
std::optional<std::vector<int>> assign_logic_components(
    const std::vector<std::vector<int>>& logic_sets,
    const std::vector<std::vector<int>>& phy_sets) {
  std::vector<int> assignment(logic_sets.size(), -1);
  if (logic_sets.empty()) return assignment;
  if (phy_sets.empty()) return std::nullopt;

  // 先放置大分量可减少回溯分支；同容量按最小 ID 保持确定性。
  auto desc_size_asc_id = [](const auto& sets) {
    return [&](size_t l, size_t r) {
      if (sets[l].size() != sets[r].size())
        return sets[l].size() > sets[r].size();
      return sets[l].front() < sets[r].front();
    };
  };

  std::vector<size_t> logic_order(logic_sets.size());
  std::iota(logic_order.begin(), logic_order.end(), 0);
  std::sort(logic_order.begin(), logic_order.end(),
            desc_size_asc_id(logic_sets));

  std::vector<size_t> phy_order(phy_sets.size());
  std::iota(phy_order.begin(), phy_order.end(), 0);
  std::sort(phy_order.begin(), phy_order.end(), desc_size_asc_id(phy_sets));

  std::vector<int> remaining_capacity(phy_sets.size());
  for (size_t phy_index = 0; phy_index < phy_sets.size(); ++phy_index) {
    remaining_capacity[phy_index] =
        static_cast<int>(phy_sets[phy_index].size());
  }

  // suffix_demand 记录从当前分量开始还需要放入的总容量。
  std::vector<int> suffix_demand(logic_order.size() + 1, 0);
  for (int order_index = static_cast<int>(logic_order.size()) - 1;
       order_index >= 0; --order_index) {
    suffix_demand[order_index] =
        suffix_demand[order_index + 1] +
        static_cast<int>(logic_sets[logic_order[order_index]].size());
  }

  int total_remaining = 0;
  for (int capacity : remaining_capacity) total_remaining += capacity;

  // failed_states 保存已经确认失败的分量搜索状态。状态只包含
  // 剩余容量，不包含具体物理分量编号，因此可合并对称分支。
  std::set<std::pair<size_t, std::vector<int>>> failed_states;
  std::function<bool(size_t, int)> place = [&](size_t order_index,
                                               int remaining_total) -> bool {
    if (order_index == logic_order.size()) return true;
    if (suffix_demand[order_index] > remaining_total) return false;

    std::vector<int> state = remaining_capacity;
    std::sort(state.begin(), state.end());
    if (failed_states.count({order_index, state}) > 0) return false;

    size_t logic_index = logic_order[order_index];
    int item_size = static_cast<int>(logic_sets[logic_index].size());
    std::set<int> tried_capacity;
    for (size_t phy_index : phy_order) {
      // 一个逻辑分量必须完整放入一个物理分量。
      int capacity = remaining_capacity[phy_index];
      if (capacity < item_size || tried_capacity.count(capacity) > 0) {
        continue;
      }
      tried_capacity.insert(capacity);

      remaining_capacity[phy_index] -= item_size;
      assignment[logic_index] = static_cast<int>(phy_index);
      if (place(order_index + 1, remaining_total - item_size)) return true;

      // 当前选择不可行，撤销后尝试下一个物理分量。
      remaining_capacity[phy_index] += item_size;
      assignment[logic_index] = -1;
    }
    failed_states.insert({order_index, std::move(state)});
    return false;
  };
  if (!place(0, total_remaining)) return std::nullopt;
  return assignment;
}

/**
 * @brief 收集回溯分配使用的物理连通分量候选
 *
 * 输入是全部物理分量和逻辑比特总数，输出是回溯分配的候选分量。
 * 候选集合不是最终使用集合：哪些分量真正被占用，要等 assignment
 * 和逻辑比特分组之后才能确定。
 *
 * 示例：
 *   phy_sets = {{0,1}, {2,3,4}}
 *   logic_qubit_num = 2
 *   输出 = {{2,3,4}}
 *
 * 如果 logic_qubit_num = 5，则输出全部物理分量作为候选；
 * 后续未接收到逻辑分量的候选会被丢弃。
 *
 * @param phy_sets 输入：全部物理连通分量。
 * @param logic_qubit_num 输入：逻辑比特总数。
 * @return 回溯分配的物理连通分量候选列表。
 */
std::vector<std::vector<int>> select_phy_component_candidates(
    const std::vector<std::vector<int>>& phy_sets, int logic_qubit_num) {
  if (phy_sets.empty()) {
    throw std::invalid_argument(
        "Cannot map circuit onto an empty physical coupling graph");
  }

  int total_capacity = 0;
  size_t largest_index = 0;
  // 统计总容量，并记录最大物理分量。
  for (size_t index = 0; index < phy_sets.size(); ++index) {
    total_capacity += static_cast<int>(phy_sets[index].size());
    if (phy_sets[index].size() > phy_sets[largest_index].size()) {
      largest_index = index;
    }
  }
  if (logic_qubit_num > total_capacity) {
    throw std::invalid_argument(
        "Circuit requires " + std::to_string(logic_qubit_num) +
        " qubits, but disconnected coupling graph only provides " +
        std::to_string(total_capacity) + " available qubits");
  }

  // 保持历史行为：电路能放进最大分量时，不把电路拆到多个物理分量。
  if (logic_qubit_num <= static_cast<int>(phy_sets[largest_index].size())) {
    return {phy_sets[largest_index]};
  }
  return phy_sets;
}

/**
 * @brief 按物理分量聚合已分配的逻辑比特
 *
 * 输入是逻辑分量、分配结果和物理分量数量，输出是每个物理分量
 * 接收到的逻辑比特组。
 *
 * 示例：
 *   logic_sets   = {{0,1}, {2,3}, {4}}
 *   assignment     = {1, 1, 0}
 *   phy_count = 3
 *   输出 = {{4}, {0,1,2,3}, {}}
 *
 * 这里逻辑分量 {0,1} 和 {2,3} 都分配给物理分量 1，因此会在输出中
 * 合并为同一个逻辑比特组；物理分量 2 未接收任何逻辑分量，输出为空。
 *
 * @param logic_sets 输入：逻辑连通分量列表。
 * @param assignment 输入：逻辑分量下标到物理分量下标的映射。
 * @param phy_count 输入：物理连通分量数量。
 * @return 每个物理分量接收到的逻辑比特组。
 */
std::vector<std::vector<int>> group_logic_components(
    const std::vector<std::vector<int>>& logic_sets,
    const std::vector<int>& assignment, size_t phy_count) {
  std::vector<std::vector<int>> grouped_qubits(phy_count);
  // assignment 保存的是 logic_sets 下标 -> phy_sets 下标。
  for (size_t logic_index = 0; logic_index < logic_sets.size();
       ++logic_index) {
    int phy_index = assignment[logic_index];
    grouped_qubits[phy_index].insert(grouped_qubits[phy_index].end(),
                                     logic_sets[logic_index].begin(),
                                     logic_sets[logic_index].end());
  }
  for (auto& qubits : grouped_qubits) {
    std::sort(qubits.begin(), qubits.end());
  }
  return grouped_qubits;
}

/**
 * @brief 把非空逻辑分组整理成实际布局任务
 *
 * 输入是候选物理分量和按物理分量分组后的逻辑比特，输出是只包含
 * 实际接收逻辑比特的分量任务。每个任务同时记录：
 *   - 该物理分量负责的逻辑比特
 *   - 该物理分量的全部物理比特
 *
 * 示例：
 *   phy_sets = {{0,1}, {2,3,4,5}, {10}}
 *   grouped_logic_qubits = {{4}, {0,1,2,3}, {}}
 *   输出任务 = {
 *     {logic={4}, phy={0,1}},
 *     {logic={0,1,2,3}, phy={2,3,4,5}}
 *   }
 *
 * 物理 {10} 未接收逻辑比特，因此不会生成任务。
 *
 * @param phy_sets 输入：候选物理连通分量。
 * @param logic_groups 输入：每个候选分量负责的逻辑比特。
 * @return 实际参与布局的分量任务列表。
 */
std::vector<ComponentLayoutTask> collect_phy_layout_tasks(
    const std::vector<std::vector<int>>& phy_sets,
    const std::vector<std::vector<int>>& logic_groups) {
  if (phy_sets.size() != logic_groups.size()) {
    throw std::runtime_error(
        "Grouped logical qubits do not match physical component candidates");
  }

  std::vector<ComponentLayoutTask> phy_tasks;
  phy_tasks.reserve(phy_sets.size());
  for (size_t i = 0; i < phy_sets.size(); ++i) {
    const std::vector<int>& logic_qubits = logic_groups[i];
    if (logic_qubits.empty()) continue;

    phy_tasks.push_back({logic_qubits, phy_sets[i]});
  }
  return phy_tasks;
}

/**
 * @brief 将当前分量内的逻辑门转换为局部逻辑编号
 *
 * 输入是全局逻辑门、当前逻辑比特组和全局到局部映射，输出是
 * targets 已重写为局部 ID 的门序列。
 *
 * 示例：
 *   logic_qubits = {0,3}
 *   to_local = {0:0, 3:1}
 *   cx(0,3) -> cx(0,1)
 *
 * @param gate_ops 输入：全局逻辑门序列。
 * @param to_local 输入：全局逻辑 ID 到局部 ID 的映射。
 * @return 只包含当前逻辑组的门，targets 已重写为局部 ID。
 */
std::vector<GateOperation> localize_gate_ops(
    const std::vector<GateOperation>& gate_ops,
    const std::unordered_map<int, int>& to_local) {
  std::vector<GateOperation> local_gates;
  for (const auto& gate : gate_ops) {
    bool contains_all_targets = true;
    // 只有门的全部 target 都属于当前逻辑组，才能交给本物理分量布局。
    for (int target : gate.targets) {
      if (to_local.count(target) == 0) {
        contains_all_targets = false;
        break;
      }
    }
    if (!contains_all_targets) continue;

    GateOperation local_gate = gate;
    // 将全局逻辑 qubit ID 重写为当前分量内的局部 ID。
    for (int& target : local_gate.targets) {
      target = to_local.at(target);
    }
    local_gates.push_back(std::move(local_gate));
  }
  return local_gates;
}

/**
 * @brief 提取当前物理分量内部的耦合边和边保真度
 *
 * 输入是全局耦合边、边保真度和当前物理分量，返回该分量内部的
 * 边及同步过滤后的保真度。
 *
 * 示例：
 *   coupling_list = {{0,1}, {1,2}, {2,3}}
 *   phy_qubits = {2,3}
 *   输出 component_edges = {{2,3}}
 *
 * @param coupling_list 输入：全局物理耦合边。
 * @param edge_fidelities 输入：与 coupling_list 对齐的边保真度。
 * @param phy_qubits 输入：当前物理分量的比特集合。
 * @return ComponentEdges，包含局部边和与局部边对齐的保真度。
 */
ComponentEdges extract_component_edges(
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<double>& edge_fidelities,
    const std::vector<int>& phy_qubits) {
  std::unordered_set<int> component_set(phy_qubits.begin(), phy_qubits.end());
  ComponentEdges component_edges;
  // 只保留两端都在当前物理分量内的边。
  for (size_t edge_index = 0; edge_index < coupling_list.size();
       ++edge_index) {
    const auto& [qubit_a, qubit_b] = coupling_list[edge_index];
    if (component_set.count(qubit_a) && component_set.count(qubit_b)) {
      component_edges.edges.push_back(coupling_list[edge_index]);
      // 有保真度数据时，必须与局部边列表保持下标对齐。
      if (!edge_fidelities.empty()) {
        if (edge_index >= edge_fidelities.size()) {
          throw std::invalid_argument(
              "edge_fidelities size is smaller than coupling_list");
        }
        component_edges.fidelities.push_back(edge_fidelities[edge_index]);
      }
    }
  }
  return component_edges;
}

/**
 * @brief 为单逻辑比特分量选择保真度最高的物理比特
 *
 * 输入是候选物理比特和单比特保真度，输出是保真度最高的物理比特。
 *
 * 示例：
 *   phy_qubits = {0,1}
 *   single_qubit_fidelities = {0.90, 0.99}
 *   输出 = 1
 *
 * @param phy_qubits 输入：候选物理比特。
 * @param single_qubit_fidelities 输入：按物理 ID 索引的单比特保真度。
 * @return 保真度最高的物理比特；保真度相等时返回较小 ID。
 */
int select_singleton_qubit(
    const std::vector<int>& phy_qubits,
    const std::vector<double>& single_qubit_fidelities) {
  int best_phy = phy_qubits.front();
  double best_fidelity = -1.0;
  // 遍历顺序按物理 qubit ID 升序，保真度相等时保留较小 ID。
  // 无保真度数据时，所有候选 fidelity 为 -1.0，回退为
  // phy_qubits.front()。
  for (int phy : phy_qubits) {
    double fidelity = -1.0;
    if (phy >= 0 && phy < static_cast<int>(single_qubit_fidelities.size())) {
      fidelity = single_qubit_fidelities[phy];
    }
    if (fidelity > best_fidelity) {
      best_fidelity = fidelity;
      best_phy = phy;
    }
  }
  return best_phy;
}

/**
 * @brief 将局部布局合并回全局初始映射
 *
 * 输入是全局初始映射、当前逻辑比特组、局部布局和当前物理分量，
 * 返回合并后的全局初始映射。
 *
 * 示例：
 *   logic_qubits = {0,3}
 *   local_layout = {7,8}
 *   phy_qubits = {7,8}
 *   结果：initial_layout[0]=7, initial_layout[3]=8
 *
 * @param initial_layout 输入/输出：全局初始映射，就地修改。
 * @param logic_qubits 输入：当前逻辑比特组。
 * @param local_layout 输入：当前分量内的局部布局。
 * @param phy_qubits 输入：当前物理分量的比特集合，用于合法性校验。
 */
void merge_component_layout(std::vector<int>& initial_layout,
                            const std::vector<int>& logic_qubits,
                            const std::vector<int>& local_layout,
                            const std::vector<int>& phy_qubits) {
  if (local_layout.size() != logic_qubits.size()) {
    throw std::runtime_error(
        "Component layout returned an invalid mapping size");
  }

  std::unordered_set<int> component_set(phy_qubits.begin(), phy_qubits.end());
  std::unordered_set<int> assigned_phy_qubits;
  for (int existing_phy : initial_layout) {
    if (existing_phy != -1) assigned_phy_qubits.insert(existing_phy);
  }
  // 校验局部布局合法，并防止不同分量任务重复占用同一个物理比特。
  for (size_t local = 0; local < logic_qubits.size(); ++local) {
    int logic = logic_qubits[local];
    if (logic < 0 || logic >= static_cast<int>(initial_layout.size())) {
      throw std::runtime_error(
          "Component layout selected a logical qubit outside the circuit");
    }
    if (initial_layout[logic] != -1) {
      throw std::runtime_error(
          "Component layout assigned the same logical qubit twice");
    }

    int phy = local_layout[local];
    if (phy < 0 || !component_set.count(phy)) {
      throw std::runtime_error(
          "Component layout selected a qubit outside its physical component");
    }
    if (!assigned_phy_qubits.insert(phy).second) {
      throw std::runtime_error(
          "Component layout assigned the same physical qubit twice");
    }
    initial_layout[logic] = phy;
  }
}

/**
 * @brief 求解单个物理分量内的初始布局
 *
 * 输入是局部门、局部物理边、保真度数据和布局参数，输出是该分量内的
 * 局部逻辑到物理映射。
 *
 * 示例：
 *   local_gates = {cx(0,1)}
 *   local_edges = {{7,8}}
 *   logic_qubit_num = 2
 *   phy_qubits = {7,8}
 *   输出可为 {7,8}
 *
 * @param local_gates 输入：targets 为局部逻辑 ID 的门序列。
 * @param local_edges 输入：当前物理分量内部的耦合边。
 * @param edge_fids 输入：与 local_edges 对齐的边保真度。
 * @param single_qubit_fidelities 输入：按物理 ID 索引的单比特保真度。
 * @param layout_method 输入：布局方法。
 * @param fidelity_weight 输入：DenseLayout 保真度权重。
 * @param logic_qubit_num 输入：当前分量内的逻辑比特数量。
 * @param phy_qubits 输入：当前物理分量比特集合。
 * @return 当前分量内的局部逻辑到物理映射。
 */
std::vector<int> solve_component_layout(
    const std::vector<GateOperation>& local_gates,
    const std::vector<std::pair<int, int>>& local_edges,
    const std::vector<double>& edge_fids,
    const std::vector<double>& single_qubit_fidelities,
    const std::string& layout_method, double fidelity_weight,
    int logic_qubit_num, const std::vector<int>& phy_qubits) {
  if (phy_qubits.empty()) {
    throw std::invalid_argument("Physical component contains no qubits");
  }
  if (logic_qubit_num <= 0 ||
      static_cast<size_t>(logic_qubit_num) > phy_qubits.size()) {
    throw std::invalid_argument("Invalid logical component size");
  }

  if (logic_qubit_num == 1) {
    // 单逻辑比特无需邻接约束，直接按单比特保真度选择。
    return {select_singleton_qubit(phy_qubits, single_qubit_fidelities)};
  }

  std::vector<int> local_layout;
  // 先尝试 VF2 完美嵌入。
  if (layout_method == "vf2_layout") {
    local_layout =
        vf2_layout_mapping(local_gates, local_edges, edge_fids,
                           single_qubit_fidelities, logic_qubit_num);
    if (!local_layout.empty() &&
        local_layout.size() != static_cast<size_t>(logic_qubit_num)) {
      throw std::runtime_error("VF2 component layout size is " +
                               std::to_string(local_layout.size()) +
                               ", expected " +
                               std::to_string(logic_qubit_num));
    }
  }
  // VF2 失败或未启用时，回退 DenseLayout。
  if (local_layout.empty()) {
    local_layout = dense_layout_mapping(local_gates, local_edges, edge_fids,
                                        single_qubit_fidelities,
                                        logic_qubit_num, fidelity_weight);
    if (local_layout.size() != static_cast<size_t>(logic_qubit_num)) {
      throw std::runtime_error("Dense component layout size is " +
                               std::to_string(local_layout.size()) +
                               ", expected " +
                               std::to_string(logic_qubit_num));
    }
  }
  return local_layout;
}

}  // namespace

/**
 * @brief 构建跨多个物理连通分量的全局初始映射
 *
 * 输入是全局逻辑门、物理耦合图、物理分量和布局参数，输出是全局
 * initial_l2p。
 *
 * 完整示例：
 *   gate_ops = {cx(0,1), cx(2,3)}
 *   logic_qubit_num = 5   // q4 只被 measure 使用
 *   coupling_list = {{0,1}, {2,3}, {3,4}, {4,5}}
 *   edge_fidelities = {0.93, 0.93, 0.93, 0.93}
 *   phy_sets = {{0,1}, {2,3,4,5}, {10}}
 *   single_qubit_fidelities 按物理 ID 索引：
 *     {0.90, 0.99, 0.92, 0.93, 0.94, 0.95,
 *      0.00, 0.00, 0.00, 0.00, 0.98}
 *
 * 处理过程：
 *   1. logic_sets = {{0,1}, {2,3}, {4}}。
 *   2. 最大物理分量只有 4 个比特，装不下 5 个逻辑比特，
 *      因此把 3 个物理分量交给回溯分配。
 *   3. 容量回溯得到 assignment = {1, 1, 0}：
 *      逻辑 {0,1} -> 物理 {2,3,4,5}
 *      逻辑 {2,3} -> 物理 {2,3,4,5}
 *      逻辑 {4}   -> 物理 {0,1}
 *   4. grouped_logic_qubits = {{4}, {0,1,2,3}, {}}。
 *      空分量 {10} 被移除，只生成两个布局任务：
 *      task A: logical={4}, physical={0,1}
 *      task B: logical={0,1,2,3}, physical={2,3,4,5}
 *   5. task A 中 q4 已分配到物理分量 {0,1}，单比特布局只在该
 *      分量内比较 q0=0.90 和 q1=0.99，因此 q4 -> q1。
 *      task B 中两个 cx 分量合并布局，一种合法结果是
 *      q0->q2, q1->q3, q2->q4, q3->q5。
 *   6. 一种合法输出为 {2,3,4,5,1}。
 *
 * 实际物理值会受 VF2/DenseLayout 和保真度影响。算法保证每个 2q 门的
 * 两个逻辑比特来自同一逻辑分量，而该逻辑分量整体放入一个物理分量。
 *
 * @param gate_ops 输入：全局逻辑门序列。
 * @param coupling_list 输入：过滤或 target 诱导后的物理耦合边。
 * @param edge_fidelities 输入：与 coupling_list 对齐的边保真度。
 * @param single_qubit_fidelities 输入：按物理 ID 索引的单比特保真度。
 * @param phy_sets 输入：物理连通分量列表。
 * @param layout_method 输入：初始布局方法。
 * @param fidelity_weight 输入：DenseLayout 保真度权重。
 * @param logic_qubit_num 输入：逻辑比特总数。
 * @return 全局初始映射，索引为逻辑比特，值为物理比特。
 */
std::vector<int> build_component_initial_mapping(
    const std::vector<GateOperation>& gate_ops,
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<double>& edge_fidelities,
    const std::vector<double>& single_qubit_fidelities,
    const std::vector<std::vector<int>>& phy_sets,
    const std::string& layout_method, double fidelity_weight,
    int logic_qubit_num) {
  if (logic_qubit_num <= 0) return {};
  // 公共接口需要防止布局器按耦合边下标越界访问边保真度。
  if (!edge_fidelities.empty() &&
      edge_fidelities.size() != coupling_list.size()) {
    throw std::invalid_argument("edge_fidelities size (" +
                                std::to_string(edge_fidelities.size()) +
                                ") does not match coupling_list size (" +
                                std::to_string(coupling_list.size()) + ")");
  }

  // 第一步：拆逻辑交互图，并收集物理分量候选。
  const std::vector<std::vector<int>> logic_sets =
      split_logic_components(gate_ops, logic_qubit_num);
  const std::vector<std::vector<int>> candidate_phy_sets =
      select_phy_component_candidates(phy_sets, logic_qubit_num);

  std::optional<std::vector<int>> assignment =
      assign_logic_components(logic_sets, candidate_phy_sets);
  // 第二步：把每个逻辑分量完整分配到某个物理分量中。
  if (!assignment) {
    throw std::invalid_argument(
        "Circuit logical components cannot be assigned to any combination of "
        "physical connected components");
  }

  // 合并属于同一个连通分量的逻辑比特
  const std::vector<std::vector<int>> logic_groups = group_logic_components(
      logic_sets, *assignment, candidate_phy_sets.size());

  // 候选分量到这里才转化为实际使用分量：未接收逻辑比特的候选被移除。
  const std::vector<ComponentLayoutTask> phy_tasks =
      collect_phy_layout_tasks(candidate_phy_sets, logic_groups);

  std::vector<int> initial_layout(logic_qubit_num, -1);
  // 第三步：逐个实际使用的物理分量构造局部门列表和物理子图。
  for (const auto& [logic_qubits, phy_qubits] : phy_tasks) {
    std::unordered_map<int, int> to_local;
    // logic_qubits 已经排序，因此局部编号 0..N-1 是确定的。
    for (size_t local = 0; local < logic_qubits.size(); ++local) {
      to_local[logic_qubits[local]] = static_cast<int>(local);
    }

    const std::vector<GateOperation> local_gates =
        localize_gate_ops(gate_ops, to_local);

    ComponentEdges component_edges =
        extract_component_edges(coupling_list, edge_fidelities, phy_qubits);

    const std::vector<int> local_layout = solve_component_layout(
        local_gates, component_edges.edges, component_edges.fidelities,
        single_qubit_fidelities, layout_method, fidelity_weight,
        static_cast<int>(logic_qubits.size()), phy_qubits);
    merge_component_layout(initial_layout, logic_qubits, local_layout,
                           phy_qubits);
  }

  // 所有逻辑比特都必须得到物理映射，包括只被 measure 使用的比特。
  if (std::find(initial_layout.begin(), initial_layout.end(), -1) !=
      initial_layout.end()) {
    throw std::runtime_error(
        "Component layout did not assign every logical qubit");
  }

  // 分量间物理图不应重叠；这里兜底检查全局结果的一一对应关系。
  std::unordered_set<int> assigned_phy_qubits;
  for (int phy : initial_layout) {
    if (!assigned_phy_qubits.insert(phy).second) {
      throw std::runtime_error(
          "Component layout assigned the same physical qubit twice");
    }
  }

  return initial_layout;
}

}  // namespace qcos::component_routing
