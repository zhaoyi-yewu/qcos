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

from .base import Base
from .base import ArrayType, GUID
from .device import Device
from .project import Project
from .user import User
from .user import Role
from .user import UserRole
from .user import LoginLog
from .user import TokenBlacklist
from .job import Job
from .flavor import Flavor
from .device_group import DeviceGroup
from .device_availability import DeviceAvailabilityHourly
from .flavor_device_group import FlavorDeviceGroup
from .ai_document_chunk import AiDocumentChunk
from .alert import AlertRule, AlertTarget
