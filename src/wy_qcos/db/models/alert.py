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

import uuid
from typing import ClassVar

from sqlalchemy import (
    Boolean,
    Column,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.sql.schema import Table

from wy_qcos.db.models.base import BaseTable, GUID


class AlertRule(BaseTable):
    """AlertRule table - Prometheus alerting rule managed by QCOS."""

    __tablename__ = "alert_rules"
    __table__: ClassVar[Table]
    __table_args__ = (
        UniqueConstraint(
            "group_name",
            "alert_name",
            name="uq_alert_rules_group_alert",
        ),
    )

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    group_name = Column(String(128), nullable=False)
    alert_name = Column(String(128), nullable=False)
    expr = Column(Text, nullable=False)
    for_duration = Column(String(32), nullable=False, default="")
    labels = Column(JSON, nullable=True, default=dict)
    annotations = Column(JSON, nullable=True, default=dict)
    enabled = Column(Boolean, nullable=False, default=True)
    is_default = Column(Boolean, nullable=False, default=False)


class AlertTarget(BaseTable):
    """AlertTarget table - notification target for alerts.

    The ``config`` JSON column holds type-specific settings. Secret
    values (password / secret / token keys) are stored encrypted with
    the QCOS Fernet key and are masked in API responses. The optional
    ``template`` column overrides the built-in notification template;
    an empty value means the default template is used.
    """

    __tablename__ = "alert_targets"
    __table__: ClassVar[Table]

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    name = Column(String(128), nullable=False, unique=True)
    target_type = Column(String(32), nullable=False)
    enabled = Column(Boolean, nullable=False, default=False)
    config = Column(JSON, nullable=True, default=dict)
    template = Column(Text, nullable=True, default=None)
    subject_template = Column(String(256), nullable=True, default=None)
