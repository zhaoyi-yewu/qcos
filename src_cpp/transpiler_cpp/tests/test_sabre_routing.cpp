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

#include <gtest/gtest.h>

#include <set>
#include <stdexcept>
#include <vector>

#include "mapping/component_routing.h"
#include "mapping/sabre_routing.h"

using namespace qcos;

namespace {

std::shared_ptr<BaseOperation> make_2q_gate(const std::string& name, int q0,
                                            int q1) {
  return std::make_shared<BaseOperation>(
      name, std::vector<int>{q0, q1}, std::vector<double>{},
      OperationType::DOUBLE_QUBIT_OPERATION);
}

std::shared_ptr<BaseOperation> make_1q_gate(const std::string& name, int q0) {
  return std::make_shared<BaseOperation>(
      name, std::vector<int>{q0}, std::vector<double>{},
      OperationType::SINGLE_QUBIT_OPERATION);
}

}  // namespace

TEST(SabreRouting, LinearTopology) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 2)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  EXPECT_GE(phys.size(), 1u);
}

TEST(SabreRouting, DisconnectedTopology) {
  // 非连通拓扑：{0,1} 和 {5,6,7} 两个分量
  // SABRE 应选择最大连通分量 {5,6,7} 进行路由
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {5, 6}, {6, 7}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  std::set<int> used_qubits;
  for (const auto& gate : phys) {
    for (int target : gate->targets) {
      used_qubits.insert(target);
    }
  }
  for (int qubit : used_qubits) {
    EXPECT_TRUE(qubit == 5 || qubit == 6 || qubit == 7)
        << "物理位 " << qubit << " 不在最大连通分量 {5,6,7} 中";
  }
}

TEST(SabreRouting, MultiplePhysicalComponents) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {2, 3}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 2, 3)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  int swap_count = 0;
  std::vector<std::pair<int, int>> physical_edges;
  for (const auto& gate : phys) {
    if (gate->name == "swap") {
      ++swap_count;
    } else if (gate->name == "cx" && gate->targets.size() == 2) {
      physical_edges.push_back({gate->targets[0], gate->targets[1]});
    }
  }
  EXPECT_EQ(swap_count, 0);
  ASSERT_EQ(physical_edges.size(), 2u);
  for (const auto& [qubit_a, qubit_b] : physical_edges) {
    bool valid_edge =
        (qubit_a == 0 && qubit_b == 1) || (qubit_a == 1 && qubit_b == 0) ||
        (qubit_a == 2 && qubit_b == 3) || (qubit_a == 3 && qubit_b == 2);
    EXPECT_TRUE(valid_edge);
  }

  const auto& initial_mapping = sabre.get_initial_mapping();
  ASSERT_EQ(initial_mapping.size(), 4u);
  std::set<int> first_component = {initial_mapping[0], initial_mapping[1]};
  std::set<int> second_component = {initial_mapping[2], initial_mapping[3]};
  EXPECT_TRUE((first_component == std::set<int>{0, 1} ||
               first_component == std::set<int>{2, 3}));
  EXPECT_TRUE((second_component == std::set<int>{0, 1} ||
               second_component == std::set<int>{2, 3}));
  EXPECT_NE(first_component, second_component);
}

TEST(SabreRouting, MultiplePhysicalTargetBits) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {2, 3}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 2, 3)};

  SABRE sabre(coupling_list, {}, {}, "vf2_layout", {0, 1, 2, 3});
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  int swap_count = 0;
  for (const auto& gate : phys) {
    if (gate->name == "swap") ++swap_count;
    for (int target : gate->targets) {
      EXPECT_TRUE(target == 0 || target == 1 || target == 2 || target == 3);
    }
  }
  EXPECT_EQ(swap_count, 0);
}

TEST(SabreRouting, LogicalComponentTooLargeForPhysicalComponents) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {2, 3}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 1, 2),
      make_2q_gate("cx", 2, 3)};

  SABRE sabre(coupling_list);
  EXPECT_THROW(sabre.execute(circuit), std::invalid_argument);
}

