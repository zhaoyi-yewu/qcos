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

"""Unit tests for the alert rule and alert target shell commands."""

import json
from argparse import Namespace
from unittest.mock import patch

import click
import pytest
from cliff.commandmanager import CommandManager

from wy_qcos_client.client import Client, _UNSET
from wy_qcos_client.common import errors
from wy_qcos_client.common.qcos_version import QcosVersion
from wy_qcos_client.shell import (
    QcosShell,
    CommandHelper,
    CreateAlertRule,
    CreateAlertTarget,
    DeleteAlertRules,
    DeleteAlertTargets,
    GetAlertRule,
    GetAlertRules,
    GetAlertTarget,
    GetAlertTargets,
    UpdateAlertRule,
    UpdateAlertTarget,
    _parse_json_object,
    _parse_key_value_pairs,
    command_manager as qcos_command_manager,
)

# Aliased so pytest does not try to collect the Test* command class
from wy_qcos_client.shell import TestAlertTarget as AlertTargetTestCommand

DESCRIPTION = "QCOS command line interface"
VERSION = QcosVersion.VERSION
command_manager = CommandManager("qcos")
shell = QcosShell(DESCRIPTION, VERSION, command_manager)
shell.client = Client()

RULE_ID = "12345678-1234-5678-1234-567812345678"
TARGET_ID = "87654321-4321-8765-4321-876543218765"


def _make_rule(
    rule_id=RULE_ID,
    group_name="qcos-user-alerts",
    alert_name="MyAlert",
    expr="up == 0",
    for_duration="5m",
    labels=None,
    annotations=None,
    enabled=True,
    is_default=False,
):
    return {
        "id": rule_id,
        "group_name": group_name,
        "alert_name": alert_name,
        "expr": expr,
        "for_duration": for_duration,
        "labels": labels if labels is not None else {"severity": "critical"},
        "annotations": (
            annotations if annotations is not None else {"summary": "s"}
        ),
        "enabled": enabled,
        "is_default": is_default,
        "created_at": "2026-12-09T10:00:00",
        "updated_at": "2026-12-09T10:00:00",
    }


def _make_target(
    target_id=TARGET_ID,
    name="ops-dingtalk",
    target_type="dingtalk",
    enabled=True,
    config=None,
):
    return {
        "id": target_id,
        "name": name,
        "target_type": target_type,
        "enabled": enabled,
        "config": (
            config if config is not None else {"webhook_url": "********"}
        ),
        "template": None,
        "subject_template": None,
        "created_at": "2026-12-09T10:00:00",
        "updated_at": "2026-12-09T10:00:00",
    }


class TestParseHelpers:
    """Tests for the shared argument parsing helpers."""

    def test_parse_key_value_pairs(self):
        result = _parse_key_value_pairs(
            ["severity=critical", "team=quantum"], "label"
        )
        assert result == {"severity": "critical", "team": "quantum"}

    def test_parse_key_value_pairs_none(self):
        assert _parse_key_value_pairs(None, "label") is None

    def test_parse_key_value_pairs_invalid(self):
        with pytest.raises(errors.InvalidArguments, match="key=value"):
            _parse_key_value_pairs(["no-separator"], "label")

    def test_parse_json_object(self):
        assert _parse_json_object('{"url": "http://x"}', "config") == {
            "url": "http://x"
        }

    def test_parse_json_object_invalid_json(self):
        with pytest.raises(errors.InvalidArguments, match="config"):
            _parse_json_object("{not-json", "config")

    def test_parse_json_object_not_dict(self):
        with pytest.raises(errors.InvalidArguments, match="config"):
            _parse_json_object('["a", "b"]', "config")


