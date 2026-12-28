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

#include "mapping/sabre_routing.h"

#include <algorithm>
#include <cmath>
#include <numeric>
#include <queue>
#include <set>
#include <stdexcept>
#include <unordered_set>
#include <vector>

#include "mapping/chip_data.h"
#include "mapping/component_routing.h"
#include "mapping/dense_layout.h"
#include "mapping/mapping_utils.h"
#include "mapping/sabre_mapping.h"
#include "mapping/vf2_layout.h"

namespace qcos {

namespace {

// 自适应保真度阈值的 clamp 范围
// 上限: 芯片整体质量已足够好时, 保守不过滤, 避免误删高质量边
// 下限: 芯片整体较差时, 防止过滤过严破坏耦合图连通性
constexpr double kAdaptiveFidelityThresholdUpper = 0.9;
constexpr double kAdaptiveFidelityThresholdLower = 0.3;

/**
 * @brief 自适应计算保真度阈值: mean - std, clamp [0.3, 0.9]
 *
 * 只对有效边 (保真度 > 0) 做统计, 排除损坏/无标定数据 (保真度 0)。
 * 有效边数为 0 时返回 0.0 作为"不过滤"哨兵值
 *
 * @param edge_fidelities 边保真度数组 (可能含 0 值损坏边)
 * @return double 自适应阈值, 0.0 表示不过滤
 */
double compute_adaptive_fidelity_threshold(
    const std::vector<double>& edge_fidelities) {
  // 只统计有效边 (保真度 > 0)
  double sum = 0.0;
  int valid_count = 0;
  for (double fidelity : edge_fidelities) {
    if (fidelity > 0.0) {
      sum += fidelity;
      ++valid_count;
    }
  }
  if (valid_count == 0) return 0.0;

  double mean = sum / valid_count;

  double variance = 0.0;
  for (double fidelity : edge_fidelities) {
    if (fidelity > 0.0) {
      variance += (fidelity - mean) * (fidelity - mean);
    }
  }
  double std_dev = std::sqrt(variance / valid_count);

  double threshold = mean - std_dev;
  threshold = std::max(kAdaptiveFidelityThresholdLower, threshold);
  threshold = std::min(kAdaptiveFidelityThresholdUpper, threshold);
  return threshold;
}

/**
 * @brief 为全单比特门电路构建逻辑->物理映射
 *
 * 全单比特门无需邻接约束, 直接按保真度选最优物理位:
 * - target_bits 非空: 映射到 target_bits (去重, 数量须与电路比特数一致)
 * - target_bits 为空: 从 single_qubit_fidelities 选全芯片保真度最高的 N 个位
 *
 * 返回空 vector 表示无法映射 (无 target_bits 且无保真度数据),
 * 返回上一层使用顺序映射。
 *
 * @param gate_ops 门序列 (已转为 GateOperation, 不含 measure)
 * @param measure_ops measure 操作列表
 * @param target_bits 用户指定的目标物理位 (可为空)
 * @param single_qubit_fidelities 单比特保真度数组 (按物理位 ID 索引)
 * @param logic_qubit_num 逻辑比特总数 (max ID + 1)
 * @return std::vector<int> 逻辑->物理映射 (索引为逻辑位)
 * @throw std::invalid_argument 当 target_bits 数量与电路比特数不一致
 */
std::vector<int> build_single_qubit_mapping(
    const std::vector<GateOperation>& gate_ops,
    const std::vector<std::shared_ptr<Measure>>& measure_ops,
    const std::vector<int>& target_bits,
    const std::vector<double>& single_qubit_fidelities, int logic_qubit_num) {
  // 收集电路实际使用的逻辑位 (门 + measure), 升序去重
  std::set<int> used_qubit_set;
  for (const auto& gate : gate_ops) {
    for (int target_qubit : gate.targets) used_qubit_set.insert(target_qubit);
  }
  for (const auto& measure : measure_ops) {
    for (int target_qubit : measure->targets)
      used_qubit_set.insert(target_qubit);
  }
  std::vector<int> used_logical_qubits(used_qubit_set.begin(),
                                       used_qubit_set.end());
  int used_count = static_cast<int>(used_logical_qubits.size());

  std::vector<int> physical_targets;
  if (!target_bits.empty()) {
    // target_bits 非空: 映射到用户指定的物理位
    std::set<int> target_set(target_bits.begin(), target_bits.end());
    physical_targets.assign(target_set.begin(), target_set.end());
    if (static_cast<int>(physical_targets.size()) < used_count) {
      throw std::invalid_argument(
          "target_bits count (" + std::to_string(physical_targets.size()) +
          ") < circuit qubit count (" + std::to_string(used_count) +
          "); not enough target qubits");
    }
  } else if (!single_qubit_fidelities.empty()) {
    // 无 target_bits: 全芯片保真度 top-N
    physical_targets =
        select_best_single_qubits(single_qubit_fidelities, {}, used_count);
    if (static_cast<int>(physical_targets.size()) < used_count) {
      // 物理位不足以容纳所有逻辑位
      return {};
    }
  } else {
    // 无 target_bits 且无保真度数据
    return {};
  }

  // 按顺序配对: 第 order 个使用的逻辑位 -> 第 order 个物理位
  std::vector<int> mapping(logic_qubit_num, -1);
  for (int order = 0; order < used_count; ++order) {
    mapping[used_logical_qubits[order]] = physical_targets[order];
  }
  return mapping;
}

/**
 * @brief 诱导子图: 只保留两端均属于 target_bits 的耦合边, 同步过滤边保真度
 *
 * 用于 target_bits 非空时的路由前置处理: 在诱导子图上做映射路由,
 * 跳过 filter_low_fidelity 与 select_largest_component.
 *
 * @param coupling_list [in/out] 耦合边列表, 原地过滤为诱导子图
 * @param edge_fidelities [in/out] 边保真度, 与 coupling_list 同步过滤
 * @param target_bits 目标物理位集合
 */
void induce_target_subgraph(std::vector<std::pair<int, int>>& coupling_list,
                            std::vector<double>& edge_fidelities,
                            const std::vector<int>& target_bits) {
  std::unordered_set<int> target_set(target_bits.begin(), target_bits.end());
  std::vector<std::pair<int, int>> induced_edges;
  std::vector<double> induced_fids;
  induced_edges.reserve(coupling_list.size());
  induced_fids.reserve(coupling_list.size());
  for (size_t i = 0; i < coupling_list.size(); ++i) {
    const auto& [qubit_a, qubit_b] = coupling_list[i];
    if (target_set.count(qubit_a) && target_set.count(qubit_b)) {
      induced_edges.emplace_back(qubit_a, qubit_b);
      if (i < edge_fidelities.size()) {
        induced_fids.push_back(edge_fidelities[i]);
      }
    }
  }
  coupling_list = std::move(induced_edges);
  edge_fidelities = std::move(induced_fids);
}

}  // namespace

std::vector<std::shared_ptr<BaseOperation>> sabre_routing(
    const std::vector<std::shared_ptr<BaseOperation>>& gates_list,
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<double>& edge_fidelities,
    const std::vector<double>& single_qubit_fidelities,
    const std::string& layout_method, const std::vector<int>& target_bits,
    double fidelity_threshold, double fidelity_weight, int extension_size,
    double weight, double decay) {
  SABRE sabre(coupling_list, edge_fidelities, single_qubit_fidelities,
              layout_method, target_bits, fidelity_threshold, fidelity_weight,
              extension_size, weight, decay);
  sabre.execute(gates_list);
  return sabre.get_physical_gates();
}

std::vector<GateOperation> SABRE::all_single_qubit_mapping(
    const std::vector<GateOperation>& gate_ops,
    const std::vector<std::shared_ptr<Measure>>& measure_ops) {
  // target_bits 越界校验
  if (!target_bits_.empty()) {
    int max_valid_qubit = max_chip_qubit_;
    if (!single_qubit_fidelities_.empty()) {
      max_valid_qubit =
          std::max(max_valid_qubit,
                   static_cast<int>(single_qubit_fidelities_.size()) - 1);
    }
    for (int target_bit : target_bits_) {
      if (target_bit < 0 || target_bit > max_valid_qubit) {
        throw std::invalid_argument(
            "target_bit " + std::to_string(target_bit) + " out of range [0, " +
            std::to_string(max_valid_qubit) + "]");
      }
    }
  }
  // 调用方已保证电路全为单比特门; 按 target_bits 或全芯片保真度 top-N 建立映射
  auto mapping =
      build_single_qubit_mapping(gate_ops, measure_ops, target_bits_,
                                 single_qubit_fidelities_, logic_qubit_num_);
  if (mapping.empty()) {
    // 无 target_bits 且无保真度数据: identity映射
    // 校验芯片是否有足够物理比特
    int available_phys =
        single_qubit_fidelities_.empty()
            ? max_chip_qubit_ + 1
            : static_cast<int>(single_qubit_fidelities_.size());
    if (logic_qubit_num_ > available_phys) {
      throw std::invalid_argument(
          "Circuit requires " + std::to_string(logic_qubit_num_) +
          " qubits, but chip only has " + std::to_string(available_phys) +
          " available qubits");
    }
    logic2phy_.resize(logic_qubit_num_);
    std::iota(logic2phy_.begin(), logic2phy_.end(), 0);
    initial_l2p_ = logic2phy_;
    return gate_ops;
  }

  // 替换门的 targets 为物理位
  std::vector<GateOperation> routed_gate_ops;
  routed_gate_ops.reserve(gate_ops.size());
  for (auto gate : gate_ops) {
    for (int& target : gate.targets) {
      if (target >= 0 && target < static_cast<int>(mapping.size()) &&
          mapping[target] >= 0) {
        target = mapping[target];
      }
    }
    routed_gate_ops.push_back(std::move(gate));
  }
  logic2phy_ = std::move(mapping);
  initial_l2p_ = logic2phy_;
  return routed_gate_ops;
}

std::vector<int> SABRE::collect_phy_nodes() const {
  std::set<int> phy_node_set;

  // target_bits 已经先做过诱导子图过滤，剩余耦合边端点必然是其子集。
  if (!target_bits_.empty()) {
    phy_node_set.insert(target_bits_.begin(), target_bits_.end());
    return std::vector<int>(phy_node_set.begin(), phy_node_set.end());
  }

  // 无 target_bits 时，把耦合边端点和有效单比特保真度节点都纳入物理图。
  for (const auto& [qubit_a, qubit_b] : coupling_list_) {
    phy_node_set.insert(qubit_a);
    phy_node_set.insert(qubit_b);
  }
  for (size_t qubit = 0; qubit < single_qubit_fidelities_.size(); ++qubit) {
    if (single_qubit_fidelities_[qubit] > 0.0) {
      phy_node_set.insert(static_cast<int>(qubit));
    }
  }
  return std::vector<int>(phy_node_set.begin(), phy_node_set.end());
}

SABRE::SABRE(const std::vector<std::pair<int, int>>& coupling_list,
             const std::vector<double>& edge_fidelities,
             const std::vector<double>& single_qubit_fidelities,
             const std::string& layout_method,
             const std::vector<int>& target_bits, double fidelity_threshold,
             double fidelity_weight, int extension_size, double weight,
             double decay)
    : coupling_list_(coupling_list),
      edge_fidelities_(edge_fidelities),
      single_qubit_fidelities_(single_qubit_fidelities),
      fidelity_threshold_(
          fidelity_threshold < 0.0
              ? compute_adaptive_fidelity_threshold(edge_fidelities)
              : fidelity_threshold),
      extension_size_(extension_size),
      weight_(weight),
      decay_(decay),
      fidelity_weight_(fidelity_weight),
      layout_method_(layout_method),
      target_bits_(target_bits) {
  for (const auto& [qubit_a, qubit_b] : coupling_list_) {
    if (qubit_a < 0 || qubit_b < 0) {
      throw std::invalid_argument(
          "Physical coupling edge contains a negative qubit ID");
    }
  }

  // edge_fidelities 非空时必须与 coupling_list 一一对应，避免布局阶段越界。
  if (!edge_fidelities_.empty() &&
      edge_fidelities_.size() != coupling_list_.size()) {
    throw std::invalid_argument("edge_fidelities size (" +
                                std::to_string(edge_fidelities_.size()) +
                                ") does not match coupling_list size (" +
                                std::to_string(coupling_list_.size()) + ")");
  }

  // 保存原始芯片最大比特 ID
  max_chip_qubit_ = 0;
  for (const auto& edge : coupling_list_) {
    max_chip_qubit_ = std::max({max_chip_qubit_, edge.first, edge.second});
  }
  if (!single_qubit_fidelities_.empty()) {
    max_chip_qubit_ =
        std::max(max_chip_qubit_,
                 static_cast<int>(single_qubit_fidelities_.size()) - 1);
  }
  if (!target_bits_.empty()) {
    for (int target_bit : target_bits_) {
      if (target_bit < 0 || target_bit > max_chip_qubit_) {
        throw std::invalid_argument(
            "target_bit " + std::to_string(target_bit) + " out of range [0, " +
            std::to_string(max_chip_qubit_) + "]");
      }
    }
    // target_bits 非空: 诱导子图, 跳过保真度过滤。
    induce_target_subgraph(coupling_list_, edge_fidelities_, target_bits_);
  } else {
    // 无 target_bits: 先过滤低保真度边, 再保留所有物理连通分量。
    if (!edge_fidelities_.empty() && fidelity_threshold_ > 0.0) {
      ChipCalibration chip(coupling_list_, edge_fidelities_,
                           single_qubit_fidelities_);
      filter_low_fidelity(chip, fidelity_threshold_);
      coupling_list_ = chip.coupling_list;
      edge_fidelities_ = chip.edge_fidelities;
      single_qubit_fidelities_ = chip.single_qubit_fidelities;
    }
  }

  // 计算连通分量
  const std::vector<int> phy_nodes = collect_phy_nodes();
  phy_component_qubits_ =
      component_routing::split_phy_components(coupling_list_, phy_nodes);

  build_coupling_graph(coupling_list_, phy_nodes);
  init_distance_matrix();
}

void SABRE::execute(
    const std::vector<std::shared_ptr<BaseOperation>>& gates_list,
    const std::vector<int>& initial_l2p) {
  // 1. 分离 measure 门和普通门
  std::vector<std::shared_ptr<BaseOperation>> regular_gates;
  std::vector<std::shared_ptr<Measure>> measure_ops;

  for (const auto& op : gates_list) {
    if (op == nullptr) {
      throw std::invalid_argument(
          "SABRE routing does not accept null BaseOperation pointers");
    }
    if (op->name == "measure") {
      auto measure = std::dynamic_pointer_cast<Measure>(op);
      if (!measure) measure = std::make_shared<Measure>(op->targets);
      measure_ops.push_back(measure);
    } else if (op->name == "sync") {
      // sync不参与路由也不输出, 直接丢弃
      continue;
    } else {
      regular_gates.push_back(op);
    }
  }

  // 2. 转换为 GateOperation
  std::vector<GateOperation> gate_ops;
  gate_ops.reserve(regular_gates.size());
  for (const auto& op : regular_gates) {
    gate_ops.push_back(to_gate_operation(*op));
  }

  // 3. 逻辑位稠密化: 若编号有空缺则压缩为 0..N-1
  remap_ = densify_logical_qubits(gate_ops, measure_ops);
  // dense_count==0 则表示无空缺，不需要稠密化
  did_preprocess_ = (remap_.dense_count > 0);
  if (did_preprocess_) {
    logic_qubit_num_ = remap_.dense_count;
  }

  // 4. 未稠密时计算 logic_qubit_num_
  if (!did_preprocess_) {
    logic_qubit_num_ = get_qubit_num_from_ir(gate_ops);
    for (const auto& measure_op : measure_ops) {
      int qubit_count = measure_op->targets[0] + 1;
      if (qubit_count > logic_qubit_num_) logic_qubit_num_ = qubit_count;
    }
  }

  // 5. 无 Measure 时为所有逻辑位补充 Measure
  // TODO: 补充Measure门的操作应该在 parse 中处理
  if (measure_ops.empty()) {
    for (int i = 0; i < logic_qubit_num_; ++i) {
      measure_ops.push_back(std::make_shared<Measure>(std::vector<int>{i}));
    }
  }

  // 6. 全单比特门映射 / SABRE 路由
  // has_2q = 是否含双比特门: 全单比特门走直接映射
  bool has_2q = std::any_of(
      gate_ops.begin(), gate_ops.end(), [](const GateOperation& g) {
        return g.operation_type >= OperationType::DOUBLE_QUBIT_OPERATION;
      });
  std::vector<GateOperation> routed_gate_ops;
  // 调用方传入的 initial_l2p 按输入电路的逻辑位编号索引; 稠密化后需换成
  // 稠密索引。-1 表示该逻辑位未分配, 由路由阶段补位。
  std::vector<int> selected_initial_l2p;
  if (!initial_l2p.empty()) {
    selected_initial_l2p = did_preprocess_
                               ? densify_logical_mapping(remap_, initial_l2p)
                               : initial_l2p;
  }

  if (!has_2q && selected_initial_l2p.empty()) {
    // 全单比特门: 直接映射
    routed_gate_ops = all_single_qubit_mapping(gate_ops, measure_ops);
  } else {
    if (selected_initial_l2p.empty()) {
      if (phy_component_qubits_.size() == 1) {
        // 单个物理连通分量保持原有 VF2/DenseLayout 初始映射逻辑。
        if (layout_method_ == "vf2_layout") {
          selected_initial_l2p =
              vf2_layout_mapping(gate_ops, coupling_list_, edge_fidelities_,
                                 single_qubit_fidelities_, logic_qubit_num_);
        }
        if (selected_initial_l2p.empty()) {
          selected_initial_l2p = dense_layout_mapping(
              gate_ops, coupling_list_, edge_fidelities_,
              single_qubit_fidelities_, logic_qubit_num_, fidelity_weight_);
        }
      } else {
        // 多个物理连通分量 -> 分量级初始映射 + 原有 SABRE 路由。
        selected_initial_l2p =
            component_routing::build_component_initial_mapping(
                gate_ops, coupling_list_, edge_fidelities_,
                single_qubit_fidelities_, phy_component_qubits_,
                layout_method_, fidelity_weight_, logic_qubit_num_);
      }
    }
    routed_gate_ops = execute_routing(gate_ops, selected_initial_l2p);
  }

  const std::vector<int>& final_mapping = get_final_mapping();

  // 7. 转换为 BaseOperation
  phy_exe_gates_.clear();
  phy_exe_gates_.reserve(routed_gate_ops.size() + measure_ops.size());
  for (const auto& g : routed_gate_ops) {
    phy_exe_gates_.push_back(restore_base_operation(g));
  }

  // 8. 将 measure 门的逻辑位替换为物理位，保留原有 cbits
  for (const auto& measure_op : measure_ops) {
    int logic_q = measure_op->targets[0];
    int physical_q = (logic_q < static_cast<int>(final_mapping.size()))
                         ? final_mapping[logic_q]
                         : logic_q;
    phy_exe_gates_.push_back(std::make_shared<Measure>(
        std::vector<int>{physical_q}, measure_op->cbits));
  }

  // 9. 还原逻辑映射: 稠密逻辑位索引 → 原始逻辑位索引
  if (did_preprocess_) {
    logic2phy_ = restore_logical_mapping(remap_, logic2phy_);
    initial_l2p_ = restore_logical_mapping(remap_, initial_l2p_);
  }
}

void SABRE::init_distance_matrix() {
  const int INF = 1000000;
  // dist_ 按 ID 索引, 大小为 max_phy_qubit_id_+1
  int array_size = max_phy_qubit_id_ + 1;
  dist_.assign(array_size, std::vector<int>(array_size, INF));

  for (int start_node = 0; start_node < array_size; ++start_node) {
    if (adj_list_[start_node].empty()) continue;
    dist_[start_node][start_node] = 0;
    std::queue<int> q;
    q.push(start_node);
    // BFS main loop
    while (!q.empty()) {
      int curr = q.front();
      q.pop();
      // Traverse neighbors
      for (int neighbor : adj_list_[curr]) {
        // Update if shorter path found
        if (dist_[start_node][neighbor] > dist_[start_node][curr] + 1) {
          dist_[start_node][neighbor] = dist_[start_node][curr] + 1;
          q.push(neighbor);
        }
      }
    }
  }
}

void SABRE::build_coupling_graph(
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<int>& phy_nodes) {
  int max_q = 0;
  std::unordered_set<int> unique_qubits;
  for (const auto& edge : coupling_list) {
    max_q = std::max({max_q, edge.first, edge.second});
    unique_qubits.insert(edge.first);
    unique_qubits.insert(edge.second);
  }
  for (int phy : phy_nodes) {
    max_q = std::max(max_q, phy);
    unique_qubits.insert(phy);
  }
  // max_phy_qubit_id_: 用于按 ID 索引数组
  // (dist_/adj_list_/adj_matrix_/cur_l2p_/cur_p2l_)
  max_phy_qubit_id_ = max_q;
  // active_phy_qubit_num_: 活跃位数 (耦合图中出现的去重位数)
  active_phy_qubit_num_ = static_cast<int>(unique_qubits.size());

  int array_size = max_phy_qubit_id_ + 1;
  adj_list_.assign(array_size, {});
  adj_matrix_.assign(array_size, std::vector<bool>(array_size, false));

  for (const auto& edge : coupling_list) {
    int u = edge.first, v = edge.second;
    if (!adj_matrix_[u][v]) {
      adj_list_[u].push_back(v);
      adj_list_[v].push_back(u);
      adj_matrix_[u][v] = true;
      adj_matrix_[v][u] = true;
    }
  }
}

int SABRE::get_qubit_num_from_ir(
    const std::vector<GateOperation>& gates_list) const {
  int max_logic_id = -1;
  for (const auto& gate : gates_list) {
    for (int bit : gate.targets) {
      if (bit > max_logic_id) max_logic_id = bit;
    }
  }
  return max_logic_id + 1;
}

void SABRE::fill_unassigned_l2p() {
  int array_size = max_phy_qubit_id_ + 1;
  std::vector<bool> used_phy(array_size, false);
  for (int phy : cur_l2p_) {
    if (phy >= 0 && phy < array_size) used_phy[phy] = true;
  }

  // 收集已分配位的未使用邻居
  std::vector<int> neighbors;
  for (int phy : cur_l2p_) {
    if (phy < 0) continue;
    for (int neighbor : adj_list_[phy]) {
      if (!used_phy[neighbor]) neighbors.push_back(neighbor);
    }
  }
  std::sort(neighbors.begin(), neighbors.end());
  neighbors.erase(std::unique(neighbors.begin(), neighbors.end()),
                  neighbors.end());

  // 邻居优先, 其次是耦合图中任意有边的位
  std::vector<int> free_phy = neighbors;
  for (int phy = 0; phy < array_size; ++phy) {
    if (!used_phy[phy] && !adj_list_[phy].empty() &&
        std::find(free_phy.begin(), free_phy.end(), phy) ==
            free_phy.end()) {
      free_phy.push_back(phy);
    }
  }

  size_t next_free = 0;
  for (int& phy : cur_l2p_) {
    if (phy != -1) continue;
    phy = next_free < free_phy.size() ? free_phy[next_free++] : -1;
  }

  if (std::find(cur_l2p_.begin(), cur_l2p_.end(), -1) != cur_l2p_.end()) {
    throw std::runtime_error("Not enough physical qubits: need " +
                             std::to_string(logic_qubit_num_) +
                             " but chip has " + std::to_string(array_size));
  }
}

void SABRE::dijkstra_fallback(std::vector<GateOperation>& result) {
  constexpr int kInf = 1000000;

  // 第一步：在 front layer 中选物理距离最短的 2q 门
  Node* stuck_node = nullptr;
  int min_dist = kInf;
  for (auto* node : front_layer_) {
    if (node->bits.size() != 2) continue;
    int phy0 = cur_l2p_[node->bits[0]];
    int phy1 = cur_l2p_[node->bits[1]];
    int distance = dist_[phy0][phy1];
    if (distance < min_dist) {
      min_dist = distance;
      stuck_node = node;
    }
  }
  if (stuck_node == nullptr || min_dist >= kInf) {
    throw std::runtime_error(
        "SABRE routing stuck: front layer gates unreachable. "
        "The coupling graph may be disconnected after edge filtering.");
  }

  // 第二步：利用 BFS 距离矩阵重建最短路径（从终点反向回溯到起点）
  // 每步找一个到起点距离恰好少 1 的邻居，保证走的是最短路径
  int src_phy = cur_l2p_[stuck_node->bits[0]];  // 起点物理比特
  int dst_phy = cur_l2p_[stuck_node->bits[1]];  // 终点物理比特
  std::vector<int> path;
  int curr = dst_phy;
  while (dist_[src_phy][curr] > 0) {
    path.push_back(curr);
    for (int neighbor : adj_list_[curr]) {
      if (dist_[src_phy][neighbor] == dist_[src_phy][curr] - 1) {
        curr = neighbor;
        break;
      }
    }
  }
  std::reverse(path.begin(), path.end());
  // path = [n1, n2, ..., n_{D-1}, dst_phy]，即最短路径去掉起点 src_phy

  // 第三步：沿路径插入 SWAP（D-1 个，跳过最后一条边，只需相邻不需交换位置）
  // 每个 SWAP 使门比特的物理距离严格递减，D-1 步后必然相邻
  int prev_phy = src_phy;
  for (size_t i = 0; i + 1 < path.size(); i++) {
    int swap_from = prev_phy;
    int swap_to = path[i];
    result.push_back(GateOperation("swap", {swap_from, swap_to}, {},
                                   OperationType::DOUBLE_QUBIT_OPERATION,
                                   false));
    // 更新逻辑和物理映射（cur_l2p_ / cur_p2l_）
    int lq0 = cur_p2l_[swap_from];
    int lq1 = cur_p2l_[swap_to];
    if (lq0 >= 0) cur_l2p_[lq0] = swap_to;
    if (lq1 >= 0) cur_l2p_[lq1] = swap_from;
    std::swap(cur_p2l_[swap_from], cur_p2l_[swap_to]);
    prev_phy = swap_to;
  }
}

std::vector<GateOperation> SABRE::execute_routing(
    const std::vector<GateOperation>& gates_list,
    const std::vector<int>& initial_l2p) {
  if (logic_qubit_num_ <= 0) {
    logic_qubit_num_ = get_qubit_num_from_ir(gates_list);
  }
  if (!initial_l2p.empty()) {
    // 初始映射可能包含只被 measure 使用、未出现在门序列中的逻辑比特。
    logic_qubit_num_ =
        std::max(logic_qubit_num_, static_cast<int>(initial_l2p.size()));
  }

  // Node arena: all nodes owned here, stable pointers via reserve
  std::vector<Node> node_pool;
  node_pool.reserve(gates_list.size());

  // initialize logical to physical mapping
  // cur_l2p_: 大小 = logic_qubit_num_, 只包含有效逻辑位映射
  // cur_p2l_: 大小 = max_phy_qubit_id_+1, 按物理 ID 索引
  int array_size = max_phy_qubit_id_ + 1;
  if (initial_l2p.empty()) {
    // 优先分配在耦合图中有边的物理位，避免分配到孤立位导致路由卡死
    std::vector<int> graph_qubits;
    for (int i = 0; i < array_size; ++i) {
      if (!adj_list_[i].empty()) graph_qubits.push_back(i);
    }
    cur_l2p_.resize(logic_qubit_num_);
    for (int i = 0; i < logic_qubit_num_; ++i) {
      cur_l2p_[i] =
          (i < static_cast<int>(graph_qubits.size())) ? graph_qubits[i] : i;
    }
  } else {
    // -1 表示未分配; 其余物理位必须在范围内且互不重复
    std::vector<bool> used_phy(array_size, false);
    for (int logical = 0;
         logical < static_cast<int>(initial_l2p.size()); ++logical) {
      int phy = initial_l2p[logical];
      if (phy == -1) continue;
      if (phy < 0 || phy >= array_size) {
        throw std::invalid_argument(
            "initial_l2p[" + std::to_string(logical) + "] = " +
            std::to_string(phy) + " is outside the physical qubit range [0, " +
            std::to_string(max_phy_qubit_id_) + "]");
      }
      if (used_phy[phy]) {
        throw std::invalid_argument(
            "initial_l2p maps two logical qubits to the same physical qubit " +
            std::to_string(phy));
      }
      used_phy[phy] = true;
    }

    cur_l2p_ = initial_l2p;
    cur_l2p_.resize(logic_qubit_num_, -1);
    if (std::find(cur_l2p_.begin(), cur_l2p_.end(), -1) !=
        cur_l2p_.end()) {
      fill_unassigned_l2p();
    }
  }
  initial_l2p_ = cur_l2p_;

  // physical to logical mapping (-1 = physical qubit holds no logical qubit)
  cur_p2l_.assign(array_size, -1);
  for (int logical = 0; logical < logic_qubit_num_; ++logical) {
    if (cur_l2p_[logical] >= 0) {
      cur_p2l_[cur_l2p_[logical]] = logical;
    }
  }

  // list storing the latest node acting on each logical qubit
  std::vector<Node*> pre_nodes(logic_qubit_num_, nullptr);
  front_layer_.clear();
  std::vector<GateOperation> result;
  result.clear();
  result.reserve(gates_list.size() * 2);

  // Pre-allocate qubit-gate maps
  front_qubit_gate_map_.assign(logic_qubit_num_, {});
  extend_qubit_gate_map_.assign(logic_qubit_num_, {});

  // Pre-allocate temp_indegree buffer
  temp_indegree_.assign(gates_list.size(), -1);
  touched_indices_.clear();
  touched_indices_.reserve(extension_size_ * 4);

  for (const auto& gate : gates_list) {
    if (gate.name == "sync") {
      continue;
    }
    node_pool.emplace_back(gate);
    Node* node = &node_pool.back();
    node->index = (int)node_pool.size() - 1;
    int pre_number = 0;

    if (node->bits.size() == 1) {
      Node* pre_node = pre_nodes[node->bits[0]];
      if (pre_node != nullptr) {
        pre_node->attach.push_back(node);
      } else {
        // can execute in physical
        result.push_back(phy_gate(node->gate));
      }
    } else if (node->bits.size() == 2) {
      for (int bit : node->bits) {
        Node* pre_node = pre_nodes[bit];
        // add a edge from pre_node to node and add in-degree
        if (pre_node != nullptr) {
          auto it =
              std::find(pre_node->edges.begin(), pre_node->edges.end(), node);
          if (it == pre_node->edges.end()) {
            pre_node->edges.push_back(node);
            pre_number += 1;
          }
        }
      }
      // update pre_nodes
      for (int bit : node->bits) pre_nodes[bit] = node;

      node->pre_number = pre_number;
      // can execute in logical
      if (pre_number == 0) front_layer_.push_back(node);
    }
  }

  // The main process of the SABRE algorithm
  std::vector<double> decay_list(max_phy_qubit_id_ + 1, 1.0);
  int decay_cycle = 5;
  int decay_time = 0;
  // Safety limit: prevent infinite loops
  int max_iter = static_cast<int>(gates_list.size()) * 100 + 10000;
  int iter_count = 0;
  // LightSABRE: stuck detection + backtrack + Dijkstra fallback
  int swaps_since_progress = 0;
  int stuck_threshold = std::max(logic_qubit_num_ * 2, 20);
  std::vector<int> checkpoint_l2p = cur_l2p_;
  std::vector<int> checkpoint_p2l = cur_p2l_;
  size_t checkpoint_result_size = result.size();
  const int kInf = 1000000;

  while (!front_layer_.empty()) {
    decay_time += 1;
    // reset the decay parameters
    if (decay_time % decay_cycle == 0) {
      std::fill(decay_list.begin(), decay_list.end(), 1.0);
    }

    std::vector<Node*> exe_gate_list;
    for (auto* node : front_layer_) {
      // can execute in physical
      if (can_execute(node)) {
        exe_gate_list.push_back(node);
        result.push_back(phy_gate(node->gate));
        // the single qubit gate attached to the node
        for (auto* gate_node : node->attach) {
          if (gate_node == nullptr)
            throw std::invalid_argument("The attached gate is not a Node");
          result.push_back(phy_gate(gate_node->gate));
        }
      }
    }
    if (!exe_gate_list.empty()) {
      // Mark executed nodes for batch removal
      for (auto* node : exe_gate_list) {
        node->pre_number = -2;
      }
      front_layer_.erase(
          std::remove_if(front_layer_.begin(), front_layer_.end(),
                         [](const Node* n) { return n->pre_number == -2; }),
          front_layer_.end());
      // Process successors after removal
      for (auto* node : exe_gate_list) {
        for (auto* successor : node->edges) {
          successor->pre_number -= 1;
          if (successor->pre_number < 0)
            throw std::invalid_argument("The pre_number of node is < 0");
          if (successor->pre_number == 0) {
            front_layer_.push_back(successor);
          }
        }
      }
      std::fill(decay_list.begin(), decay_list.end(), 1.0);
      // save checkpoint after successful gate execution
      checkpoint_l2p = cur_l2p_;
      checkpoint_p2l = cur_p2l_;
      checkpoint_result_size = result.size();
      swaps_since_progress = 0;
    } else {
      // no gate can be executed, find the best swap
      obtain_swaps(candidate_swaps_);
      if (candidate_swaps_.empty()) {
        throw std::runtime_error(
            "SABRE routing stuck: no candidate SWAPs available. "
            "The coupling graph may be disconnected after edge filtering. "
            "Try lowering fidelity_threshold.");
      }
      // Iteration limit: prevent infinite loops from heuristic oscillation
      if (++iter_count > max_iter) {
        throw std::runtime_error(
            "SABRE routing stuck: exceeded max iterations (" +
            std::to_string(max_iter) +
            "). The circuit may be too complex for the current heuristic "
            "or the coupling graph may be problematic.");
      }

      // detect stuck and fall back to Dijkstra
      swaps_since_progress++;
      if (swaps_since_progress > stuck_threshold) {
        // Backtrack: restore state to last successful gate execution
        cur_l2p_ = checkpoint_l2p;
        cur_p2l_ = checkpoint_p2l;
        result.erase(result.begin() + checkpoint_result_size, result.end());
        swaps_since_progress = 0;
        // Dijkstra shortest path guarantees convergence
        dijkstra_fallback(result);
        continue;
      }

      std::pair<int, int> best_swap = {-1, -1};
      double best_score = 0;

      // calculate the base cost
      double base_cost;
      int actual_extend_size;
      heuristic_cost(cur_l2p_, base_cost, actual_extend_size);

      for (const auto& swap : candidate_swaps_) {
        double delta =
            delta_heuristic_cost(cur_l2p_, swap, actual_extend_size);

        double H_score = base_cost + delta;
        H_score = H_score *
                  std::max(decay_list[swap.first], decay_list[swap.second]);

        if (best_swap.first == -1 || H_score < best_score) {
          best_score = H_score;
          best_swap = swap;
        }
      }

      // update the current mapping (inline, no temp vector copy)
      int lq0 = cur_p2l_[best_swap.first];
      int lq1 = cur_p2l_[best_swap.second];
      if (lq0 >= 0) cur_l2p_[lq0] = best_swap.second;
      if (lq1 >= 0) cur_l2p_[lq1] = best_swap.first;
      std::swap(cur_p2l_[best_swap.first], cur_p2l_[best_swap.second]);

      // insert a swap gate
      result.push_back(
          GateOperation("swap", {best_swap.first, best_swap.second}, {},
                        OperationType::DOUBLE_QUBIT_OPERATION, false));
      decay_list[best_swap.first] += decay_;
      decay_list[best_swap.second] += decay_;
    }
  }

  // final mapping
  logic2phy_ = cur_l2p_;
  return result;
}

void SABRE::obtain_swaps(std::vector<std::pair<int, int>>& candidates) {
  candidates.clear();
  // Only enumerate edges adjacent to front-layer physical qubits
  for (const auto* node : front_layer_) {
    if (node->bits.size() == 1) continue;
    for (int bit : node->bits) {
      int phy = cur_l2p_[bit];
      for (int neighbor : adj_list_[phy]) {
        int u = std::min(phy, neighbor);
        int v = std::max(phy, neighbor);
        candidates.emplace_back(u, v);
      }
    }
  }
  // Remove duplicates
  std::sort(candidates.begin(), candidates.end());
  candidates.erase(std::unique(candidates.begin(), candidates.end()),
                   candidates.end());
}

GateOperation SABRE::phy_gate(const GateOperation& logic_gate) {
  // TODO: Measure, Reset, Barrier...
  std::vector<int> physical_targets;
  physical_targets.reserve(logic_gate.targets.size());
  for (int bit : logic_gate.targets) {
    physical_targets.push_back(cur_l2p_[bit]);
  }
  return GateOperation(logic_gate.name, std::move(physical_targets),
                       logic_gate.arg_value, logic_gate.operation_type,
                       logic_gate.hermitian);
}

void SABRE::heuristic_cost(const std::vector<int>& logic2phy, double& h_total,
                           int& e_count) {
  double h_basic = 0.0;
  double h_extend = 0.0;

  // Clear qubit-gate maps
  for (auto& v : front_qubit_gate_map_) v.clear();
  for (auto& v : extend_qubit_gate_map_) v.clear();

  // compute cost of front layer
  for (const auto* node : front_layer_) {
    int q0 = node->bits[0], q1 = node->bits[1];
    h_basic += dist_[logic2phy[q0]][logic2phy[q1]];
    front_qubit_gate_map_[q0].push_back(const_cast<Node*>(node));
    front_qubit_gate_map_[q1].push_back(const_cast<Node*>(node));
  }
  int f_count = (int)front_layer_.size();
  if (f_count > 0) h_basic /= f_count;

  // Lookahead extension set using flat BFS queue
  // Reset temp_indegree for previously touched nodes
  for (int idx : touched_indices_) temp_indegree_[idx] = -1;
  touched_indices_.clear();

  std::vector<Node*> bfs_queue;
  bfs_queue.reserve(extension_size_ + front_layer_.size());
  bfs_queue.insert(bfs_queue.end(), front_layer_.begin(), front_layer_.end());
  int queue_pos = 0;
  e_count = 0;

  while (e_count < extension_size_ && queue_pos < (int)bfs_queue.size()) {
    Node* node = bfs_queue[queue_pos++];
    for (auto* successor : node->edges) {
      int idx = successor->index;
      if (temp_indegree_[idx] == -1) {
        temp_indegree_[idx] = successor->pre_number;
        touched_indices_.push_back(idx);
      }
      if (--temp_indegree_[idx] == 0) {
        bfs_queue.push_back(successor);
        e_count++;
        int q0 = successor->bits[0], q1 = successor->bits[1];
        h_extend += dist_[logic2phy[q0]][logic2phy[q1]];
        extend_qubit_gate_map_[q0].push_back(successor);
        extend_qubit_gate_map_[q1].push_back(successor);
      }
    }
  }

  if (e_count > 0) h_extend /= e_count;

  h_total = h_basic + weight_ * h_extend;
}

double SABRE::delta_heuristic_cost(const std::vector<int>& old_l2p,
                                   const std::pair<int, int>& swap,
                                   int extend_size) {
  int logic_q0 = cur_p2l_[swap.first];
  int logic_q1 = cur_p2l_[swap.second];

  // Compute new physical position after swap without copying the mapping
  auto new_phy = [&](int logical_q) -> int {
    if (logical_q == logic_q0) return swap.second;
    if (logical_q == logic_q1) return swap.first;
    return old_l2p[logical_q];
  };

  // Compute delta for affected nodes in a qubit-gate map
  auto compute_delta =
      [&](const std::vector<std::vector<Node*>>& qubit_gate_map) {
        double delta = 0.0;
        // Process nodes involving logic_q0
        if (logic_q0 >= 0 && logic_q0 < (int)qubit_gate_map.size()) {
          for (const auto* node : qubit_gate_map[logic_q0]) {
            int q0 = node->bits[0], q1 = node->bits[1];
            delta += dist_[new_phy(q0)][new_phy(q1)] -
                     dist_[old_l2p[q0]][old_l2p[q1]];
          }
        }
        // Process nodes involving logic_q1, skip already counted
        if (logic_q1 >= 0 && logic_q1 < (int)qubit_gate_map.size()) {
          for (const auto* node : qubit_gate_map[logic_q1]) {
            if (node->bits[0] == logic_q0 || node->bits[1] == logic_q0)
              continue;
            int q0 = node->bits[0], q1 = node->bits[1];
            delta += dist_[new_phy(q0)][new_phy(q1)] -
                     dist_[old_l2p[q0]][old_l2p[q1]];
          }
        }
        return delta;
      };

  double delta_front = compute_delta(front_qubit_gate_map_);
  int f_count = (int)front_layer_.size();
  if (f_count > 0) delta_front /= f_count;

  double delta_extend = compute_delta(extend_qubit_gate_map_);
  delta_extend *= weight_;
  if (extend_size > 0) delta_extend /= extend_size;

  return delta_front + delta_extend;
}

}  // namespace qcos
