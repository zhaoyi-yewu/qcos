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

#pragma once

#include <string>
#include <utility>
#include <vector>

#include "circuit/gate_operation.h"

// 多连通分量映射算法单独放在 component_routing 命名空间中，
// 避免与通用 mapping 工具函数重名，并让公共入口更清晰。
namespace qcos::component_routing {

/**
 * @brief 将物理耦合图拆分为多个连通分量
 *
 * 耦合边按无向边处理；phy_nodes 用于补充可能不在任何耦合边中的
 * 孤立物理比特。每个连通分量内部按 qubit ID 升序排列，分量之间也按
 * 最小 qubit ID 升序排列，保证结果确定。
 *
 * @param coupling_list 物理耦合边列表。
 * @param phy_nodes 额外物理比特，可包含孤立比特。
 * @return 每个物理连通分量对应的 qubit 列表。
 */
std::vector<std::vector<int>> split_phy_components(
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<int>& phy_nodes = {});

/**
 * @brief 在多个物理连通分量上构建初始逻辑到物理映射
 *
 * 先根据电路交互图拆分逻辑连通分量，再按容量把每个逻辑分量完整分配到
 * 某个物理连通分量中；随后对每个物理分量分别执行 VF2/DenseLayout
 * 局部布局，并把局部映射合并为全局 initial_l2p。由于每个 2q 门的两个
 * 逻辑比特总在同一个逻辑分量内，该逻辑分量整体放入一个物理分量。
 *
 * @param gate_ops 逻辑门序列，targets 已经是稠密逻辑比特 ID。
 * @param coupling_list 过滤或 target 诱导后的物理耦合边。
 * @param edge_fidelities 与 coupling_list 对齐的边保真度。
 * @param single_qubit_fidelities 按物理 qubit ID 索引的单比特保真度。
 * @param phy_sets 物理耦合图的连通分量列表。
 * @param layout_method 初始布局方法，支持 vf2_layout/dense_layout。
 * @param fidelity_weight DenseLayout 的保真度权重。
 * @param logic_qubit_num 逻辑比特总数，包含未被门使用但被 measure
 *                          使用的比特。
 * @return 全局初始映射，索引为逻辑比特，值为物理比特。
 * @throw std::invalid_argument 当边保真度长度与耦合边不一致，或逻辑
 *         连通分量无法分配到物理连通分量组合。
 */
std::vector<int> build_component_initial_mapping(
    const std::vector<GateOperation>& gate_ops,
    const std::vector<std::pair<int, int>>& coupling_list,
    const std::vector<double>& edge_fidelities,
    const std::vector<double>& single_qubit_fidelities,
    const std::vector<std::vector<int>>& phy_sets,
    const std::string& layout_method, double fidelity_weight,
    int logic_qubit_num);

}  // namespace qcos::component_routing
