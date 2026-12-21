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

"""Unit tests for the terminal file routes' authentication dependency."""

import logging
from datetime import datetime
from unittest.mock import Mock, patch

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from wy_qcos.api.posiq.routes_rest.terminal_files import (
    get_current_terminal_user,
)
from wy_qcos.api.schemas import user as user_schemas
from wy_qcos.common.config import Config
from wy_qcos.common.constant import Constant
from wy_qcos.common.library import _s
from wy_qcos.user.user_manager import UserManager

# Test-only JWT secret key. The config default is an empty string, which
# PyJWT rejects for HMAC algorithms when no config file is loaded.
TEST_JWT_SECRET_KEY = _s("test-jwt-secret-key-for-unit-tests")

# Suppress warning logs during tests (expected warnings for invalid tokens)
logging.getLogger(
    "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
).setLevel(logging.ERROR)


@pytest.fixture(autouse=True)
def jwt_secret_key():
    """Provide a non-empty JWT secret key for all tests in this module."""
    with patch.object(
        Config.USERS, "JWT_AUTH_SECRET_KEY", TEST_JWT_SECRET_KEY
    ):
        yield


@pytest.fixture
def mock_request():
    """Create a mock request (unused by the dependency itself)."""
    return Mock()


@pytest.fixture
def mock_user_manager():
    """Create a mock user manager."""
    mock = Mock(spec=UserManager)
    mock.is_blacklisted.return_value = False
    return mock


@pytest.fixture
def sample_user():
    """Create a sample user for testing."""
    return user_schemas.User(
        user_name="testuser",
        hashed_password=_s("hashed_password"),
        roles=["user"],
        is_enabled=True,
        is_locked=False,
        last_login=None,
        password_expiry_days=90,
        password_changed_at=datetime.now(),
        locked_until=None,
        description="Test user",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        failed_login_attempts=0,
    )


def _bearer_credentials(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


class TestNoAuthMode:
    """AUTH_MODE=no must not require a JWT (matches terminal WS route)."""

    def test_no_credentials_returns_anonymous(
        self, mock_request, mock_user_manager
    ):
        with patch.object(Config.DEFAULT, "AUTH_MODE", Constant.AUTH_MODE_NO):
            user = get_current_terminal_user(
                mock_request, None, mock_user_manager
            )
        assert user is not None
        assert str(user.id) == Constant.ANONYMOUS_USER_ID
        assert user.user_name == Constant.ANONYMOUS_USERNAME

    def test_webui_placeholder_token_returns_anonymous(
        self, mock_request, mock_user_manager
    ):
        """The WebUI stores the literal token ``no-auth`` in no-auth mode.

        It is not a JWT; validating it used to yield 401
        ``invalid or expired token`` on every file operation.
        """
        with patch.object(Config.DEFAULT, "AUTH_MODE", Constant.AUTH_MODE_NO):
            user = get_current_terminal_user(
                mock_request,
                _bearer_credentials("no-auth"),
                mock_user_manager,
            )
        assert user is not None
        assert user.user_name == Constant.ANONYMOUS_USERNAME


class TestJwtAuthMode:
    """AUTH_MODE=jwt keeps requiring a valid bearer token."""

    def test_missing_credentials_rejected(
        self, mock_request, mock_user_manager
    ):
        with patch.object(Config.DEFAULT, "AUTH_MODE", Constant.AUTH_MODE_JWT):
            with pytest.raises(HTTPException) as exc_info:
                get_current_terminal_user(
                    mock_request, None, mock_user_manager
                )
        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "missing bearer token"

    def test_invalid_token_rejected(self, mock_request, mock_user_manager):
        with patch.object(Config.DEFAULT, "AUTH_MODE", Constant.AUTH_MODE_JWT):
            with pytest.raises(HTTPException) as exc_info:
                get_current_terminal_user(
                    mock_request,
                    _bearer_credentials("not-a-jwt"),
                    mock_user_manager,
                )
        assert exc_info.value.status_code == 401
        assert exc_info.value.detail == "invalid or expired token"

    def test_valid_token_returns_user(
        self, mock_request, mock_user_manager, sample_user
    ):
        payload = {
            "sub": "testuser",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
            "aud": Constant.JWT_AUTH_AUDIENCE,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )
        mock_user_manager.get_user_by_name.return_value = sample_user

        with patch.object(Config.DEFAULT, "AUTH_MODE", Constant.AUTH_MODE_JWT):
            user = get_current_terminal_user(
                mock_request,
                _bearer_credentials(token),
                mock_user_manager,
            )
        assert user is not None
        assert user.user_name == "testuser"
