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
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Dynamical decoupling (DD).

Inserts echo pulse sequences (XY4 or CPMG) into idle windows between
gates on qubits, suppressing decoherence during idle periods.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
from schema import Optional, Or

from wy_qcos.common.cmss.quantum_circuit import QuantumCircuit
from wy_qcos.common.cmss.gate_operation import GateOperation
from wy_qcos.common.cmss.base_operation import BaseOperation, OperationType
from wy_qcos.common.cmss.delay import Delay
from wy_qcos.qem.mitigation_base import MitigationBase

logger = logging.getLogger(__name__)

# Canonical dynamical-decoupling pulse sequences (axis labels).  These
# match the sequences offered by mitiq (mitiq/dd/dd_sequences.py) so that
# results are directly comparable.  "x"/"y" are echoed as single-qubit
# pi-pulses; an even-length sequence is a net identity (XY4, XY8) which
# refocuses dephasing without changing the logical state.
XY4_PULSES = ["x", "y", "x", "y"]
CPMG_PULSES = ["x", "x"]
XX_PULSES = ["x", "x"]
YY_PULSES = ["y", "y"]
XY8_PULSES = ["x", "y", "x", "y", "y", "x", "y", "x"]
XXYX_PULSES = ["x", "x", "y", "x"]

# Supported named sequences (alias -> canonical pulse list).
_DD_SEQUENCES: dict[str, list[str]] = {
    "XX": XX_PULSES,
    "YY": YY_PULSES,
    "CPMG": CPMG_PULSES,
    "XY4": XY4_PULSES,
    "XY8": XY8_PULSES,
    "XXYX": XXYX_PULSES,
}

# Minimum delay duration (SECONDS) a device will accept. Superconducting
# backends reject sub-grid delays — quafu parses the ``delay(duration)``
# QASM argument in seconds and raises "delay duration has reached the
# hardeare limit" for delays below its hardware grid. 1e-9 (1ns) is the
# default grid; fieldqkit uses an even finer 0.1ns grid (GRID_NS=0.1 ->
# 1e-10s). Every free-evolution delay emitted by generate_dd_sequence is
# quantised up to the configured ``delay_grid`` (defaulting to this value);
# windows too small to fit grid-sized delays are skipped.
MIN_DELAY_DURATION = 1e-9


def udd_pulses(n: int) -> list[str]:
    """Build the n-th-order Uhrig DD pulse-axis sequence.

    The Uhrig sequence places n pulses at times ``t_k = t * sin^2(k*pi /
    (2*(n+1)))`` for ``k = 1..n``.  The *axis* pattern alternates y/x to
    suppress dephasing to n-th order; this implementation follows the
    convention used by mitiq (y-axis for odd n, x/y alternation otherwise).

    Args:
        n: Order of the UDD sequence (number of pulses), ``n >= 1``.

    Returns:
        List of ``n`` pulse-axis labels ("x"/"y").

    Raises:
        ValueError: If ``n < 1``.
    """
    if n < 1:
        raise ValueError(f"UDD order must be >= 1, got {n}")
    # mitiq uses Y for odd n, X/Y alternating for even n; we follow the same
    # axis choice so the timing (set by generate_dd_sequence below) is the
    # distinguishing feature.
    if n % 2 == 1:
        return ["y"] * n
    return [("y" if i % 2 == 0 else "x") for i in range(n)]


def _make_gate(name: str, qubit: int) -> GateOperation:
    """Create a single-qubit gate operation."""
    return GateOperation(
        name,
        targets=[qubit],
        operation_type=OperationType.SINGLE_QUBIT_OPERATION.value,
    )


