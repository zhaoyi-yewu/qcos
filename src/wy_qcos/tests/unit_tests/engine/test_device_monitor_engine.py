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
# pylint: disable=bad-continuation

"""Unit tests for the device monitor engine."""

import pytest
from loguru import logger
from unittest.mock import MagicMock, patch

# Ensure prefect.flow is mocked before importing device_monitor_engine.
# If the module was previously imported by another test or plugin, the
# original @flow decorator may have been cached. Re-applying the mock
# here guarantees that device_monitor_flow is a plain callable.
import sys

import prefect


def _mock_flow(*args, **kwargs):
    """Mock prefect.flow without wrapping the decorated function."""

    def decorator(fn):
        """Return the decorated function unchanged."""
        return fn

    if len(args) == 1 and callable(args[0]):
        return args[0]
    return decorator


prefect.flow = _mock_flow

# Remove cached engine module so it is re-imported with the mocked
# prefect.flow. Do NOT pop task_manager here, because that would break
# other tests that rely on the already-imported task_manager module.
sys.modules.pop("wy_qcos.engine.device_monitor_engine", None)

from wy_qcos.common.args_schema import DEVICE_INFO_SCHEMA
from wy_qcos.common.library import Library
from wy_qcos.engine.device_monitor_engine import (
    device_monitor_flow,
    validate_device_info,
)


# A fully populated device_info dict that matches DEVICE_INFO_SCHEMA.
# Used as the base for valid-case tests and mutated for invalid cases.
FULL_DEVICE_INFO = {
    "status": "online",
    "details": {
        "calibration": {
            "last_updated_at": "2026-08-04T14:24:43.870115",
            "qubit_metrics": [
                {
                    "qubit_id": 0,
                    "xeb_fidelity": 0.9995854181305239,
                    "t1": 77.86509849407439,
                    "t2": 22.052429329266976,
                    "readout_fidelity_0": 0.9743115942028986,
                    "readout_fidelity_1": 0.9700000000000001,
                },
                {
                    "qubit_id": 1,
                    "xeb_fidelity": 0.9995979780385145,
                    "t1": 48.86245293912624,
                    "t2": 7.6102444925724559,
                    "readout_fidelity_0": 0.9527878787878787,
                    "readout_fidelity_1": 0.969777777777778,
                },
            ],
            "coupler_metrics": [
                {"qubits": [0, 1], "cz_fidelity": 0.9939434524556052},
                {"qubits": [1, 2], "cz_fidelity": 0.996273989700184},
            ],
        }
    },
    "last_updated_at": "2026-08-04T14:24:43.870115",
}


