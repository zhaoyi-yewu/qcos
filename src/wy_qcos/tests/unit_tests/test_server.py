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

import logging

from unittest.mock import patch, Mock

import pytest

from wy_qcos.common.config import Config
from wy_qcos.log.logger import PERF_LEVEL
from wy_qcos.server import Server

server = Server()


@pytest.fixture(autouse=True)
def _disable_ai_agent():
    """Isolate server tests from required AI model configuration."""
    with patch.object(Config, "is_ai_agent_enabled", return_value=False):
        yield


class TestServer:
    @pytest.fixture(autouse=True)
    def restore_global_logger_state(self):
        """Restore global logger state mutated by server.run().

        server.run() reconfigures process-wide loggers (wy_qcos,
        wy_qcos.transpiler, uvicorn.*) and attaches the mocked
        init_logger handlers to them. Without restoring, the leaked
        state (INFO level, propagate=False, Mock handlers) silences
        every later test that captures wy_qcos logs through the root
        logger, e.g. the caplog-based assertions in
        test_transpiler_cmd_line.py.
        """
        names = (
            "wy_qcos",
            "wy_qcos.transpiler",
            "uvicorn",
            "uvicorn.error",
            "uvicorn.access",
        )
        saved = {}
        for name in names:
            logger_obj = logging.getLogger(name)
            saved[name] = (
                logger_obj.level,
                logger_obj.propagate,
                list(logger_obj.handlers),
            )
        yield
        for name in names:
            level, propagate, handlers = saved[name]
            logger_obj = logging.getLogger(name)
            logger_obj.setLevel(level)
            logger_obj.propagate = propagate
            logger_obj.handlers = handlers

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
    ):
        mock_init_logger.return_value = None
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/invalid_venv_dir"

        server._parse_arguments(None)
        mock_load_driver_env_file.assert_called_once_with(
            f"{Config.DEFAULT.VENV_DIR}/venv-configs.toml"
        )

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.Config.load_config_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_with_config_files(
        self,
        mock_argument_parser,
        mock_load_config_file,
        mock_load_driver_env_file,
        mock_init_logger,
    ):
        """config_files specified: each file is loaded."""
        mock_init_logger.return_value = [Mock()]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = ["/custom/config.toml"]
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"

        server._parse_arguments(None)
        mock_load_config_file.assert_called_once_with("/custom/config.toml")
        mock_load_driver_env_file.assert_called_once()

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.Config.load_config_file")
    @patch("wy_qcos.server.Library.find_files")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_with_config_dir(
        self,
        mock_argument_parser,
        mock_find_files,
        mock_load_config_file,
        mock_load_driver_env_file,
        mock_init_logger,
        tmp_path,
    ):
        """config_dir specified: find_files scans and loads them."""
        mock_init_logger.return_value = [Mock()]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = str(tmp_path)
        mock_parser.parse_args.return_value = mock_args
        config_file = str(tmp_path / "dev1.toml")
        mock_find_files.return_value = [config_file]
        Config.DEFAULT.VENV_DIR = "/venv"

        server._parse_arguments(None)
        expected_dir = str(tmp_path.expanduser().resolve())
        mock_find_files.assert_called_once_with(
            expected_dir, pattern="*.toml", recursive=True
        )
        mock_load_config_file.assert_called_once_with(
            config_file, extra_config=True
        )
        mock_load_driver_env_file.assert_called_once()

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.Config.load_config_file")
    @patch("wy_qcos.server.Library.find_files")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_with_invalid_config_dir(
        self,
        mock_argument_parser,
        mock_find_files,
        mock_load_config_file,
        mock_load_driver_env_file,
        mock_init_logger,
        tmp_path,
    ):
        """Invalid config dir is skipped with a warning."""
        mock_init_logger.return_value = [Mock()]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = str(tmp_path / "not-exist")
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"

        server._parse_arguments(None)
        mock_find_files.assert_not_called()
        mock_load_config_file.assert_not_called()
        mock_load_driver_env_file.assert_called_once()

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_debug_mode(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
    ):
        """DEBUG=True sets logger level to DEBUG."""
        mock_init_logger.return_value = [Mock()]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"
        Config.DEFAULT.DEBUG = True

        server._parse_arguments(None)
        mock_init_logger.assert_called_once()
        call_args = mock_init_logger.call_args
        assert call_args.args[0] == logging.DEBUG

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_transpiler_debug(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
    ):
        """TRANSPILER.DEBUG sets transpiler logger to PERF_LEVEL."""
        mock_handler = Mock()
        mock_init_logger.return_value = [mock_handler]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"
        Config.DEFAULT.DEBUG = False
        Config.TRANSPILER.DEBUG = True

        server._parse_arguments(None)
        mock_handler.setLevel.assert_called_once_with(PERF_LEVEL)

    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_parse_arguments_no_transpiler_debug(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
    ):
        """TRANSPILER.DEBUG=False does not set transpiler logger."""
        mock_handler = Mock()
        mock_init_logger.return_value = [mock_handler]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"
        Config.DEFAULT.DEBUG = False
        Config.TRANSPILER.DEBUG = False

        server._parse_arguments(None)
        mock_handler.setLevel.assert_not_called()

    @patch("wy_qcos.server.TranspilerManager")
    @patch("wy_qcos.server.DriverManager")
    @patch("wy_qcos.server.DeviceManager")
    @patch("wy_qcos.server.database")
    @patch("wy_qcos.server.QcosUvicornServer")
    @patch("wy_qcos.server.uvicorn")
    @patch("wy_qcos.server.scheduler")
    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_run_keyboard_interrupt(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
        mock_scheduler,
        mock_uvicorn,
        mock_uvicorn_server_cls,
        mock_database,
        mock_device_manager_cls,
        mock_driver_manager_cls,
        mock_transpiler_manager_cls,
    ):
        """run() raises GenericException on KeyboardInterrupt."""
        from wy_qcos.common import errors

        mock_handler = Mock()
        mock_handler.level = logging.INFO
        mock_init_logger.return_value = [mock_handler]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"
        Config.DEFAULT.DEBUG = False
        Config.TRANSPILER.DEBUG = False

        mock_task_manager = Mock()
        mock_scheduler.get_task_manager.return_value = mock_task_manager

        mock_loop = Mock()
        mock_loop.run_until_complete.side_effect = KeyboardInterrupt("ctrl-c")

        with pytest.raises(errors.GenericException):
            server.run(mock_loop)

    @patch("wy_qcos.server.TranspilerManager")
    @patch("wy_qcos.server.DriverManager")
    @patch("wy_qcos.server.DeviceManager")
    @patch("wy_qcos.server.database")
    @patch("wy_qcos.server.QcosUvicornServer")
    @patch("wy_qcos.server.uvicorn")
    @patch("wy_qcos.server.scheduler")
    @patch("wy_qcos.server.init_logger")
    @patch("wy_qcos.server.Config.load_driver_env_file")
    @patch("wy_qcos.server.argparse.ArgumentParser")
    def test_run_critical_error(
        self,
        mock_argument_parser,
        mock_load_driver_env_file,
        mock_init_logger,
        mock_scheduler,
        mock_uvicorn,
        mock_uvicorn_server_cls,
        mock_database,
        mock_device_manager_cls,
        mock_driver_manager_cls,
        mock_transpiler_manager_cls,
    ):
        """run() raises GenericException on general Exception."""
        from wy_qcos.common import errors

        mock_handler = Mock()
        mock_handler.level = logging.INFO
        mock_init_logger.return_value = [mock_handler]
        mock_parser = Mock()
        mock_argument_parser.return_value = mock_parser

        mock_args = Mock()
        mock_args.config_files = []
        mock_args.config_dir = None
        mock_parser.parse_args.return_value = mock_args
        Config.DEFAULT.VENV_DIR = "/venv"
        Config.DEFAULT.DEBUG = False
        Config.TRANSPILER.DEBUG = False

        mock_task_manager = Mock()
        mock_scheduler.get_task_manager.return_value = mock_task_manager

        mock_loop = Mock()
        mock_loop.run_until_complete.side_effect = Exception("boom")

        with pytest.raises(errors.GenericException):
            server.run(mock_loop)