def detect_idle_windows(
    operations: list[BaseOperation],
    num_qubits: int,
    gate_times: dict[str, float],
    include_trailing: bool = False,
) -> dict[int, list[dict[str, float]]]:
    """Detect idle windows for each qubit.

    Walks the circuit building a per-qubit timeline (mitiq's approach):
    each qubit's clock advances when one of its gates runs; the gap
    between the previous gate's end and the next gate's start is an idle
    window.  ``barrier``/``sync`` act as global alignment points (all
    clocks jump to the latest), matching how hardware schedules them.

    Args:
        operations: List of gate operations in the circuit.
        num_qubits: Number of qubits.
        gate_times: Mapping from gate name to duration in seconds.
        include_trailing: Also emit the idle window from each qubit's
            last gate up to the circuit end (max clock).  mitiq only
            fills idle time *before* a measurement, so the default is
            ``False`` for backwards compatibility.

    Returns:
        Dict mapping qubit index to list of idle windows, each with
        "start" and "duration" keys.
    """
    current_time = [0.0] * num_qubits
    idle_windows: dict[int, list[dict[str, float]]] = {
        q: [] for q in range(num_qubits)
    }

    for op in operations:
        if op.name in ("measure", "reset"):
            continue
        # barrier/sync align all qubit clocks to the latest, a global
        # scheduling point (no idle window recorded across the barrier).
        if op.name in ("sync", "barrier"):
            if op.targets:
                latest = max(current_time[q] for q in op.targets)
                for q in op.targets:
                    current_time[q] = latest
            else:
                latest = max(current_time)
                current_time = [latest] * num_qubits
            continue
        if not op.targets:
            continue

        gate_duration = gate_times.get(op.name, gate_times.get("default", 0.0))
        start = max(current_time[q] for q in op.targets)

        for q in op.targets:
            gap = start - current_time[q]
            if gap > 0:
                idle_windows[q].append({
                    "start": current_time[q],
                    "duration": gap,
                })
            current_time[q] = start + gate_duration

    if include_trailing:
        end = max(current_time)
        for q in range(num_qubits):
            trailing = end - current_time[q]
            if trailing > 1e-9:
                idle_windows[q].append({
                    "start": current_time[q],
                    "duration": trailing,
                })

    return idle_windows


def _quantize_delay(duration: float, grid: float) -> float:
    """Round a delay duration up to the next multiple of ``grid``.

    Hardware rejects delays below its minimum time grid (quafu raises
    ``delay duration has reached the hardeare limit`` for sub-grid
    delays). Quantising to the grid guarantees every emitted delay is
    representable on the device.
    """
    if grid <= 0:
        return duration
    n = max(1, int(round(duration / grid)))
    return n * grid