TEST(SabreRouting, MultipleLogicalComponentsInOnePhysicalComponent) {
  // 物理分量 {0,1} 放不下 4 个逻辑比特，两个逻辑分量应一起放入 {2,3,4,5}。
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {2, 3}, {3, 4}, {4, 5}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 2, 3)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);

  const auto& initial_mapping = sabre.get_initial_mapping();
  ASSERT_EQ(initial_mapping.size(), 4u);
  std::set<int> mapped_qubits(initial_mapping.begin(), initial_mapping.end());
  EXPECT_EQ(mapped_qubits, (std::set<int>{2, 3, 4, 5}));

  int swap_count = 0;
  for (const auto& gate : sabre.get_physical_gates()) {
    if (gate->name == "swap") ++swap_count;
  }
  EXPECT_EQ(swap_count, 0);
}

TEST(SabreRouting, ComponentAssignmentKeepsDeterministicOrderWithoutFidelity) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {10, 11}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_1q_gate("h", 2)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);

  const auto& mapping = sabre.get_initial_mapping();
  ASSERT_EQ(mapping.size(), 3u);
  EXPECT_EQ((std::set<int>{mapping[0], mapping[1]}), (std::set<int>{0, 1}));
  EXPECT_EQ(mapping[2], 10);
}

TEST(SabreRouting, ComponentRoutingKeepsLargestComponent) {
  // 电路能放入最大物理分量 {0,1,2,3} 时，即使其质量低也优先使用它。
  // 因为实际测试过程中，考虑连通分量的保真度，对效果影响不大。
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {10, 11}};
  std::vector<double> edge_fidelities = {0.50, 0.50, 0.50, 0.99};
  std::vector<double> single_fidelities(12, 0.0);
  single_fidelities[0] = 0.40;
  single_fidelities[1] = 0.41;
  single_fidelities[2] = 0.42;
  single_fidelities[3] = 0.43;
  single_fidelities[10] = 0.99;
  single_fidelities[11] = 0.99;

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_1q_gate("h", 2)};

  SABRE sabre(coupling_list, edge_fidelities, single_fidelities, "vf2_layout",
              {}, 0.0, 1.0, 20, 0.5, 0.001);
  sabre.execute(circuit);

  const auto& mapping = sabre.get_initial_mapping();
  ASSERT_EQ(mapping.size(), 3u);
  std::set<int> mapped_qubits(mapping.begin(), mapping.end());
  EXPECT_TRUE(mapped_qubits.count(10) == 0u);
  EXPECT_TRUE(mapped_qubits.count(11) == 0u);
  for (int physical : mapped_qubits) {
    EXPECT_GE(physical, 0);
    EXPECT_LE(physical, 3);
  }
}

TEST(ComponentRouting, RejectsDuplicatePhysicalQubitsAcrossComponents) {
  const std::vector<GateOperation> gate_ops = {
      GateOperation("h", {0}, {}, OperationType::SINGLE_QUBIT_OPERATION),
      GateOperation("h", {1}, {}, OperationType::SINGLE_QUBIT_OPERATION)};

  EXPECT_THROW(component_routing::build_component_initial_mapping(
                   gate_ops, {}, {}, {}, {{5}, {5}}, "vf2_layout", 0.5, 2),
               std::runtime_error);
}

TEST(ComponentRouting, RejectsEdgeFidelitySizeMismatch) {
  const std::vector<GateOperation> valid_gates = {
      GateOperation("h", {0}, {}, OperationType::SINGLE_QUBIT_OPERATION),
      GateOperation("h", {1}, {}, OperationType::SINGLE_QUBIT_OPERATION)};
  const std::vector<std::pair<int, int>> coupling_list = {{0, 1}};
  const std::vector<std::vector<int>> phy_sets = {{0, 1}};

  EXPECT_THROW(component_routing::build_component_initial_mapping(
                   valid_gates, coupling_list, {0.99, 0.99}, {}, phy_sets,
                   "vf2_layout", 0.5, 2),
               std::invalid_argument);
}

