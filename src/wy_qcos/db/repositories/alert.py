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

from sqlalchemy import select

from wy_qcos.db.models import AlertRule, AlertTarget
from wy_qcos.db.repositories import BaseRepository

logger = logging.getLogger(__name__)


class AlertRuleRepository(BaseRepository):
    """Database operations for AlertRule."""

    def create_alert_rule(self, rule_data: dict):
        """Create a new alert rule.

        Args:
            rule_data: dict with rule fields

        Returns:
            (success, error, rule_record)
        """
        try:
            db_record = AlertRule(**rule_data)
            self._db_session.add(db_record)
            self._db_session.commit()
            self._db_session.refresh(db_record)
            return True, None, db_record
        except Exception as e:
            self._db_session.rollback()
            return False, str(e), None

    def get_alert_rule_by_uuid(self, rule_id):
        """Get alert rule by UUID.

        Args:
            rule_id: alert rule UUID

        Returns:
            (success, error, rule_record)
        """
        return self.get_by_uuid(AlertRule, str(rule_id))

    def get_alert_rule_by_name(self, group_name: str, alert_name: str):
        """Get alert rule by group name and alert name.

        Args:
            group_name: rule group name
            alert_name: alert name

        Returns:
            (success, error, rule_record)
        """
        try:
            query = select(AlertRule).where(
                AlertRule.group_name == group_name,
                AlertRule.alert_name == alert_name,
            )
            result = self._db_session.execute(query)
            record = result.scalars().first()
            return True, None, record
        except Exception as e:
            return False, str(e), None

    def get_alert_rules(self, filters: dict | None = None):
        """Get all alert rules with optional filtering.

        Args:
            filters: dict of filter conditions

        Returns:
            (success, error, list_of_rules)
        """
        return self.get_all(AlertRule, filters=filters)

    def update_alert_rule(self, rule_id, rule_data: dict):
        """Update alert rule by UUID.

        Args:
            rule_id: alert rule UUID
            rule_data: dict with fields to update

        Returns:
            (success, error, rule_record)
        """
        try:
            success, error, record = self.get_by_uuid(AlertRule, str(rule_id))
            if not success or record is None:
                return False, error or "Alert rule not found", None
            for key, value in rule_data.items():
                if hasattr(record, key):
                    setattr(record, key, value)
            self._db_session.commit()
            self._db_session.refresh(record)
            return True, None, record
        except Exception as e:
            self._db_session.rollback()
            return False, str(e), None

    def delete_alert_rule(self, rule_id):
        """Delete alert rule by UUID.

        Args:
            rule_id: alert rule UUID

        Returns:
            (success, error)
        """
        try:
            success, error, record = self.get_by_uuid(AlertRule, str(rule_id))
            if not success or record is None:
                return False, error or "Alert rule not found"
            self._db_session.delete(record)
            self._db_session.commit()
            return True, None
        except Exception as e:
            self._db_session.rollback()
            return False, str(e)


class AlertTargetRepository(BaseRepository):
    """Database operations for AlertTarget."""

    def create_alert_target(self, target_data: dict):
        """Create a new alert target.

        Args:
            target_data: dict with target fields

        Returns:
            (success, error, target_record)
        """
        try:
            db_record = AlertTarget(**target_data)
            self._db_session.add(db_record)
            self._db_session.commit()
            self._db_session.refresh(db_record)
            return True, None, db_record
        except Exception as e:
            self._db_session.rollback()
            return False, str(e), None

    def get_alert_target_by_uuid(self, target_id):
        """Get alert target by UUID.

        Args:
            target_id: alert target UUID

        Returns:
            (success, error, target_record)
        """
        return self.get_by_uuid(AlertTarget, str(target_id))

    def get_alert_targets(self, filters: dict | None = None):
        """Get all alert targets with optional filtering.

        Args:
            filters: dict of filter conditions

        Returns:
            (success, error, list_of_targets)
        """
        return self.get_all(AlertTarget, filters=filters)

    def update_alert_target(self, target_id, target_data: dict):
        """Update alert target by UUID.

        Args:
            target_id: alert target UUID
            target_data: dict with fields to update

        Returns:
            (success, error, target_record)
        """
        try:
            success, error, record = self.get_by_uuid(
                AlertTarget, str(target_id)
            )
            if not success or record is None:
                return False, error or "Alert target not found", None
            for key, value in target_data.items():
                if hasattr(record, key):
                    setattr(record, key, value)
            self._db_session.commit()
            self._db_session.refresh(record)
            return True, None, record
        except Exception as e:
            self._db_session.rollback()
            return False, str(e), None

    def delete_alert_target(self, target_id):
        """Delete alert target by UUID.

        Args:
            target_id: alert target UUID

        Returns:
            (success, error)
        """
        try:
            success, error, record = self.get_by_uuid(
                AlertTarget, str(target_id)
            )
            if not success or record is None:
                return False, error or "Alert target not found"
            self._db_session.delete(record)
            self._db_session.commit()
            return True, None
        except Exception as e:
            self._db_session.rollback()
            return False, str(e)