def generate_dd_sequence(
    idle_duration: float,
    sequence: str,
    gate_times: dict[str, float],
    qubit: int,
    *,
    max_blocks: int | None = 1,
) -> list[BaseOperation]:
    """Generate a DD pulse sequence filling an idle window.

    The window is bookended by free-evolution delays, with the pulse axes
    determined by the chosen ``sequence``.  Named sequences (XX, YY, CPMG,
    XY4, XY8, XXYX) distribute their pulses at *equal* spacing (CPMG
    convention); ``UDDn`` uses the Uhrig non-uniform spacing
    ``t_k = sin^2(k*pi/(2*(n+1)))``, which suppresses dephasing to n-th
    order.

    When ``max_blocks`` is ``None`` or an int ``> 1`` and the window is
    large enough, the pulse sequence is repeated to fill the window with
    as many blocks as fit (mitiq ``repeated_rule`` / fieldqkit
    ``n_dd = idle // (t1g*seq_len)``).  More pulses in a long idle window
    means stronger decoherence suppression; the single-block case
    (``max_blocks == 1``) is the legacy behaviour.  UDD uses non-uniform
    spacing and is never repeated.

    Each free-evolution delay is quantised to the device's minimum delay
    grid (``gate_times["delay_grid"]``, default ``MIN_DELAY_DURATION``).
    A window that cannot fit its pulses plus grid-sized delays is
    skipped (returns ``[]``) rather than emitting sub-grid delays that
    the hardware rejects.

    Args:
        idle_duration: Duration of the idle window in seconds.
        sequence: One of "XX", "YY", "CPMG", "XY4", "XY8", "XXYX", or
            "UDD<n>" (e.g. "UDD8") for n-th-order Uhrig DD.
        gate_times: Gate duration mapping; uses "x" or "default".
            Optional "delay_grid" sets the hardware minimum delay grid.
        qubit: Target qubit index.
        max_blocks: Maximum number of sequence-block repetitions.
            ``1`` (default) = single block (legacy behaviour).
            ``None`` = fill the window with as many blocks as fit.
            An int ``> 1`` enables multi-block fill, capped at the value.

    Returns:
        List of operations (Delay + pi-pulses) spanning the window, or
        an empty list if the window is too short to hold the pulses.
    """
    pulses = _resolve_sequence(sequence)
    n = len(pulses)
    pulse_duration = gate_times.get("x", gate_times.get("default", 8e-8))
    total_pulse_time = n * pulse_duration
    # Hardware minimum delay grid. Sub-grid delays are rejected by quafu
    # with "delay duration has reached the hardeare limit".
    delay_grid = gate_times.get("delay_grid", MIN_DELAY_DURATION)

    if idle_duration <= total_pulse_time:
        return []

    is_udd = sequence.upper().startswith("UDD")

    # Decide how many sequence blocks to repeat.  UDD spacing is
    # non-uniform and is not repeated.  For uniform sequences, one block
    # occupies at least n pulses + (n+1) grid delays; fit as many as the
    # window allows, capped by max_blocks.
    if is_udd or max_blocks == 1:
        n_blocks = 1
    else:
        block_min = total_pulse_time + (n + 1) * delay_grid
        if block_min <= 0:
            n_blocks = 1
        else:
            n_blocks = max(1, int(idle_duration // block_min))
            if max_blocks is not None:
                n_blocks = min(n_blocks, int(max_blocks))

    total_pulses = n * n_blocks
    all_pulse_time = total_pulses * pulse_duration
    full_pulses = pulses * n_blocks

    # Pulse *centres* relative to window start, as a fraction of the
    # total window.  Equal spacing for named sequences (over all pulses
    # of all blocks); Uhrig spacing for UDD (single block only).
    if is_udd:
        order = n
        centres_frac = [
            (np.sin(np.pi * k / (2 * (order + 1)))) ** 2
            for k in range(1, order + 1)
        ]
    else:
        centres_frac = [(k + 0.5) / total_pulses for k in range(total_pulses)]

    # Convert centre fractions to absolute times within the window, then
    # interleave Delay + pulse so the emitted op stream reproduces them.
    centres = [c * idle_duration for c in centres_frac]
    raw_delays: list[float] = []
    prev_edge = 0.0
    for k in range(total_pulses):
        pulse_start = centres[k] - pulse_duration / 2.0
        pre_delay = pulse_start - prev_edge
        raw_delays.append(max(0.0, pre_delay))
        prev_edge = pulse_start + pulse_duration
    trailing = idle_duration - prev_edge
    raw_delays.append(max(0.0, trailing))

    # Quantise each free-evolution delay to the hardware grid. Every
    # non-zero delay is bumped up to at least one grid unit so the device
    # accepts it; a zero delay (pulses touching) emits no Delay op.
    quantised = [
        _quantize_delay(d, delay_grid) if d > 1e-12 else 0.0
        for d in raw_delays
    ]
    # If quantisation expanded the sequence beyond the window, retry as a
    # single block before giving up: a multi-block layout has finer
    # delays that are more vulnerable to grid inflation.
    total_dd_time = sum(quantised) + all_pulse_time
    if total_dd_time > idle_duration + 1e-9:
        if n_blocks > 1:
            return generate_dd_sequence(
                idle_duration, sequence, gate_times, qubit, max_blocks=1
            )
        return []

    ops: list[BaseOperation] = []
    for k, gate_name in enumerate(full_pulses):
        pre_delay = quantised[k]
        if pre_delay > 0:
            ops.append(_make_delay(pre_delay, qubit))
        ops.append(_make_gate(gate_name, qubit))
    # trailing free evolution
    if quantised[-1] > 1e-12:
        ops.append(_make_delay(quantised[-1], qubit))
    return ops


def _resolve_sequence(sequence: str) -> list[str]:
    """Map a sequence name (incl. ``UDD<n>``) to a pulse-axis list."""
    name = sequence.upper()
    if name.startswith("UDD"):
        try:
            order = int(name[3:])
        except ValueError as exc:
            raise ValueError(
                f"Invalid UDD sequence '{sequence}', expected UDD<n>"
            ) from exc
        return udd_pulses(order)
    if name in _DD_SEQUENCES:
        pulses = list(_DD_SEQUENCES[name])
    else:
        logger.warning("Unknown DD sequence '%s', using XY4", sequence)
        pulses = list(XY4_PULSES)
    # Non-UDD sequences must be a net identity (even pulse count) so DD
    # does not flip the logical state. mitiq verifies this with a matrix
    # product up to global phase; the even-length invariant is the cheap
    # equivalent for X/Y pi-pulse sequences.
    if len(pulses) % 2 != 0:
        raise ValueError(
            f"DD sequence '{sequence}' has an odd number of pulses "
            f"({len(pulses)}); a non-UDD sequence must be a net identity."
        )
    return pulses


def _make_delay(duration: float, qubit: int) -> Delay:
    """Create a Delay instruction targeted on ``qubit``."""
    d = Delay(duration=duration)
    d.targets = [qubit]
    return d


def insert_dd_into_circuit(
    circuit: QuantumCircuit,
    sequence: str = "XY4",
    gate_times: dict[str, float] | None = None,
    max_blocks: int | None = 1,
) -> tuple[QuantumCircuit, dict[str, Any]]:
    """Insert DD sequences into idle windows of a circuit.

    Args:
        circuit: The transpiled quantum circuit.
        sequence: "XY4", "CPMG", "XY8", "XXYX", "XX", "YY" or "UDD<n>".
        gate_times: Gate duration mapping. If None, DD is skipped.
        max_blocks: Max sequence-block repetitions per window.
            ``1`` (default) = single block; ``None`` = fill the window;
            int ``> 1`` = fill capped at the value.

    Returns:
        Tuple of (new_circuit_with_dd, metadata).
    """
    if gate_times is None:
        logger.warning("No gate timing data, skipping DD")
        return circuit, {"dd_applied": False, "reason": "no_gate_times"}

    operations = circuit.get_operations()
    num_qubits = circuit.num_qubits
    idle_windows = detect_idle_windows(operations, num_qubits, gate_times)

    min_pulse_time = gate_times.get("x", gate_times.get("default", 8e-8))
    # The pre-filter threshold must match the actual sequence length, not
    # a fixed 4-pulse assumption: CPMG/XX (2 pulses) can fill windows far
    # shorter than XY4 (4) needs. generate_dd_sequence re-checks the exact
    # fit, so this is just a cheap early prune.
    num_pulses = len(_resolve_sequence(sequence))
    # Each free-evolution delay is quantised to the device delay grid
    # (gate_times["delay_grid"], default MIN_DELAY_DURATION). A window
    # must hold the pulses *and* at least one grid unit of delay between
    # each pulse pair, otherwise generate_dd_sequence skips it; mirror
    # that here to avoid a wasted call.
    delay_grid = gate_times.get("delay_grid", MIN_DELAY_DURATION)
    min_idle = num_pulses * min_pulse_time + (num_pulses + 1) * delay_grid

    dd_insertions: dict[int, list[tuple[float, list[BaseOperation]]]] = {
        q: [] for q in range(num_qubits)
    }
    windows_filled = 0

    for q, windows in idle_windows.items():
        for window in windows:
            if window["duration"] >= min_idle:
                dd_ops = generate_dd_sequence(
                    window["duration"],
                    sequence,
                    gate_times,
                    q,
                    max_blocks=max_blocks,
                )
                if dd_ops:
                    dd_insertions[q].append((window["start"], dd_ops))
                    windows_filled += 1

    if windows_filled == 0:
        return circuit, {
            "dd_applied": False,
            "reason": "no_suitable_idle_windows",
            "windows_detected": sum(len(w) for w in idle_windows.values()),
        }

    new_ops: list[BaseOperation] = []
    current_time = [0.0] * num_qubits
    inserted_at: dict[int, set] = {q: set() for q in range(num_qubits)}

    for op in operations:
        if op.name in ("measure", "reset"):
            new_ops.append(op)
            continue
        # barrier/sync align clocks (must match detect_idle_windows so the
        # DD insertion times line up with the detected windows).
        if op.name in ("sync", "barrier"):
            new_ops.append(op)
            if op.targets:
                latest = max(current_time[q] for q in op.targets)
                for q in op.targets:
                    current_time[q] = latest
            else:
                latest = max(current_time)
                current_time = [latest] * num_qubits
            continue
        if not op.targets:
            new_ops.append(op)
            continue

        gate_duration = gate_times.get(op.name, gate_times.get("default", 0.0))
        op_start = max(current_time[q] for q in op.targets)

        for q in op.targets:
            gap_start = current_time[q]
            for ins_start, ins_ops in dd_insertions[q]:
                ins_key = ins_start
                if (
                    ins_key not in inserted_at[q]
                    and ins_start >= gap_start - 1e-9
                    and ins_start < op_start - 1e-9
                ):
                    new_ops.extend(ins_ops)
                    inserted_at[q].add(ins_key)

            current_time[q] = op_start + gate_duration

        new_ops.append(op)

    for q in range(num_qubits):
        for ins_start, ins_ops in dd_insertions[q]:
            if ins_start not in inserted_at[q]:
                new_ops.extend(ins_ops)

    new_circuit = QuantumCircuit.from_ir(new_ops, num_qubits)
    metadata = {
        "dd_applied": True,
        "sequence": sequence,
        "windows_filled": windows_filled,
        "depth_original": circuit.depth(),
        "depth_new": new_circuit.depth(),
    }
    return new_circuit, metadata


class DDMitigation(MitigationBase):
    """Dynamical decoupling mitigation technique.

    Inserts echo pulse sequences into idle windows to suppress
    decoherence.
    """

    qem_options_schema: dict[Any, Any] = {
        Optional("enabled"): bool,
        Optional("sequence"): str,
        Optional("gate_times"): Or({str: Or(int, float)}, None),
    }
    qem_options_metadata = {
        "enabled": {
            "alias_name": "启用动态解耦",
            "description": "是否启用动态解耦误差缓解，未配置时默认为 false。",
            "default": False,
        },
        "sequence": {
            "alias_name": "脉冲序列",
            "description": (
                "选择动态解耦脉冲序列，支持 XX、CPMG、XY4、XY8、XXYX 和 "
                "UDD<n>；未知名称回退为 XY4。"
            ),
            "field_constraints": {
                "runtime": {
                    "on_invalid": "fallback",
                    "custom": [
                        {
                            "when": "序列名称无法识别",
                            "rule": "记录告警并回退到 XY4。",
                        },
                        {
                            "when": "使用 UDD<n> 序列",
                            "rule": (
                                "n 必须为至少 1 的整数，"
                                "空闲窗口还需容纳全部脉冲时长。"
                            ),
                        },
                    ],
                }
            },
        },
        "gate_times": {
            "alias_name": "门执行时长",
            "description": (
                "按门名称配置执行时长，单位为微秒；"
                "null 或缺少有效时长配置时跳过 DD。"
            ),
            "field_constraints": {
                "schema": {"nullable": True},
                "runtime": {"on_invalid": "skip_technique"},
            },
            "*": {
                "alias_name": "单门执行时长",
                "description": (
                    "指定一个门名称对应的执行时长，单位为微秒，"
                    "值必须为非空 number。"
                ),
            },
        },
    }

    def __init__(
        self,
        sequence: str = "XY4",
        gate_times: dict[str, float] | None = None,
        max_blocks: int | None = 1,
    ):
        """Initialize DD mitigation.

        Args:
            sequence: "XY4", "CPMG", "XY8", "XXYX", "XX", "YY" or "UDD<n>".
            gate_times: Gate duration mapping in seconds.
            max_blocks: Max sequence-block repetitions per idle window.
                ``1`` (default) = single block (legacy); ``None`` = fill
                the window with as many blocks as fit; int ``> 1`` caps
                the repetition count.
        """
        super().__init__("dd")
        self._sequence = sequence
        self._gate_times = gate_times
        self._max_blocks = max_blocks

    def set_config(self, config: dict[str, Any]) -> None:
        super().set_config(config)
        self._sequence = config.get("sequence", self._sequence)
        if "max_blocks" in config:
            mb = config["max_blocks"]
            self._max_blocks = None if mb is None else int(mb)

    def validate_device(self, device_config: dict[str, Any]) -> tuple:
        gate_times = device_config.get("gate_times")
        if not gate_times:
            em_config = device_config.get("qem", {})
            dd_config = em_config.get("dd", {})
            gate_times = dd_config.get("gate_times")
        if not gate_times:
            return (
                False,
                "DD requires gate timing configuration for device. "
                "Add [qem.dd] gate_times to device config.",
            )
        return (True, None)

    def transform_circuit(
        self, circuit: QuantumCircuit
    ) -> list[dict[str, Any]]:
        """Insert DD sequences into the circuit.

        DD is applied at the circuit level (before execution).
        The result is a single modified circuit.

        Args:
            circuit: The transpiled quantum circuit.

        Returns:
            List with one circuit variant containing DD sequences.
        """
        gate_times = self._gate_times or self._config.get("gate_times")
        new_circuit, dd_metadata = insert_dd_into_circuit(
            circuit, self._sequence, gate_times, self._max_blocks
        )
        return [
            {
                "label": "original",
                "circuit": new_circuit,
                "scale_factor": 1,
                "dd_metadata": dd_metadata,
            }
        ]

    def postprocess(
        self,
        results: dict[str, dict[str, int]],
        calibration: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """DD post-processing (passthrough).

        DD modifies the circuit before execution, so no result
        post-processing is needed.

        Args:
            results: Measurement counts.
            calibration: Not used.
            **kwargs: Additional keyword arguments (ignored).

        Returns:
            Results unchanged.
        """
        return {
            "results": results,
            "metadata": {
                "technique": "dd",
                "applied": True,
                "note": "DD applied at circuit level, no post-processing",
            },
        }