TEST(ComponentRouting, AssignsManySingletonComponents) {
  std::vector<GateOperation> gate_ops = {
      GateOperation("cx", {0, 1}, {}, OperationType::DOUBLE_QUBIT_OPERATION)};
  std::vector<std::pair<int, int>> coupling_list;
  std::vector<std::vector<int>> phy_sets;
  for (int component = 0; component < 20; ++component) {
    int qubit_a = component * 2;
    int qubit_b = qubit_a + 1;
    coupling_list.emplace_back(qubit_a, qubit_b);
    phy_sets.push_back({qubit_a, qubit_b});
    if (component > 0 && component < 19) {
      gate_ops.push_back(GateOperation("h", {component + 1}, {},
                                       OperationType::SINGLE_QUBIT_OPERATION));
    }
  }

  const std::vector<int> mapping =
      component_routing::build_component_initial_mapping(
          gate_ops, coupling_list, {}, {}, phy_sets, "vf2_layout", 0.5, 20);
  ASSERT_EQ(mapping.size(), 20u);
  const std::set<int> mapped_qubits(mapping.begin(), mapping.end());
  EXPECT_EQ(mapped_qubits.size(), 20u);
}

TEST(ComponentRouting, AssignsMultiAndSingletonComponents) {
  const std::vector<GateOperation> gate_ops = {
      GateOperation("cx", {0, 1}, {}, OperationType::DOUBLE_QUBIT_OPERATION),
      GateOperation("cx", {1, 2}, {}, OperationType::DOUBLE_QUBIT_OPERATION),
      GateOperation("h", {3}, {}, OperationType::SINGLE_QUBIT_OPERATION),
      GateOperation("h", {4}, {}, OperationType::SINGLE_QUBIT_OPERATION),
      GateOperation("h", {5}, {}, OperationType::SINGLE_QUBIT_OPERATION),
      GateOperation("h", {6}, {}, OperationType::SINGLE_QUBIT_OPERATION)};
  const std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {10, 11}, {11, 12}};
  const std::vector<std::vector<int>> phy_sets = {{0, 1, 2, 3}, {10, 11, 12}};

  const std::vector<int> mapping =
      component_routing::build_component_initial_mapping(
          gate_ops, coupling_list, {}, {}, phy_sets, "vf2_layout", 0.5, 7);

  ASSERT_EQ(mapping.size(), 7u);
  const std::set<int> mapped_qubits(mapping.begin(), mapping.end());
  EXPECT_EQ(mapped_qubits.size(), 7u);
}

