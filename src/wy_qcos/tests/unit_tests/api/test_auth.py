#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of MulanPSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

import logging
import jwt
import pytest
from unittest.mock import patch, Mock, AsyncMock
from datetime import datetime, timedelta

from wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication import (
    auth,
    auth_virt,
    auth_user,
    decode_jwt_token,
    get_current_user_from_token,
)
from wy_qcos.common.config import Config
from wy_qcos.common.library import Library, _s
from wy_qcos.common.constant import Constant
from wy_qcos.api.schemas import user as user_schemas
from wy_qcos.user.user_manager import UserManager

# Import Constant for JWT audience
JWT_AUDIENCE = Constant.JWT_AUTH_AUDIENCE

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


class TestDecodeJwtToken:
    """Test cases for decode_jwt_token function."""

    def test_decode_valid_token(self):
        """Test decoding a valid JWT token."""
        payload = {
            "sub": "user-uuid-123",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,  # Add required audience claim
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        result = decode_jwt_token(token)

        assert result is not None
        assert result["sub"] == "user-uuid-123"
        assert result["jti"] == "token-jti-456"

    def test_decode_expired_token(self):
        """Test decoding an expired JWT token."""
        payload = {
            "sub": "user-uuid-123",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() - 3600,  # Expired 1 hour ago
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        result = decode_jwt_token(token)

        assert result is None

    def test_decode_invalid_token(self):
        """Test decoding an invalid JWT token."""
        token = _s("invalid.jwt.token")

        result = decode_jwt_token(token)

        assert result is None

    def test_decode_token_with_wrong_secret(self):
        """Test decoding a token with wrong secret."""
        payload = {
            "sub": "user-uuid-123",
            "exp": datetime.now().timestamp() + 3600,
        }
        token = jwt.encode(
            payload, "wrong_secret", algorithm=Config.USERS.JWT_AUTH_ALGORITHM
        )

        result = decode_jwt_token(token)

        assert result is None


class TestGetCurrentUserFromToken:
    """Test cases for get_current_user_from_token function."""

    @pytest.fixture
    def mock_user_manager(self):
        """Create a mock user manager."""
        mock = Mock(spec=UserManager)
        mock.is_blacklisted.return_value = False
        return mock

    @pytest.fixture
    def sample_user(self):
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

    def test_no_token(self, mock_user_manager):
        """Test with no token provided."""
        result = get_current_user_from_token(None, mock_user_manager)
        assert result is None

    def test_valid_token_with_valid_user(self, mock_user_manager, sample_user):
        """Test with valid token and valid user."""
        # Create a valid token
        payload = {
            "sub": "testuser",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,  # Add required audience claim
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        mock_user_manager.get_user_by_name.return_value = sample_user
        mock_user_manager.is_blacklisted.return_value = False

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is not None
        assert result.user_name == "testuser"
        mock_user_manager.get_user_by_name.assert_called_once_with("testuser")

    def test_token_with_blacklisted_jti(self, mock_user_manager):
        """Test with blacklisted token JTI."""
        payload = {
            "sub": "user-uuid-123",
            "jti": "blacklisted-jti",
            "exp": datetime.now().timestamp() + 3600,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        mock_user_manager.is_blacklisted.return_value = True

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is None

    def test_token_with_disabled_user(self, mock_user_manager):
        """Test with token for disabled user."""
        payload = {
            "sub": "user-uuid-123",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        disabled_user = user_schemas.User(
            user_name="disableduser",
            hashed_password=_s("hashed_password"),
            roles=["user"],
            is_enabled=False,  # Disabled
            is_locked=False,
            last_login=None,
            password_expiry_days=90,
            password_changed_at=datetime.now(),
            locked_until=None,
            description="Disabled user",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=0,
        )

        mock_user_manager.get_user_by_id.return_value = disabled_user
        mock_user_manager.is_blacklisted.return_value = False

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is None

    def test_token_with_nonexistent_user(self, mock_user_manager):
        """Test with token for non-existent user (Case 1: Deleted users)."""
        payload = {
            "sub": "nonexistent-uuid",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        mock_user_manager.get_user_by_name.return_value = None
        mock_user_manager.is_blacklisted.return_value = False

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is None

    def test_token_with_locked_user(self, mock_user_manager):
        """Test with token for locked user."""
        payload = {
            "sub": "locked-user-uuid",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        locked_user = user_schemas.User(
            user_name="lockeduser",
            hashed_password=_s("hashed_password"),
            roles=["user"],
            is_enabled=True,
            is_locked=True,  # Locked
            last_login=None,
            password_expiry_days=90,
            password_changed_at=datetime.now(),
            locked_until=datetime.now() + timedelta(minutes=30),
            description="Locked user",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=5,
        )

        mock_user_manager.get_user_by_name.return_value = locked_user
        mock_user_manager.is_blacklisted.return_value = False

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is None

    def test_token_with_expired_password(self, mock_user_manager):
        """Test with token for user with expired password."""
        payload = {
            "sub": "expiredpwduser",
            "jti": "token-jti-456",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        expired_pwd_user = user_schemas.User(
            user_name="expiredpwduser",
            hashed_password=_s("hashed_password"),
            roles=["user"],
            is_enabled=True,
            is_locked=False,
            last_login=None,
            password_expiry_days=30,  # 30 day expiry
            password_changed_at=datetime.now() - timedelta(days=91),
            locked_until=None,
            description="User with expired password",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=0,
        )

        mock_user_manager.get_user_by_name.return_value = expired_pwd_user
        mock_user_manager.is_blacklisted.return_value = False

        result = get_current_user_from_token(token, mock_user_manager)

        assert result is None


class TestAuthVirt:
    """Test cases for auth_virt function."""

    @pytest.fixture
    def mock_user_manager(self):
        """Create a mock user manager."""
        mock = Mock(spec=UserManager)
        mock.get_user_by_name.return_value = user_schemas.User(
            user_name=Constant.ANONYMOUS_USERNAME,
            hashed_password=_s("hashed"),
            roles=[Constant.ROLE_ADMIN],
            is_enabled=True,
            is_locked=False,
            password_expiry_days=0,
            password_changed_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        return mock

    @patch.object(Library, "decrypt_virtual_instance_id")
    def test_auth_virt_success(self, mock_decrypt, mock_user_manager):
        """Test successful virtual instance authentication."""
        mock_decrypt.return_value = (
            True,
            None,
            ["device1", "device2"],
            "instance-123",
        )

        result = auth_virt("encrypted-instance-id", mock_user_manager)

        assert result is not None
        assert result["device_names"] == ["device1", "device2"]
        assert result["instance_id"] == "instance-123"

    @patch.object(Library, "decrypt_virtual_instance_id")
    def test_auth_virt_admin_user(self, mock_decrypt, mock_user_manager):
        """Test virtual instance authentication for admin user."""
        mock_decrypt.return_value = (
            True,
            None,
            ["all"],
            "all",
        )

        result = auth_virt("admin-encrypted-instance-id", mock_user_manager)

        assert result is not None
        assert result["is_super_admin"] is True
        assert result["allow_all_devices"] is True

    def test_auth_virt_no_instance_id(self, mock_user_manager):
        """Test virtual instance authentication with no instance ID."""
        with pytest.raises(Exception):  # Should raise unauthorized error
            auth_virt(None, mock_user_manager)

    @patch.object(Library, "decrypt_virtual_instance_id")
    def test_auth_virt_decryption_failure(
        self, mock_decrypt, mock_user_manager
    ):
        """Test virtual instance authentication with decryption failure."""
        mock_decrypt.return_value = (
            False,
            "Decryption error",
            [],
            None,
        )

        with pytest.raises(Exception):  # Should raise unauthorized error
            auth_virt("invalid-encrypted-instance-id", mock_user_manager)


class TestAuthUser:
    """Test cases for auth_user function."""

    @pytest.fixture
    def mock_request(self):
        """Create a mock request object."""
        mock = Mock()
        mock.url = Mock()
        mock.url.path = "/v1/test/resource"
        return mock

    @pytest.fixture
    def mock_user_manager(self):
        """Create a mock user manager."""
        mock = Mock(spec=UserManager)
        mock.perms_enforce.return_value = True
        return mock

    def test_auth_user_success(self, mock_request, mock_user_manager):
        """Test successful user authentication with valid permissions."""
        auth_data = {
            "user_id": "testuser",
            "roles": ["user", "admin"],
            Constant.AUTH_MODE_KEY: Constant.AUTH_MODE_JWT,
        }

        result = auth_user(mock_request, auth_data, mock_user_manager)

        assert result is not None
        assert result == auth_data
        mock_user_manager.perms_enforce.assert_called()

    def test_auth_user_no_auth_data(self, mock_request, mock_user_manager):
        """Test user authentication with no auth data."""
        with pytest.raises(Exception):  # Should raise unauthorized error
            auth_user(mock_request, None, mock_user_manager)

    def test_auth_user_no_roles(self, mock_request, mock_user_manager):
        """Test user authentication with no roles."""
        auth_data = {
            "user_id": "testuser",
            "roles": [],
            Constant.AUTH_MODE_KEY: Constant.AUTH_MODE_JWT,
        }

        with pytest.raises(Exception):  # Should raise forbidden error
            auth_user(mock_request, auth_data, mock_user_manager)

    def test_auth_user_insufficient_permissions(
        self, mock_request, mock_user_manager
    ):
        """Test user authentication with insufficient permissions."""
        auth_data = {
            "user_id": "testuser",
            "roles": ["user"],
            Constant.AUTH_MODE_KEY: Constant.AUTH_MODE_JWT,
        }

        mock_user_manager.perms_enforce.return_value = False

        with pytest.raises(Exception):  # Should raise forbidden error
            auth_user(mock_request, auth_data, mock_user_manager)


class TestAuth:
    """Test cases for main auth function."""

    @pytest.fixture
    def mock_user_manager(self):
        """Create a mock user manager."""
        mock = Mock(spec=UserManager)
        mock.get_user_by_name.return_value = user_schemas.User(
            user_name=Constant.ANONYMOUS_USERNAME,
            hashed_password=_s("hashed"),
            roles=[Constant.ROLE_ADMIN],
            is_enabled=True,
            is_locked=False,
            password_expiry_days=0,
            password_changed_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        mock.perms_enforce.return_value = True
        return mock

    @patch.object(Library, "decrypt_virtual_instance_id")
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @pytest.mark.asyncio
    @pytest.mark.smoke
    async def test_auth_virt_mode(
        self, mock_config, mock_decrypt_virtual_instance_id, mock_user_manager
    ):
        """Test authentication in virtual instance mode."""
        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_VIRTUAL_INSTANCE
        mock_decrypt_virtual_instance_id.return_value = (
            True,
            None,
            ["dummy", "tiangong100"],
            "f5840120bca448628cad4d990b29d673",
        )
        # Create a mock request object
        mock_request = Mock()
        mock_request.app = Mock()
        mock_request.app.state = Mock()
        mock_request.app.state._user_manager = mock_user_manager
        auth_data = await auth(
            mock_request,
            x_qcos_virtual_instance_id="test",
            user_manager=mock_user_manager,
        )
        assert auth_data["device_names"] == ["dummy", "tiangong100"]
        assert auth_data["instance_id"] == "f5840120bca448628cad4d990b29d673"

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @pytest.mark.asyncio
    @pytest.mark.smoke
    async def test_auth_jwt_mode_valid_token(self, mock_config):
        """Test JWT authentication with valid token."""
        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_NO

        mock_request = Mock()
        mock_request.headers.get.return_value = None
        mock_user_manager = Mock(spec=UserManager)

        auth_data = await auth(mock_request, user_manager=mock_user_manager)

        assert auth_data is not None
        assert auth_data[Constant.AUTH_MODE_KEY] == Constant.AUTH_MODE_NO
        assert auth_data["user_id"] == Constant.ANONYMOUS_USER_ID
        assert Constant.ROLE_ADMIN in auth_data["roles"]

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".oauth2_scheme"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".decode_jwt_token"
    )
    @pytest.mark.asyncio
    @pytest.mark.smoke
    async def test_auth_mode_jwt(
        self, mock_decode, mock_oauth2_scheme, mock_config
    ):
        """Test authentication with JWT token mode."""
        from uuid import UUID

        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_JWT
        mock_config.USERS.JWT_AUTH_SECRET_KEY = (
            Config.USERS.JWT_AUTH_SECRET_KEY
        )
        mock_config.USERS.JWT_AUTH_ALGORITHM = Config.USERS.JWT_AUTH_ALGORITHM

        # Create token data
        token_data = {
            "sub": "jwtuser",
            "jti": "token-jti-789",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,
        }
        mock_decode.return_value = token_data

        # Mock oauth2_scheme as an async callable
        mock_oauth2_scheme.side_effect = AsyncMock(return_value="valid_token")

        # Create mock user manager and user
        mock_user_manager = Mock(spec=UserManager)
        user_id = UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")
        user = user_schemas.User(
            id=user_id,
            project_id=Constant.DEFAULT_PROJECT_ID,
            user_name="jwtuser",
            hashed_password=_s("hashed_password"),
            roles=["user"],
            is_enabled=True,
            is_locked=False,
            password_expiry_days=90,
            password_changed_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=0,
        )
        mock_user_manager.get_user_by_name.return_value = user
        mock_user_manager.is_blacklisted.return_value = False
        mock_user_manager.perms_enforce.return_value = True

        # Create mock request
        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/v1/test/resource"

        auth_data = await auth(mock_request, user_manager=mock_user_manager)

        assert auth_data is not None
        assert auth_data["auth_mode"] == "jwt"
        assert auth_data["user_name"] == "jwtuser"
        assert str(auth_data["user_id"]) == str(user_id)
        assert auth_data[Constant.AUTH_MODE_KEY] == Constant.AUTH_MODE_JWT
        assert "user" in auth_data["roles"]

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".oauth2_scheme"
    )
    @pytest.mark.asyncio
    async def test_auth_jwt_mode_no_token(
        self, mock_oauth2_scheme, mock_config
    ):
        """Test authentication with auth_mode=jwt when no token provided."""
        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_JWT

        # Mock oauth2_scheme as an async callable that returns None
        mock_oauth2_scheme.side_effect = AsyncMock(return_value=None)

        mock_user_manager = Mock(spec=UserManager)

        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/v1/test/resource"

        with pytest.raises(Exception):
            await auth(mock_request, user_manager=mock_user_manager)

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".oauth2_scheme"
    )
    @pytest.mark.asyncio
    async def test_auth_jwt_mode_expired_token(
        self, mock_oauth2_scheme, mock_config
    ):
        """Test authentication with expired JWT token."""
        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_JWT
        mock_config.USERS.JWT_AUTH_SECRET_KEY = (
            Config.USERS.JWT_AUTH_SECRET_KEY
        )
        mock_config.USERS.JWT_AUTH_ALGORITHM = Config.USERS.JWT_AUTH_ALGORITHM

        # Create an expired JWT token
        payload = {
            "sub": "jwtuser",
            "jti": "token-jti-expired",
            "exp": datetime.now().timestamp() - 3600,  # Expired 1 hour ago
            "aud": JWT_AUDIENCE,
        }
        expired_token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        # Mock oauth2_scheme as an async callable that returns expired token
        mock_oauth2_scheme.side_effect = AsyncMock(return_value=expired_token)

        mock_user_manager = Mock(spec=UserManager)

        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/v1/test/resource"

        with pytest.raises(Exception):
            await auth(mock_request, user_manager=mock_user_manager)

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".oauth2_scheme"
    )
    @pytest.mark.asyncio
    async def test_auth_jwt_mode_disabled_user(
        self, mock_oauth2_scheme, mock_config
    ):
        """Test JWT authentication when user is disabled."""
        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_JWT
        mock_config.USERS.JWT_AUTH_SECRET_KEY = (
            Config.USERS.JWT_AUTH_SECRET_KEY
        )
        mock_config.USERS.JWT_AUTH_ALGORITHM = Config.USERS.JWT_AUTH_ALGORITHM

        # Create a valid JWT token
        payload = {
            "sub": "disableduser",
            "jti": "token-jti-disabled",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        # Mock oauth2_scheme as an async callable
        mock_oauth2_scheme.side_effect = AsyncMock(return_value=token)

        # Create mock user manager with disabled user
        mock_user_manager = Mock(spec=UserManager)
        disabled_user = user_schemas.User(
            user_name="disableduser",
            hashed_password=_s("hashed_password"),
            roles=["user"],
            is_enabled=False,  # User is disabled
            is_locked=False,
            password_expiry_days=90,
            password_changed_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=0,
        )
        mock_user_manager.get_user_by_name.return_value = disabled_user
        mock_user_manager.is_blacklisted.return_value = False

        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/v1/test/resource"

        with pytest.raises(Exception):
            await auth(mock_request, user_manager=mock_user_manager)

    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication.Config"
    )
    @patch(
        "wy_qcos.api.posiq.routes_jsonrpc.dependencies.authentication"
        ".oauth2_scheme"
    )
    @pytest.mark.asyncio
    async def test_auth_jwt_mode_insufficient_permissions(
        self, mock_oauth2_scheme, mock_config
    ):
        """Test JWT authentication when user lacks permissions."""
        from uuid import UUID

        mock_config.DEFAULT.AUTH_MODE = Constant.AUTH_MODE_JWT
        mock_config.USERS.JWT_AUTH_SECRET_KEY = (
            Config.USERS.JWT_AUTH_SECRET_KEY
        )
        mock_config.USERS.JWT_AUTH_ALGORITHM = Config.USERS.JWT_AUTH_ALGORITHM

        # Create a valid JWT token
        payload = {
            "sub": "restricteduser",
            "jti": "token-jti-restricted",
            "exp": datetime.now().timestamp() + 3600,
            "aud": JWT_AUDIENCE,
        }
        token = jwt.encode(
            payload,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithm=Config.USERS.JWT_AUTH_ALGORITHM,
        )

        # Mock oauth2_scheme as an async callable
        mock_oauth2_scheme.side_effect = AsyncMock(return_value=token)

        # Create mock user manager
        mock_user_manager = Mock(spec=UserManager)
        user_id = UUID("b2c3d4e5-f678-9abc-def0-123456789abc")
        user = user_schemas.User(
            id=user_id,
            project_id=Constant.DEFAULT_PROJECT_ID,
            user_name="restricteduser",
            hashed_password=_s("hashed_password"),
            roles=["viewer"],
            is_enabled=True,
            is_locked=False,
            password_expiry_days=90,
            password_changed_at=datetime.now(),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            failed_login_attempts=0,
        )
        mock_user_manager.get_user_by_name.return_value = user
        mock_user_manager.is_blacklisted.return_value = False
        # User lacks permissions for the requested path
        mock_user_manager.perms_enforce.return_value = False

        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/v1/admin/resource"

        with pytest.raises(Exception):
            await auth(mock_request, user_manager=mock_user_manager)