class TestDeviceInfoSchema:
    """Tests for DEVICE_INFO_SCHEMA validation via Library.validate_schema."""

    def test_full_valid_device_info(self):
        """Test validation of fully populated device information."""
        success, err_msgs = Library.validate_schema(
            FULL_DEVICE_INFO, DEVICE_INFO_SCHEMA
        )
        assert success is True
        # On success validate_schema returns [None].
        assert err_msgs == [None]

    def test_minimal_valid_device_info(self):
        """Test validation of minimal device information."""
        # Only the required "status" field is present.
        device_info = {"status": "offline"}
        success, err_msgs = Library.validate_schema(
            device_info, DEVICE_INFO_SCHEMA
        )
        assert success is True
        assert err_msgs == [None]

    def test_none_allowed(self):
        """Test acceptance of None when explicitly allowed."""
        # allow_none=True should pass None values.
        success, _ = Library.validate_schema(
            None, DEVICE_INFO_SCHEMA, allow_none=True
        )
        assert success is True

    def test_none_not_allowed(self):
        """Test rejection of None when not allowed."""
        # Without allow_none, None should fail validation.
        success, _ = Library.validate_schema(
            None, DEVICE_INFO_SCHEMA, allow_none=False
        )
        assert success is False

    def test_missing_status_is_invalid(self):
        """Test rejection of device information without a status."""
        device_info = {"details": {}}
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_status_wrong_type_is_invalid(self):
        """Test rejection of a non-string device status."""
        device_info = {"status": 123}
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_last_updated_at_accepts_string(self):
        """Test acceptance of a string update timestamp."""
        # DEVICE_INFO_SCHEMA defines last_updated_at as str (ISO
        # timestamp), matching device_monitor_engine which sets it
        # via Library.to_iso(...).
        device_info = {
            "status": "online",
            "last_updated_at": "2026-08-04T14:24:43.870115",
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_last_updated_at_rejects_int(self):
        """Test rejection of an integer update timestamp."""
        # Numeric timestamps are rejected because the schema requires
        # a string value.
        device_info = {"status": "online", "last_updated_at": 1722867883}
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_empty_details_is_valid(self):
        """Test acceptance of empty device details."""
        device_info = {"status": "online", "details": {}}
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_details_wrong_type_is_invalid(self):
        """Test rejection of non-dictionary device details."""
        device_info = {"status": "online", "details": "not a dict"}
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_calibration_partial_is_valid(self):
        """Test acceptance of partial calibration details."""
        # calibration with only last_updated (no metrics lists)
        device_info = {
            "status": "online",
            "details": {
                "calibration": {"last_updated_at": "2026-08-04"},
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_calibration_empty_qubit_metrics_is_valid(self):
        """Test acceptance of empty qubit metrics."""
        device_info = {
            "status": "online",
            "details": {"calibration": {"qubit_metrics": []}},
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_qubit_metrics_missing_qubit_id_is_invalid(self):
        """Test rejection of qubit metrics without a qubit ID."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "qubit_metrics": [{"xeb_fidelity": 0.99}],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_qubit_metrics_qubit_id_wrong_type_is_invalid(self):
        """Test rejection of qubit metrics with a non-integer qubit ID."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "qubit_metrics": [{"qubit_id": "0", "xeb_fidelity": 0.99}],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_qubit_metrics_fidelity_accepts_int(self):
        """Test acceptance of integer qubit fidelity values."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "qubit_metrics": [{"qubit_id": 0, "xeb_fidelity": 1}],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_qubit_metrics_fidelity_rejects_string(self):
        """Test rejection of string qubit fidelity values."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "qubit_metrics": [{"qubit_id": 0, "xeb_fidelity": "0.99"}],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_qubit_metrics_coordinates_are_valid(self):
        """Test acceptance of qubit coordinates, name and level."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "qubit_metrics": [
                        {
                            "qubit_id": 0,
                            "qubit_name": "0",
                            "pos_x": 2,
                            "pos_y": 0,
                            "pos_z": 1,
                        },
                        {
                            "qubit_id": 1,
                            "qubit_name": "1",
                            "pos_x": 1.5,
                            "pos_y": 2,
                            "pos_z": 1,
                        },
                    ],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_coupler_metrics_missing_qubits_is_invalid(self):
        """Test rejection of coupler metrics without qubits."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "coupler_metrics": [{"cz_fidelity": 0.99}],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_coupler_metrics_qubits_wrong_element_type_is_invalid(self):
        """Test rejection of coupler qubits with invalid element types."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "coupler_metrics": [
                        {"qubits": ["0", 1], "cz_fidelity": 0.99}
                    ],
                }
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is False

    def test_coupler_metrics_cz_fidelity_accepts_int(self):
        """Test acceptance of integer coupler fidelity values."""
        device_info = {
            "status": "online",
            "details": {
                "calibration": {
                    "coupler_metrics": [{"qubits": [0, 1], "cz_fidelity": 1}],
                },
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True

    def test_qudoor_trapped_ion_device_info_is_valid(self):
        """Test validation of QuDoor trapped-ion device information."""
        # QuDoor AbaQu100 fetch_running_info output with trapped-ion
        # hardware metrics (timing, single/double qubit fidelity, spam).
        # Field names use snake_case matching DEVICE_INFO_SCHEMA.
        device_info = {
            "status": "online",
            "available_qubits": 20,
            "last_updated_at": "2024-03-01 00:00:00",
            "details": {
                "calibration": {
                    "timing": {
                        "t1_min": 86400000,
                        "t2_min": 100,
                        "t1_avg": 86400000,
                        "t2_avg": 600,
                        "t1_opt": 86400000,
                        "t2_opt": 800000,
                    },
                    "single_qubit_fidelity": {
                        "fidelity_min": 95.0,
                        "fidelity_avg": 98.0,
                        "fidelity_opt": 99.0,
                    },
                    "double_qubit_fidelity": {
                        "fidelity_min": 80.0,
                        "fidelity_avg": 95.0,
                        "fidelity_opt": 97.0,
                    },
                    "spam_error": {"min": 0.06, "avg": 0.035, "opt": 0.008},
                },
            },
        }
        success, _ = Library.validate_schema(device_info, DEVICE_INFO_SCHEMA)
        assert success is True


class TestDeviceMonitorFlow:
    """Tests for device_monitor_flow function."""

    @patch("wy_qcos.engine.device_monitor_engine.init_logger")
    @patch("wy_qcos.engine.device_monitor_engine.init_driver")
    @patch("wy_qcos.engine.device_monitor_engine.redis.Redis.from_url")
    @patch("wy_qcos.engine.device_monitor_engine.time.sleep")
    def test_flow_single_iteration_success(
        self,
        mock_sleep,
        mock_redis_from_url,
        mock_init_driver,
        mock_init_logger,
    ):
        """Test single iteration of monitor loop with successful fetch."""
        # Setup mocks
        mock_driver = MagicMock()
        mock_driver.fetch_running_info.return_value = {
            "status": "online",
            "available_qubits": 5,
        }
        mock_future = MagicMock()
        mock_future.result.return_value = {"driver": mock_driver}
        mock_init_driver.submit.return_value = mock_future

        mock_redis = MagicMock()
        mock_redis_from_url.return_value = mock_redis

        # Break infinite loop after 1 iteration via KeyboardInterrupt
        mock_sleep.side_effect = KeyboardInterrupt()

        device_monitor_info = {
            "name": "test_device",
            "device": {
                "configs": {
                    "device_monitor": {
                        "polling_interval": 0.01,
                    }
                }
            },
            "global": {"configs": {"DEBUG": False}},
            "driver": {"class": "TestDriver"},
            "redis": {"url": "redis://localhost:6379/0"},
        }

        with pytest.raises(KeyboardInterrupt):
            device_monitor_flow(device_monitor_info)

        # Verify redis publish was called
        assert mock_redis.publish.called

    @patch("wy_qcos.engine.device_monitor_engine.init_logger")
    @patch("wy_qcos.engine.device_monitor_engine.init_driver")
    @patch("wy_qcos.engine.device_monitor_engine.redis.Redis.from_url")
    @patch("wy_qcos.engine.device_monitor_engine.time.sleep")
    def test_flow_fetch_timeout(
        self,
        mock_sleep,
        mock_redis_from_url,
        mock_init_driver,
        mock_init_logger,
    ):
        """Test monitor loop handles fetch timeout."""
        mock_driver = MagicMock()
        mock_driver.fetch_running_info.side_effect = Exception("timeout")
        mock_future = MagicMock()
        mock_future.result.return_value = {"driver": mock_driver}
        mock_init_driver.submit.return_value = mock_future

        mock_redis = MagicMock()
        mock_redis_from_url.return_value = mock_redis

        mock_sleep.side_effect = KeyboardInterrupt()

        device_monitor_info = {
            "name": "test_device",
            "device": {"configs": {}},
            "global": {"configs": {}},
            "driver": {"class": "TestDriver"},
            "redis": {"url": "redis://localhost:6379/0"},
        }

        with pytest.raises(KeyboardInterrupt):
            device_monitor_flow(device_monitor_info)

        # Verify publish was called with disconnected status
        assert mock_redis.publish.called
        # Get the last published message
        call_args = mock_redis.publish.call_args_list[-1]
        import json

        published_data = json.loads(call_args[0][1])
        assert published_data["status"] == "disconnected"

    @patch("wy_qcos.engine.device_monitor_engine.init_logger")
    @patch("wy_qcos.engine.device_monitor_engine.init_driver")
    def test_flow_driver_init_error(self, mock_init_driver, mock_init_logger):
        """Test flow raises ValueError when driver init fails."""
        mock_future = MagicMock()
        mock_future.result.return_value = {"error": "init failed"}
        mock_init_driver.submit.return_value = mock_future

        device_monitor_info = {
            "name": "test_device",
            "device": {"configs": {}},
            "global": {"configs": {}},
            "driver": {"class": "TestDriver"},
            "redis": {"url": "redis://localhost:6379/0"},
        }

        with pytest.raises(ValueError, match="init failed"):
            device_monitor_flow(device_monitor_info)
        assert mock_init_logger.call_args.kwargs["log_file_path"] == (
            "/var/log/qcos/devices/test_device/mon-test_device.log"
        )


class TestValidateDeviceInfo:
    """Tests for the validate_device_info wrapper function."""

    def test_valid_device_info_logs_no_warning(self):
        """Test that valid device information emits no warning."""
        with logger.catch():
            with pytest.MonkeyPatch().context() as ctx:
                called = []

                def fake_warn(msg, *args, **kwargs):
                    """Record warning messages for assertions."""
                    called.append(msg)

                ctx.setattr(
                    "wy_qcos.engine.device_monitor_engine.logger.warning",
                    fake_warn,
                )
                validate_device_info("test_device", FULL_DEVICE_INFO)
                assert called == []

    def test_none_device_info_logs_no_warning(self):
        """Test that None device information emits no warning."""
        # allow_none=True means None should pass without warning.
        with pytest.MonkeyPatch().context() as ctx:
            called = []

            def fake_warn(msg, *args, **kwargs):
                """Record warning messages for assertions."""
                called.append(msg)

            ctx.setattr(
                "wy_qcos.engine.device_monitor_engine.logger.warning",
                fake_warn,
            )
            validate_device_info("test_device", None)
            assert called == []

    def test_invalid_device_info_logs_warning(self):
        """Test that invalid device information emits a warning."""
        # Missing required "status" field should trigger a warning.
        with pytest.MonkeyPatch().context() as ctx:
            called = []

            def fake_warn(msg, *args, **kwargs):
                """Record warning messages for assertions."""
                called.append(msg)

            ctx.setattr(
                "wy_qcos.engine.device_monitor_engine.logger.warning",
                fake_warn,
            )
            validate_device_info("test_device", {"details": {}})
            assert len(called) == 1
            assert "Invalid device info" in called[0]

    def test_invalid_status_type_logs_warning(self):
        """Test that an invalid status type emits a warning."""
        with pytest.MonkeyPatch().context() as ctx:
            called = []

            def fake_warn(msg, *args, **kwargs):
                """Record warning messages for assertions."""
                called.append(msg)

            ctx.setattr(
                "wy_qcos.engine.device_monitor_engine.logger.warning",
                fake_warn,
            )
            validate_device_info("test_device", {"status": 123})
            assert len(called) == 1
            assert "Invalid device info" in called[0]

    def test_minimal_valid_device_info_logs_no_warning(self):
        """Test that minimal valid device information emits no warning."""
        with pytest.MonkeyPatch().context() as ctx:
            called = []

            def fake_warn(msg, *args, **kwargs):
                """Record warning messages for assertions."""
                called.append(msg)

            ctx.setattr(
                "wy_qcos.engine.device_monitor_engine.logger.warning",
                fake_warn,
            )
            validate_device_info("test_device", {"status": "online"})
            assert called == []