TEST(ComponentRouting, BacktracksAcrossPhysicalCapacities) {
  std::vector<GateOperation> gate_ops;
  auto append_chain = [&gate_ops](int first, int last) {
    for (int qubit = first; qubit < last; ++qubit) {
      gate_ops.push_back(GateOperation("cx", {qubit, qubit + 1}, {},
                                       OperationType::DOUBLE_QUBIT_OPERATION));
    }
  };
  // 逻辑分量大小 5, 5, 4, 2 (共 16 个比特)
  append_chain(0, 4);
  append_chain(5, 9);
  append_chain(10, 13);
  append_chain(14, 15);

  std::vector<std::pair<int, int>> coupling_list;
  auto append_component = [&coupling_list](int first, int last) {
    for (int qubit = first; qubit < last; ++qubit) {
      coupling_list.emplace_back(qubit, qubit + 1);
    }
  };
  // 物理分量大小 6, 5, 5 (共 16 个比特): 贪心把第一个 5 比特逻辑分量放入
  // 6 比特物理分量后, 2 比特分量无处可放, 必须回溯才能得到解
  append_component(0, 5);
  append_component(10, 15);
  append_component(20, 24);

  const std::vector<std::vector<int>> phy_sets = {
      {0, 1, 2, 3, 4, 5}, {10, 11, 12, 13, 14}, {20, 21, 22, 23, 24}};

  const std::vector<int> mapping =
      component_routing::build_component_initial_mapping(
          gate_ops, coupling_list, {}, {}, phy_sets, "vf2_layout", 0.5, 16);

  ASSERT_EQ(mapping.size(), 16u);
  const std::set<int> mapped_qubits(mapping.begin(), mapping.end());
  EXPECT_EQ(mapped_qubits.size(), 16u);
  // 第一个 5 比特逻辑分量 (q0..q4) 必须和第二个 (q5..q9) 一样落在
  // 5 比特物理分量里, 而不是 6 比特分量
  std::set<int> first(mapping.begin(), mapping.begin() + 5);
  std::set<int> second(mapping.begin() + 5, mapping.begin() + 10);
  std::set<int> five_qubit_components[2] = {{10, 11, 12, 13, 14},
                                            {20, 21, 22, 23, 24}};
  EXPECT_TRUE(first == five_qubit_components[0] ||
              first == five_qubit_components[1]);
  EXPECT_TRUE(second == five_qubit_components[0] ||
              second == five_qubit_components[1]);
  EXPECT_NE(first, second);
  // 4 比特和 2 比特分量共用 6 比特物理分量
  for (int qubit = 10; qubit < 16; ++qubit) {
    EXPECT_GE(mapping[qubit], 0);
    EXPECT_LE(mapping[qubit], 5);
  }
}

TEST(SabreRouting, SparsePhysicalQubitIds) {
  std::vector<std::pair<int, int>> coupling_list = {{10, 11}, {20, 21}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 2, 3)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit);

  int swap_count = 0;
  for (const auto& gate : sabre.get_physical_gates()) {
    if (gate->name == "swap") {
      ++swap_count;
    } else if (gate->name == "cx" && gate->targets.size() == 2) {
      int q0 = gate->targets[0];
      int q1 = gate->targets[1];
      bool valid_edge = (q0 == 10 && q1 == 11) || (q0 == 11 && q1 == 10) ||
                        (q0 == 20 && q1 == 21) || (q0 == 21 && q1 == 20);
      EXPECT_TRUE(valid_edge);
    }
  }
  EXPECT_EQ(swap_count, 0);
}

TEST(SabreRouting, InitialLayoutUsesCircuitLogicalIds) {
  // 稀疏逻辑位: 电路只用 q0/q3, 传入的布局按电路逻辑位编号解释
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 3)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit, {3, 2, 1, 0});

  const auto& initial_mapping = sabre.get_initial_mapping();
  ASSERT_EQ(initial_mapping.size(), 4u);
  EXPECT_EQ(initial_mapping[0], 3);
  EXPECT_EQ(initial_mapping[1], -1);
  EXPECT_EQ(initial_mapping[2], -1);
  EXPECT_EQ(initial_mapping[3], 0);
}

TEST(SabreRouting, InitialLayoutFillsUnassignedEntries) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit, {-1, 1});

  const auto& initial_mapping = sabre.get_initial_mapping();
  ASSERT_EQ(initial_mapping.size(), 2u);
  EXPECT_EQ(initial_mapping[1], 1);
  std::set<int> mapped_qubits(initial_mapping.begin(), initial_mapping.end());
  EXPECT_EQ(mapped_qubits.count(-1), 0u);
  EXPECT_EQ(mapped_qubits.size(), 2u);
}

TEST(SabreRouting, InitialLayoutRejectsInvalidEntries) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1)};

  SABRE out_of_range(coupling_list);
  EXPECT_THROW(out_of_range.execute(circuit, {5, 0}),
               std::invalid_argument);

  SABRE duplicate(coupling_list);
  EXPECT_THROW(duplicate.execute(circuit, {0, 0}), std::invalid_argument);
}

