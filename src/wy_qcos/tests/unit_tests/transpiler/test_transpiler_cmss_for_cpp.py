#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
#     EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

import pytest

try:
    from wy_qcos.transpiler.cmss.transpiler_cmss_for_cpp import (
        TranspilerHighPerformanceCmss,
    )
except ModuleNotFoundError:
    pytest.skip(
        "high performance C++ extension not available",
        allow_module_level=True,
    )

SIMPLE_DATA = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[1];
creg c[1];
h q[0];
h q[0];
x q[0];
rx(1) q[0];
measure q->c;
"""

TWO_QUBIT_DATA = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
creg c[2];
h q[0];
cx q[0], q[1];
measure q->c;
"""


class TestTranspilerHighPerformanceCmss:
    def test_enable_transpiler_defaults_to_true(self):
        """enable_transpiler 默认开启, 并暴露在 options/schema/metadata 中."""
        transpiler = TranspilerHighPerformanceCmss()
        assert transpiler.transpiler_options["enable_transpiler"] is True
        schema_keys = {
            getattr(key, "schema", key)
            for key in transpiler.transpiler_options_schema
        }
        assert "enable_transpiler" in schema_keys
        metadata = transpiler.get_transpiler_options_metadata()
        assert "enable_transpiler" in metadata

    def test_transpile_skips_core_logic_when_transpiler_disabled(self):
        """enable_transpiler=False 时跳过核心逻辑并透传 parse 结果."""
        transpiler = TranspilerHighPerformanceCmss(enable_transpiler=False)
        parse_result = transpiler.parse({"000": SIMPLE_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert all(
            actual is expected
            for actual, expected in zip(basis_gate_list, ir_ops)
        )
        assert mapping_dict is None
        assert final_layout_dict is None

    def test_transpile_skips_core_logic_via_update_transpiler_options(self):
        """运行时通过 update_transpiler_options 关闭转译器同样生效."""
        transpiler = TranspilerHighPerformanceCmss()
        transpiler.update_transpiler_options({"enable_transpiler": False})
        parse_result = transpiler.parse({"000": SIMPLE_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert all(
            actual is expected
            for actual, expected in zip(basis_gate_list, ir_ops)
        )
        assert mapping_dict is None
        assert final_layout_dict is None

    def test_transpile_skip_keeps_multi_circuit_order(self):
        """关闭转译器时多电路解析结果按原始顺序拼接透传."""
        transpiler = TranspilerHighPerformanceCmss(enable_transpiler=False)
        src_code_info = {
            "000": SIMPLE_DATA,
            "111": SIMPLE_DATA,
        }
        parse_result = transpiler.parse(src_code_info)
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        expected_ops = [
            operation
            for _, (_, ir_ops) in parse_result.items()
            for operation in ir_ops
        ]
        assert len(basis_gate_list) == len(expected_ops)
        assert all(
            actual is expected
            for actual, expected in zip(basis_gate_list, expected_ops)
        )
        assert mapping_dict is None
        assert final_layout_dict is None

    def test_transpile_skip_returns_target_bits_layout(self):
        """关闭转译器且指定 target_bits 时返回直通 final_layout_dict."""
        transpiler = TranspilerHighPerformanceCmss(enable_transpiler=False)
        transpiler.update_transpiler_options({"target_bits": [9]})
        parse_result = transpiler.parse({"000": SIMPLE_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert all(
            actual is expected
            for actual, expected in zip(basis_gate_list, ir_ops)
        )
        assert mapping_dict is None
        assert final_layout_dict == {"000": {0: 9}}

    def test_transpile_skip_target_bits_maps_by_index(self):
        """直通布局按逻辑比特索引逐一映射到 target_bits 物理比特."""
        transpiler = TranspilerHighPerformanceCmss(enable_transpiler=False)
        transpiler.update_transpiler_options({"target_bits": [3, 5]})
        parse_result = transpiler.parse({"job-0": TWO_QUBIT_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert mapping_dict is None
        assert final_layout_dict == {"job-0": {0: 3, 1: 5}}

    def test_transpile_skip_empty_target_bits_keeps_layout_none(self):
        """关闭转译器且 target_bits 为空时 final_layout_dict 仍为 None."""
        transpiler = TranspilerHighPerformanceCmss(enable_transpiler=False)
        transpiler.update_transpiler_options({"target_bits": []})
        parse_result = transpiler.parse({"000": SIMPLE_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert mapping_dict is None
        assert final_layout_dict is None

    def test_transpile_skip_target_bits_via_update_transpiler_options(self):
        """运行时同时关闭转译器并设置 target_bits 同样返回直通布局."""
        transpiler = TranspilerHighPerformanceCmss()
        transpiler.update_transpiler_options({
            "enable_transpiler": False,
            "target_bits": [4, 2],
        })
        parse_result = transpiler.parse({"111": TWO_QUBIT_DATA})
        basis_gate_list, mapping_dict, final_layout_dict = (
            transpiler.transpile(parse_result, [])
        )
        ir_ops = list(parse_result.values())[0][1]
        assert len(basis_gate_list) == len(ir_ops)
        assert mapping_dict is None
        assert final_layout_dict == {"111": {0: 4, 1: 2}}