class TestCreateAlertRule:
    """Tests for the create-alert-rule shell command."""

    def test_get_parser_and_registration(self):
        cmd = CreateAlertRule(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([
            "MyAlert",
            "--group-name",
            "qcos-user-alerts",
            "--expr",
            "up == 0",
        ])
        assert args.alert_name == "MyAlert"
        assert args.group_name == "qcos-user-alerts"
        assert args.expr == "up == 0"
        assert args.enabled is True
        assert CreateAlertRule.group == QcosShell.CMD_GROUP_ALERTS
        assert "create-alert-rule" in qcos_command_manager.commands

    @patch.object(Client, "create_alert_rule")
    def test_take_action(self, mock_create, capsys):
        mock_create.return_value = (200, "OK", "text", None)
        args = Namespace(
            alert_name="MyAlert",
            group_name="qcos-user-alerts",
            expr="up == 0",
            for_duration="5m",
            severity="critical",
            label=["team=quantum"],
            annotation=["summary=Device offline"],
            enabled=True,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": RULE_ID}
        ):
            CreateAlertRule(shell, None).take_action(args)

        mock_create.assert_called_once_with(
            "qcos-user-alerts",
            "MyAlert",
            "up == 0",
            for_duration="5m",
            labels={"team": "quantum", "severity": "critical"},
            annotations={"summary": "Device offline"},
            enabled=True,
        )
        assert f"Alert rule created: {RULE_ID}" in capsys.readouterr().out

    @patch.object(Client, "create_alert_rule")
    def test_take_action_minimal(self, mock_create):
        mock_create.return_value = (200, "OK", "text", None)
        args = Namespace(
            alert_name="MyAlert",
            group_name="g1",
            expr="up == 0",
            for_duration="",
            severity=None,
            label=None,
            annotation=None,
            enabled=False,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": RULE_ID}
        ):
            CreateAlertRule(shell, None).take_action(args)

        mock_create.assert_called_once_with(
            "g1",
            "MyAlert",
            "up == 0",
            for_duration="",
            labels=None,
            annotations=None,
            enabled=False,
        )


class TestUpdateAlertRule:
    """Tests for the update-alert-rule shell command."""

    def test_get_parser_and_registration(self):
        cmd = UpdateAlertRule(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([RULE_ID, "--disable"])
        assert args.rule_id == RULE_ID
        assert args.enabled is False
        assert UpdateAlertRule.group == QcosShell.CMD_GROUP_ALERTS
        assert "update-alert-rule" in qcos_command_manager.commands

    @patch.object(Client, "update_alert_rule")
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action_toggle_enabled(self, mock_resolve, mock_update):
        mock_update.return_value = (200, "OK", "text", None)
        args = Namespace(
            rule_id=RULE_ID,
            group_name=None,
            alert_name=None,
            expr=None,
            for_duration=None,
            severity=None,
            label=None,
            annotation=None,
            enabled=False,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": RULE_ID}
        ):
            UpdateAlertRule(shell, None).take_action(args)

        mock_update.assert_called_once_with(
            RULE_ID,
            group_name=_UNSET,
            alert_name=_UNSET,
            expr=_UNSET,
            for_duration=_UNSET,
            labels=_UNSET,
            annotations=_UNSET,
            enabled=False,
        )

    @patch.object(Client, "update_alert_rule")
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action_update_fields(self, mock_resolve, mock_update):
        mock_update.return_value = (200, "OK", "text", None)
        args = Namespace(
            rule_id="g1/MyAlert",
            group_name="g2",
            alert_name=None,
            expr="up == 1",
            for_duration="",
            severity="warning",
            label=None,
            annotation=["summary=New summary"],
            enabled=None,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": RULE_ID}
        ):
            UpdateAlertRule(shell, None).take_action(args)

        mock_resolve.assert_called_once_with(shell.client, "g1/MyAlert")
        mock_update.assert_called_once_with(
            RULE_ID,
            group_name="g2",
            alert_name=_UNSET,
            expr="up == 1",
            for_duration="",
            labels={"severity": "warning"},
            annotations={"summary": "New summary"},
            enabled=_UNSET,
        )

    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action_no_fields(self, mock_resolve):
        args = Namespace(
            rule_id=RULE_ID,
            group_name=None,
            alert_name=None,
            expr=None,
            for_duration=None,
            severity=None,
            label=None,
            annotation=None,
            enabled=None,
        )
        with pytest.raises(
            errors.InvalidArguments, match="At least one field"
        ):
            UpdateAlertRule(shell, None).take_action(args)


class TestGetAlertRule:
    """Tests for the get-alert-rule shell command."""

    def test_get_parser_and_registration(self):
        cmd = GetAlertRule(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([RULE_ID])
        assert args.rule_id == RULE_ID
        assert GetAlertRule.group == QcosShell.CMD_GROUP_ALERTS
        assert "get-alert-rule" in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_data")
    @patch.object(Client, "get_alert_rule")
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action(self, mock_resolve, mock_get, mock_get_table_data):
        rule = _make_rule()
        mock_get.return_value = (200, "OK", "text", None)
        mock_get_table_data.return_value = (["FIELD"], ["VALUE"])
        with patch.object(CommandHelper, "check_results", return_value=rule):
            result = GetAlertRule(shell, None).take_action(
                Namespace(rule_id=RULE_ID)
            )

        assert result == (["FIELD"], ["VALUE"])
        mock_get.assert_called_once_with(RULE_ID)
        mock_get_table_data.assert_called_once_with(rule, keep_value_none=True)


class TestGetAlertRules:
    """Tests for the list-alert-rules shell command."""

    def test_get_parser_and_registration(self):
        cmd = GetAlertRules(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([])
        assert args.group_name is None
        assert GetAlertRules.group == QcosShell.CMD_GROUP_ALERTS
        assert "list-alert-rules" in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(Client, "get_alert_rules")
    def test_take_action(self, mock_get_rules, mock_get_table_list_data):
        mock_get_rules.return_value = (200, "OK", "text", None)
        rules = [_make_rule()]
        mock_get_table_list_data.return_value = None
        args = Namespace(
            group_name=None,
            alert_name=None,
            severity=None,
            page=None,
            page_size=None,
            sort=None,
            filters=None,
            search=None,
        )
        with patch.object(CommandHelper, "check_results", return_value=rules):
            GetAlertRules(shell, None).take_action(args)

        mock_get_rules.assert_called_once_with(
            filters=None, pagination=None, sort=None, search=None
        )
        stats_list, header_list = mock_get_table_list_data.call_args[0]
        assert "SEVERITY" in [h.upper() for h in header_list]
        # labels.severity is flattened into the severity column
        assert stats_list[0]["severity"] == "critical"

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(Client, "get_alert_rules")
    def test_take_action_with_filters(
        self, mock_get_rules, mock_get_table_list_data
    ):
        mock_get_rules.return_value = (200, "OK", "text", None)
        mock_get_table_list_data.return_value = None
        args = Namespace(
            group_name="qcos-alerts",
            alert_name=None,
            severity="critical",
            page=1,
            page_size=20,
            sort="-created_at",
            filters=["enabled=true"],
            search="cpu",
        )
        with patch.object(
            CommandHelper,
            "check_results",
            return_value={
                "items": [_make_rule()],
                "page": 1,
                "total_pages": 1,
                "total": 1,
            },
        ):
            cmd = GetAlertRules(shell, None)
            cmd.take_action(args)

        mock_get_rules.assert_called_once_with(
            filters={
                "group_name": "qcos-alerts",
                "severity": "critical",
                "enabled": "true",
            },
            pagination={"page": 1, "page_size": 20},
            sort=["-created_at"],
            search="cpu",
        )
        assert "Page 1/1, Total: 1" in cmd.extra_messages


class TestDeleteAlertRules:
    """Tests for the delete-alert-rules shell command."""

    def test_get_parser_and_registration(self):
        cmd = DeleteAlertRules(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([RULE_ID, "-y"])
        assert args.rule_ids == RULE_ID
        assert args.assume_yes is True
        assert DeleteAlertRules.group == QcosShell.CMD_GROUP_ALERTS
        assert "delete-alert-rules" in qcos_command_manager.commands

    @patch.object(Client, "delete_alert_rules")
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action(self, mock_resolve, mock_delete, capsys):
        mock_delete.return_value = (200, "OK", "text", None)
        delete_result = {
            "results": [{"rule_id": RULE_ID, "success": True, "error": None}]
        }
        with patch.object(
            CommandHelper, "check_results", return_value=delete_result
        ):
            DeleteAlertRules(shell, None).take_action(
                Namespace(rule_ids=RULE_ID, assume_yes=True)
            )

        mock_delete.assert_called_once_with([RULE_ID])
        out = capsys.readouterr().out
        assert f"Alert rule {RULE_ID} deleted successfully" in out
        assert "Total: 1 succeeded, 0 failed" in out

    @patch.object(Client, "delete_alert_rules")
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action_default_rule_fails(
        self, mock_resolve, mock_delete, capsys
    ):
        mock_delete.return_value = (200, "OK", "text", None)
        delete_result = {
            "results": [
                {
                    "rule_id": RULE_ID,
                    "success": False,
                    "error": "Default alert rules cannot be deleted",
                }
            ]
        }
        with patch.object(
            CommandHelper, "check_results", return_value=delete_result
        ):
            DeleteAlertRules(shell, None).take_action(
                Namespace(rule_ids=RULE_ID, assume_yes=True)
            )

        out = capsys.readouterr().out
        assert "delete failed" in out
        assert "Total: 0 succeeded, 1 failed" in out

    @patch.object(Client, "delete_alert_rules")
    @patch.object(Client, "get_alert_rules")
    def test_take_action_all(self, mock_get_rules, mock_delete, capsys):
        mock_get_rules.return_value = (200, "OK", "text", None)
        mock_delete.return_value = (200, "OK", "text", None)
        rules = [
            _make_rule(),
            _make_rule(rule_id="aaaaaaa1-1234-5678-1234-567812345678"),
        ]
        delete_result = {
            "results": [
                {"rule_id": r["id"], "success": True, "error": None}
                for r in rules
            ]
        }
        check_returns = [rules, delete_result]
        with patch.object(
            CommandHelper,
            "check_results",
            side_effect=check_returns,
        ):
            DeleteAlertRules(shell, None).take_action(
                Namespace(rule_ids="all", assume_yes=True)
            )

        mock_delete.assert_called_once_with([r["id"] for r in rules])
        assert "Total: 2 succeeded, 0 failed" in capsys.readouterr().out

    @patch.object(click, "confirm", return_value=False)
    @patch.object(Client, "resolve_alert_rule_id", return_value=RULE_ID)
    def test_take_action_user_cancels(
        self, mock_resolve, mock_confirm, capsys
    ):
        DeleteAlertRules(shell, None).take_action(
            Namespace(rule_ids=RULE_ID, assume_yes=False)
        )
        assert "User cancelled operation" in capsys.readouterr().out


class TestCreateAlertTarget:
    """Tests for the create-alert-target shell command."""

    def test_get_parser_and_registration(self):
        cmd = CreateAlertTarget(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([
            "ops-dingtalk",
            "--type",
            "dingtalk",
            "--config",
            '{"webhook_url": "https://oapi.dingtalk.com/robot/x"}',
        ])
        assert args.name == "ops-dingtalk"
        assert args.target_type == "dingtalk"
        assert args.enabled is False
        assert CreateAlertTarget.group == QcosShell.CMD_GROUP_ALERTS
        assert "create-alert-target" in qcos_command_manager.commands

    @patch.object(Client, "create_alert_target")
    def test_take_action(self, mock_create, capsys):
        mock_create.return_value = (200, "OK", "text", None)
        args = Namespace(
            name="ops-dingtalk",
            target_type="dingtalk",
            config='{"webhook_url": "https://oapi.dingtalk.com/robot/x"}',
            enabled=True,
            template=None,
            subject_template=None,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": TARGET_ID}
        ):
            CreateAlertTarget(shell, None).take_action(args)

        mock_create.assert_called_once_with(
            "ops-dingtalk",
            "dingtalk",
            enabled=True,
            config={"webhook_url": "https://oapi.dingtalk.com/robot/x"},
            template=None,
            subject_template=None,
        )
        assert f"Alert target created: {TARGET_ID}" in capsys.readouterr().out

    @patch.object(Client, "create_alert_target")
    def test_take_action_invalid_config(self, mock_create):
        args = Namespace(
            name="ops-dingtalk",
            target_type="dingtalk",
            config="{not-json",
            enabled=False,
            template=None,
            subject_template=None,
        )
        with pytest.raises(errors.InvalidArguments, match="config"):
            CreateAlertTarget(shell, None).take_action(args)
        mock_create.assert_not_called()


class TestUpdateAlertTarget:
    """Tests for the update-alert-target shell command."""

    def test_get_parser_and_registration(self):
        cmd = UpdateAlertTarget(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([TARGET_ID, "--enable"])
        assert args.target_id == TARGET_ID
        assert args.enabled is True
        assert UpdateAlertTarget.group == QcosShell.CMD_GROUP_ALERTS
        assert "update-alert-target" in qcos_command_manager.commands

    @patch.object(Client, "update_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_enable(self, mock_resolve, mock_update):
        mock_update.return_value = (200, "OK", "text", None)
        args = Namespace(
            target_id=TARGET_ID,
            name=None,
            target_type=None,
            config=None,
            enabled=True,
            template=None,
            unset_template=False,
            subject_template=None,
            unset_subject_template=False,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": TARGET_ID}
        ):
            UpdateAlertTarget(shell, None).take_action(args)

        mock_update.assert_called_once_with(
            TARGET_ID,
            name=_UNSET,
            target_type=_UNSET,
            enabled=True,
            config=_UNSET,
            template=_UNSET,
            subject_template=_UNSET,
        )

    @patch.object(Client, "update_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_unset_template(self, mock_resolve, mock_update):
        mock_update.return_value = (200, "OK", "text", None)
        args = Namespace(
            target_id="ops-dingtalk",
            name=None,
            target_type=None,
            config=None,
            enabled=None,
            template=None,
            unset_template=True,
            subject_template=None,
            unset_subject_template=False,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": TARGET_ID}
        ):
            UpdateAlertTarget(shell, None).take_action(args)

        mock_resolve.assert_called_once_with(shell.client, "ops-dingtalk")
        mock_update.assert_called_once_with(
            TARGET_ID,
            name=_UNSET,
            target_type=_UNSET,
            enabled=_UNSET,
            config=_UNSET,
            template=None,
            subject_template=_UNSET,
        )

    @patch.object(Client, "update_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_update_config(self, mock_resolve, mock_update):
        mock_update.return_value = (200, "OK", "text", None)
        args = Namespace(
            target_id=TARGET_ID,
            name="ops-dt",
            target_type=None,
            config='{"webhook_url": "https://new", "secret": "********"}',
            enabled=None,
            template=None,
            unset_template=False,
            subject_template=None,
            unset_subject_template=False,
        )
        with patch.object(
            CommandHelper, "check_results", return_value={"id": TARGET_ID}
        ):
            UpdateAlertTarget(shell, None).take_action(args)

        mock_update.assert_called_once_with(
            TARGET_ID,
            name="ops-dt",
            target_type=_UNSET,
            enabled=_UNSET,
            config={"webhook_url": "https://new", "secret": "********"},
            template=_UNSET,
            subject_template=_UNSET,
        )

    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_no_fields(self, mock_resolve):
        args = Namespace(
            target_id=TARGET_ID,
            name=None,
            target_type=None,
            config=None,
            enabled=None,
            template=None,
            unset_template=False,
            subject_template=None,
            unset_subject_template=False,
        )
        with pytest.raises(
            errors.InvalidArguments, match="At least one field"
        ):
            UpdateAlertTarget(shell, None).take_action(args)


class TestGetAlertTarget:
    """Tests for the get-alert-target shell command."""

    def test_get_parser_and_registration(self):
        cmd = GetAlertTarget(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([TARGET_ID])
        assert args.target_id == TARGET_ID
        assert GetAlertTarget.group == QcosShell.CMD_GROUP_ALERTS
        assert "get-alert-target" in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_data")
    @patch.object(Client, "get_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action(self, mock_resolve, mock_get, mock_get_table_data):
        target = _make_target()
        mock_get.return_value = (200, "OK", "text", None)
        mock_get_table_data.return_value = (["FIELD"], ["VALUE"])
        with patch.object(CommandHelper, "check_results", return_value=target):
            result = GetAlertTarget(shell, None).take_action(
                Namespace(target_id=TARGET_ID)
            )

        assert result == (["FIELD"], ["VALUE"])
        mock_get.assert_called_once_with(TARGET_ID)
        mock_get_table_data.assert_called_once_with(
            target, keep_value_none=True
        )


class TestGetAlertTargets:
    """Tests for the list-alert-targets shell command."""

    def test_get_parser_and_registration(self):
        cmd = GetAlertTargets(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([])
        assert args.name is None
        assert GetAlertTargets.group == QcosShell.CMD_GROUP_ALERTS
        assert "list-alert-targets" in qcos_command_manager.commands

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(Client, "get_alert_targets")
    def test_take_action(self, mock_get_targets, mock_get_table_list_data):
        mock_get_targets.return_value = (200, "OK", "text", None)
        targets = [_make_target()]
        mock_get_table_list_data.return_value = None
        args = Namespace(
            name=None,
            target_type=None,
            page=None,
            page_size=None,
            sort=None,
            filters=None,
            search=None,
        )
        with patch.object(
            CommandHelper, "check_results", return_value=targets
        ):
            GetAlertTargets(shell, None).take_action(args)

        mock_get_targets.assert_called_once_with(
            filters=None, pagination=None, sort=None, search=None
        )
        stats_list, header_list = mock_get_table_list_data.call_args[0]
        assert "TARGET_TYPE" in [h.upper() for h in header_list]
        # config dict is rendered as compact JSON for the table
        assert stats_list[0]["config"] == json.dumps(
            {"webhook_url": "********"}, ensure_ascii=False
        )

    @patch.object(CommandHelper, "get_table_list_data")
    @patch.object(Client, "get_alert_targets")
    def test_take_action_with_filters(
        self, mock_get_targets, mock_get_table_list_data
    ):
        mock_get_targets.return_value = (200, "OK", "text", None)
        mock_get_table_list_data.return_value = None
        args = Namespace(
            name=None,
            target_type="email",
            page=None,
            page_size=None,
            sort=None,
            filters=["enabled=true"],
            search=None,
        )
        with patch.object(CommandHelper, "check_results", return_value=[]):
            GetAlertTargets(shell, None).take_action(args)

        mock_get_targets.assert_called_once_with(
            filters={"target_type": "email", "enabled": "true"},
            pagination=None,
            sort=None,
            search=None,
        )


class TestDeleteAlertTargets:
    """Tests for the delete-alert-targets shell command."""

    def test_get_parser_and_registration(self):
        cmd = DeleteAlertTargets(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([TARGET_ID, "-y"])
        assert args.target_ids == TARGET_ID
        assert args.assume_yes is True
        assert DeleteAlertTargets.group == QcosShell.CMD_GROUP_ALERTS
        assert "delete-alert-targets" in qcos_command_manager.commands

    @patch.object(Client, "delete_alert_targets")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action(self, mock_resolve, mock_delete, capsys):
        mock_delete.return_value = (200, "OK", "text", None)
        delete_result = {
            "results": [
                {"target_id": TARGET_ID, "success": True, "error": None}
            ]
        }
        with patch.object(
            CommandHelper, "check_results", return_value=delete_result
        ):
            DeleteAlertTargets(shell, None).take_action(
                Namespace(target_ids=TARGET_ID, assume_yes=True)
            )

        mock_delete.assert_called_once_with([TARGET_ID])
        out = capsys.readouterr().out
        assert f"Alert target {TARGET_ID} deleted successfully" in out
        assert "Total: 1 succeeded, 0 failed" in out

    @patch.object(click, "confirm", return_value=False)
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_user_cancels(
        self, mock_resolve, mock_confirm, capsys
    ):
        DeleteAlertTargets(shell, None).take_action(
            Namespace(target_ids=TARGET_ID, assume_yes=False)
        )
        assert "User cancelled operation" in capsys.readouterr().out


class TestTestAlertTarget:
    """Tests for the test-alert-target shell command."""

    def test_get_parser_and_registration(self):
        cmd = AlertTargetTestCommand(shell, None)
        parser = cmd.get_parser("")
        args = parser.parse_args([TARGET_ID])
        assert args.target_id == TARGET_ID
        assert AlertTargetTestCommand.group == QcosShell.CMD_GROUP_ALERTS
        assert "test-alert-target" in qcos_command_manager.commands

    @patch.object(Client, "test_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_success(self, mock_resolve, mock_test, capsys):
        mock_test.return_value = (200, "OK", "text", None)
        with patch.object(
            CommandHelper,
            "check_results",
            return_value={"success": True, "error": None},
        ):
            AlertTargetTestCommand(shell, None).take_action(
                Namespace(target_id=TARGET_ID)
            )

        mock_test.assert_called_once_with(TARGET_ID)
        assert (
            f"Test notification sent to target {TARGET_ID}"
            in capsys.readouterr().out
        )

    @patch.object(Client, "test_alert_target")
    @patch.object(Client, "resolve_alert_target_id", return_value=TARGET_ID)
    def test_take_action_failure(self, mock_resolve, mock_test, capsys):
        mock_test.return_value = (200, "OK", "text", None)
        with patch.object(
            CommandHelper,
            "check_results",
            return_value={"success": False, "error": "connection refused"},
        ):
            AlertTargetTestCommand(shell, None).take_action(
                Namespace(target_id=TARGET_ID)
            )

        out = capsys.readouterr().out
        assert "failed: connection refused" in out


class TestResolveAlertRuleId:
    """Tests for Client.resolve_alert_rule_id."""

    def test_uuid_passthrough(self):
        assert Client.resolve_alert_rule_id(shell.client, RULE_ID) == RULE_ID

    def test_invalid_identifier(self):
        with pytest.raises(
            errors.GenericException, match="Invalid alert rule identifier"
        ):
            Client.resolve_alert_rule_id(shell.client, "no-slash-format")

    @patch.object(Client, "get_alert_rules")
    def test_resolve_by_name(self, mock_get_rules):
        mock_get_rules.return_value = (
            200,
            "OK",
            json.dumps({"result": [_make_rule()]}),
            None,
        )
        result = Client.resolve_alert_rule_id(shell.client, "g1/MyAlert")
        assert result == RULE_ID
        mock_get_rules.assert_called_once_with(
            filters={"group_name": "g1", "alert_name": "MyAlert"}
        )

    @patch.object(Client, "get_alert_rules")
    def test_resolve_by_name_not_found(self, mock_get_rules):
        mock_get_rules.return_value = (
            200,
            "OK",
            json.dumps({"result": []}),
            None,
        )
        with pytest.raises(errors.GenericException, match="not found"):
            Client.resolve_alert_rule_id(shell.client, "g1/Missing")


class TestResolveAlertTargetId:
    """Tests for Client.resolve_alert_target_id."""

    def test_uuid_passthrough(self):
        assert (
            Client.resolve_alert_target_id(shell.client, TARGET_ID)
            == TARGET_ID
        )

    @patch.object(Client, "get_alert_targets")
    def test_resolve_by_name(self, mock_get_targets):
        mock_get_targets.return_value = (
            200,
            "OK",
            json.dumps({"result": [_make_target()]}),
            None,
        )
        result = Client.resolve_alert_target_id(shell.client, "ops-dingtalk")
        assert result == TARGET_ID
        mock_get_targets.assert_called_once_with(
            filters={"name": "ops-dingtalk"}
        )

    @patch.object(Client, "get_alert_targets")
    def test_resolve_by_name_not_found(self, mock_get_targets):
        mock_get_targets.return_value = (
            200,
            "OK",
            json.dumps({"result": []}),
            None,
        )
        with pytest.raises(errors.GenericException, match="not found"):
            Client.resolve_alert_target_id(shell.client, "missing")


class TestClientAlertMethods:
    """Tests for the alert client method request construction."""

    def _capture_call(self, mock_call):
        mock_call.return_value = (200, "OK", "text", None)
        return mock_call

    @patch.object(Client, "call_json_rpc")
    def test_create_alert_rule(self, mock_call):
        self._capture_call(mock_call)
        shell.client.create_alert_rule(
            "g1",
            "MyAlert",
            "up == 0",
            for_duration="5m",
            labels={"severity": "critical"},
            annotations=None,
            enabled=True,
        )
        url, method_name, data = mock_call.call_args[0]
        assert url == shell.client.alerts_url
        assert method_name == "create_alert_rule"
        assert data == {
            "group_name": "g1",
            "alert_name": "MyAlert",
            "expr": "up == 0",
            "for_duration": "5m",
            "enabled": True,
            "labels": {"severity": "critical"},
        }

    @patch.object(Client, "call_json_rpc")
    def test_update_alert_rule_omits_unset(self, mock_call):
        self._capture_call(mock_call)
        shell.client.update_alert_rule(RULE_ID, enabled=False)
        url, method_name, data = mock_call.call_args[0]
        assert method_name == "update_alert_rule"
        assert data == {"rule_id": RULE_ID, "enabled": False}

    @patch.object(Client, "call_json_rpc")
    def test_update_alert_rule_all_fields(self, mock_call):
        self._capture_call(mock_call)
        shell.client.update_alert_rule(
            RULE_ID,
            group_name="g2",
            alert_name="NewName",
            expr="up == 1",
            for_duration="",
            labels={},
            annotations={"summary": "s"},
            enabled=True,
        )
        _, _, data = mock_call.call_args[0]
        assert data == {
            "rule_id": RULE_ID,
            "group_name": "g2",
            "alert_name": "NewName",
            "expr": "up == 1",
            "for_duration": "",
            "labels": {},
            "annotations": {"summary": "s"},
            "enabled": True,
        }

    @patch.object(Client, "call_json_rpc")
    def test_delete_alert_rules(self, mock_call):
        self._capture_call(mock_call)
        shell.client.delete_alert_rules([RULE_ID])
        _, method_name, data = mock_call.call_args[0]
        assert method_name == "delete_alert_rules"
        assert data == {"rule_ids": [RULE_ID]}

    @patch.object(Client, "call_json_rpc")
    def test_create_alert_target(self, mock_call):
        self._capture_call(mock_call)
        shell.client.create_alert_target(
            "ops-dingtalk",
            "dingtalk",
            enabled=True,
            config={"webhook_url": "https://x"},
            template=None,
            subject_template=None,
        )
        url, method_name, data = mock_call.call_args[0]
        assert url == shell.client.alerts_url
        assert method_name == "create_alert_target"
        assert data == {
            "name": "ops-dingtalk",
            "target_type": "dingtalk",
            "enabled": True,
            "config": {"webhook_url": "https://x"},
        }

    @patch.object(Client, "call_json_rpc")
    def test_update_alert_target_omits_unset(self, mock_call):
        self._capture_call(mock_call)
        shell.client.update_alert_target(
            TARGET_ID, enabled=True, template=None
        )
        _, method_name, data = mock_call.call_args[0]
        assert method_name == "update_alert_target"
        assert data == {
            "target_id": TARGET_ID,
            "enabled": True,
            "template": None,
        }

    @patch.object(Client, "call_json_rpc")
    def test_delete_alert_targets(self, mock_call):
        self._capture_call(mock_call)
        shell.client.delete_alert_targets([TARGET_ID])
        _, method_name, data = mock_call.call_args[0]
        assert method_name == "delete_alert_targets"
        assert data == {"target_ids": [TARGET_ID]}

    @patch.object(Client, "call_json_rpc")
    def test_test_alert_target(self, mock_call):
        self._capture_call(mock_call)
        shell.client.test_alert_target(TARGET_ID)
        _, method_name, data = mock_call.call_args[0]
        assert method_name == "test_alert_target"
        assert data == {"target_id": TARGET_ID}

    @patch.object(Client, "call_json_rpc")
    def test_get_alert_rules_with_query(self, mock_call):
        self._capture_call(mock_call)
        shell.client.get_alert_rules(
            filters={"severity": "critical"},
            pagination={"page": 1, "page_size": 50},
            sort=["-created_at"],
            search="cpu",
        )
        _, method_name = mock_call.call_args[0][:2]
        kwargs = mock_call.call_args.kwargs
        assert method_name == "get_alert_rules"
        assert kwargs["filters"] == {"severity": "critical"}
        assert kwargs["pagination"] == {"page": 1, "page_size": 50}
        assert kwargs["sort"] == ["-created_at"]
        assert kwargs["search"] == "cpu"