TEST(SabreRouting, AllSingleQubitHonorsInitialLayout) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_1q_gate("h", 0), make_1q_gate("h", 1)};

  SABRE sabre(coupling_list);
  sabre.execute(circuit, {2, 0});

  const auto& final_mapping = sabre.get_final_mapping();
  ASSERT_EQ(final_mapping.size(), 2u);
  EXPECT_EQ(final_mapping[0], 2);
  EXPECT_EQ(final_mapping[1], 0);
  const auto& phys = sabre.get_physical_gates();
  ASSERT_GE(phys.size(), 2u);
  EXPECT_EQ(phys[0]->targets[0], 2);
  EXPECT_EQ(phys[1]->targets[0], 0);
}

TEST(SabreRouting, MultipleComponentsWithMeasureOnlyQubit) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {2, 3}, {5, 6}};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1),
      make_2q_gate("cx", 2, 3),
      std::make_shared<Measure>(std::vector<int>{4}),
  };

  SABRE sabre(coupling_list);
  sabre.execute(circuit);

  const auto& final_mapping = sabre.get_final_mapping();
  ASSERT_EQ(final_mapping.size(), 5u);
  std::set<int> mapped_qubits(final_mapping.begin(), final_mapping.end());
  EXPECT_EQ(mapped_qubits.size(), 5u);
  for (int physical : mapped_qubits) {
    EXPECT_TRUE(physical == 0 || physical == 1 || physical == 2 ||
                physical == 3 || physical == 5 || physical == 6);
  }
}

TEST(SabreRouting, EdgeFidelitySizeMismatchThrows) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}};
  std::vector<double> edge_fidelities = {0.99, 0.99};

  EXPECT_THROW(SABRE(coupling_list, edge_fidelities), std::invalid_argument);
}

TEST(SabreRouting, NegativeCouplingQubitThrows) {
  std::vector<std::pair<int, int>> coupling_list = {{-1, 0}};

  EXPECT_THROW(SABRE{coupling_list}, std::invalid_argument);
}

TEST(SabreRouting, FidelityAwareRouting) {
  // 线性拓扑 0-1-2-3，边 0-1 保真度低 (0.5)，其他边高 (0.99)
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}, {2, 3}};
  std::vector<double> edge_fidelities = {0.5, 0.99, 0.99};
  std::vector<double> single_qubit_fidelities = {0.99, 0.99, 0.99, 0.99};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1),
      make_2q_gate("cx", 1, 2),
  };

  // 阈值 0.8 应过滤掉边 0-1
  SABRE sabre(coupling_list, edge_fidelities, single_qubit_fidelities,
              "vf2_layout", {}, 0.8);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  EXPECT_GE(phys.size(), 2u);

  // 所有 cx 门不应使用被过滤的低保真度边 (0,1)
  for (const auto& gate : phys) {
    if (gate->name == "cx" && gate->targets.size() == 2) {
      int q0 = gate->targets[0], q1 = gate->targets[1];
      bool uses_filtered_edge = (q0 == 0 && q1 == 1) || (q0 == 1 && q1 == 0);
      EXPECT_FALSE(uses_filtered_edge) << "门使用了被过滤的低保真度边 (0,1)";
    }
  }
}

TEST(SabreRouting, FidelityWeightAffectsSinglePhysicalComponentLayout) {
  // 0-1 是高保真尾巴，{1,2,3} 是低保真三角形。
  // fidelity_weight=0 时 DenseLayout 以密度优先选择三角形；
  // fidelity_weight=1 时以保真度优先选择包含 q0 的候选子图。
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {3, 1}};
  std::vector<double> edge_fidelities = {0.99, 0.80, 0.80, 0.80};
  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1), make_2q_gate("cx", 1, 2)};

  SABRE density_layout(coupling_list, edge_fidelities, {}, "dense_layout", {},
                       0.0, 0.0);
  density_layout.execute(circuit);
  const std::vector<int> density_mapping =
      density_layout.get_initial_mapping();
  std::set<int> density_qubits(density_mapping.begin(), density_mapping.end());
  EXPECT_EQ(density_qubits, (std::set<int>{1, 2, 3}));

  SABRE fidelity_layout(coupling_list, edge_fidelities, {}, "dense_layout", {},
                        0.0, 1.0);
  fidelity_layout.execute(circuit);
  const std::vector<int> fidelity_mapping =
      fidelity_layout.get_initial_mapping();
  std::set<int> fidelity_qubits(fidelity_mapping.begin(),
                                fidelity_mapping.end());
  EXPECT_EQ(fidelity_qubits, (std::set<int>{0, 1, 2}));
}

