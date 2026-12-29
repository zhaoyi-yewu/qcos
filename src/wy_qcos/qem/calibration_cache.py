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
#     WARRANTIES OF ANY KIND,
#     EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
#     MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Readout calibration disk cache.

Persists per-qubit confusion matrices per chip with a TTL so repeated
runs (e.g. an E2E test looping over 10 runs) reuse the same calibration
instead of re-measuring every run. Statistical fluctuation in a single
short calibration run can flip a confusion matrix's pseudo-inverse
from tolerable to catastrophic; sharing one calibration across runs
removes that per-run variance. Mirrors fieldqkit's
``calibration._cache``.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def cache_file(cache_dir: Path, *, chip_name: str | None) -> Path:
    """Build cache file path from cache directory and chip name."""
    name = chip_name if chip_name is not None else "unknown"
    return cache_dir / f"readout_{name}.json"


def load_timestamped_payload(
    path: Path,
    *,
    payload_key: str,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Load timestamped cache payload safely from disk.

    Returns ({}, {}) if the file is missing or malformed.
    """
    if not path.exists():
        return {}, {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}, {}
        timestamps = data.get("timestamps", {})
        payload = data.get(payload_key, {})
        if not isinstance(timestamps, dict) or not isinstance(payload, dict):
            return {}, {}
        return timestamps, payload
    except Exception:
        return {}, {}


def save_timestamped_payload(
    path: Path,
    *,
    payload_key: str,
    timestamps: dict[str, str],
    payload: dict[str, Any],
) -> None:
    """Persist timestamped cache payload to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {"timestamps": timestamps, payload_key: payload},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def cache_is_fresh(
    ts_str: str | None,
    *,
    now: datetime,
    ttl_seconds: int = 43200,
) -> bool:
    """Return True when timestamp exists and is within TTL."""
    if ts_str is None:
        return False
    try:
        ts = datetime.fromisoformat(ts_str)
    except Exception:
        return False
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return now - ts <= timedelta(seconds=ttl_seconds)


def default_cache_dir() -> Path:
    """Return the default on-disk cache directory."""
    return Path.home() / ".qcos_cache"