// 多比特门 + target_bits + 编号空缺: cx q[0],q[3], target_bits=[1,2]
// 稠密化前 SABRE 需 4 个物理位(编号空间), 诱导子图仅 2 节点 -> 失败
// 稠密化后 logic_qubit_num_=2, 诱导子图 2 节点, 路由成功
TEST(SabreRouting, MultiQubitTargetBitsWithHoles) {
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 5}, {5, 6}, {6, 7}};
  std::vector<double> edge_fidelities(7, 0.99);
  std::vector<double> single_fids = {0.90, 0.92, 0.99, 0.95,
                                     0.88, 0.97, 0.91, 0.89};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 3),
      make_1q_gate("h", 0),
  };

  SABRE sabre(coupling_list, edge_fidelities, single_fids, "vf2_layout",
              {1, 2});
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  // cx + h + 2 measures
  ASSERT_EQ(phys.size(), 4u);
  for (const auto& gate : phys) {
    for (int target : gate->targets) {
      EXPECT_TRUE(target == 1 || target == 2)
          << "物理位 " << target << " 不在 target_bits {1,2} 中";
    }
  }

  const auto& mapping = sabre.get_final_mapping();
  ASSERT_EQ(mapping.size(), 4u);
  EXPECT_EQ(mapping[0], 1);
  EXPECT_EQ(mapping[1], -1);
  EXPECT_EQ(mapping[2], -1);
  EXPECT_EQ(mapping[3], 2);
}

// 全单比特门 + 编号空缺 + 无 target_bits + 保真度: 自动选 top-N 保真度位
TEST(SabreRouting, SingleQubitHolesAutoFidelity) {
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 5}, {5, 6}, {6, 7}};
  std::vector<double> edge_fidelities(7, 0.99);
  std::vector<double> single_fids = {0.90, 0.92, 0.99, 0.95,
                                     0.88, 0.97, 0.91, 0.89};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_1q_gate("h", 0),
      make_1q_gate("h", 3),
  };

  SABRE sabre(coupling_list, edge_fidelities, single_fids);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  std::set<int> used_phys;
  for (const auto& gate : phys) {
    for (int target : gate->targets) {
      used_phys.insert(target);
    }
  }
  EXPECT_EQ(used_phys.count(2), 1u);
  EXPECT_EQ(used_phys.count(5), 1u);
  EXPECT_EQ(used_phys.size(), 2u);

  const auto& mapping = sabre.get_final_mapping();
  ASSERT_EQ(mapping.size(), 4u);
  EXPECT_EQ(mapping[0], 2);
  EXPECT_EQ(mapping[1], -1);
  EXPECT_EQ(mapping[2], -1);
  EXPECT_EQ(mapping[3], 5);
}

// 全单比特门 + 编号空缺 + target_bits: 映射到指定物理位
TEST(SabreRouting, SingleQubitHolesWithTargetBits) {
  std::vector<std::pair<int, int>> coupling_list = {
      {0, 1}, {1, 2}, {2, 3}, {3, 4}, {4, 5}, {5, 6}, {6, 7}};
  std::vector<double> edge_fidelities(7, 0.99);
  std::vector<double> single_fids = {0.90, 0.92, 0.99, 0.95,
                                     0.88, 0.97, 0.91, 0.89};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_1q_gate("h", 0),
      make_1q_gate("h", 3),
  };

  SABRE sabre(coupling_list, edge_fidelities, single_fids, "vf2_layout",
              {5, 7});
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  std::set<int> used_phys;
  for (const auto& gate : phys) {
    for (int target : gate->targets) {
      used_phys.insert(target);
    }
  }
  EXPECT_EQ(used_phys.count(5), 1u);
  EXPECT_EQ(used_phys.count(7), 1u);
  EXPECT_EQ(used_phys.size(), 2u);

  const auto& mapping = sabre.get_final_mapping();
  ASSERT_EQ(mapping.size(), 4u);
  EXPECT_EQ(mapping[0], 5);
  EXPECT_EQ(mapping[1], -1);
  EXPECT_EQ(mapping[2], -1);
  EXPECT_EQ(mapping[3], 7);
}

// 无编号空缺的回归测试: 确保稠密化不影响正常电路
TEST(SabreRouting, NoHolesRegression) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<double> edge_fidelities = {0.99, 0.99};
  std::vector<double> single_fids = {0.99, 0.99, 0.99};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_2q_gate("cx", 0, 1),
      make_1q_gate("h", 0),
  };

  SABRE sabre(coupling_list, edge_fidelities, single_fids);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();
  EXPECT_GE(phys.size(), 1u);

  const auto& mapping = sabre.get_final_mapping();
  ASSERT_EQ(mapping.size(), 2u);
  for (int val : mapping) {
    EXPECT_GE(val, 0) << "无空缺电路不应有 -1 映射";
  }
}

// 全单比特门, 逻辑比特数超过耦合图比特数, 但有保真度数据覆盖全部芯片比特
// 芯片有 8 比特 (single_fids 8 个), 耦合图只有 3 比特 {0,1,2}
// 电路用 5 比特 -> identity 回退, single_fids.size()=8 >= 5 -> 通过
TEST(SabreRouting, SingleQubitExceedsCouplingWithFidelity) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<double> edge_fidelities = {0.99, 0.99};
  std::vector<double> single_fids = {0.99, 0.99, 0.99, 0.99,
                                     0.99, 0.99, 0.99, 0.99};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_1q_gate("h", 0), make_1q_gate("h", 1), make_1q_gate("h", 2),
      make_1q_gate("h", 3), make_1q_gate("h", 4),
  };

  SABRE sabre(coupling_list, edge_fidelities, single_fids);
  sabre.execute(circuit);
  const auto& phys = sabre.get_physical_gates();

  // 5 个 h 门 + 5 个自动 measure = 10 个输出门
  EXPECT_EQ(phys.size(), 10u);

  // identity 映射: 逻辑 i -> 物理 i
  const auto& mapping = sabre.get_final_mapping();
  ASSERT_EQ(mapping.size(), 5u);
  for (int i = 0; i < 5; ++i) {
    EXPECT_EQ(mapping[i], i) << "逻辑 " << i << " 应映射到物理 " << i;
  }
}

// 全单比特门, 逻辑比特数超过芯片比特数 (无保真度数据)
// 耦合图只有 3 比特 {0,1,2}, max_chip_qubit_ = 2, 电路用 5 比特
// 无保真度数据: available_phys = max_chip_qubit_+1 = 3 < 5 -> 抛异常
TEST(SabreRouting, SingleQubitExceedsChipNoFidelity) {
  std::vector<std::pair<int, int>> coupling_list = {{0, 1}, {1, 2}};
  std::vector<double> edge_fidelities = {0.99, 0.99};

  std::vector<std::shared_ptr<BaseOperation>> circuit = {
      make_1q_gate("h", 0), make_1q_gate("h", 1), make_1q_gate("h", 2),
      make_1q_gate("h", 3), make_1q_gate("h", 4),
  };

  SABRE sabre(coupling_list, edge_fidelities);
  EXPECT_THROW(sabre.execute(circuit), std::invalid_argument);
}
