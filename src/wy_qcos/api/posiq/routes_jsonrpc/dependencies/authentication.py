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
import uuid
import jwt
from jwt.exceptions import PyJWTError
from uuid import UUID

from fastapi import Depends, Header, Request
from fastapi.security import OAuth2PasswordBearer

from wy_qcos.api.posiq.routes_jsonrpc import errors as jsonrpc_errors
from wy_qcos.api.schemas import user as user_schemas
from wy_qcos.common.config import Config
from wy_qcos.common.constant import Constant
from wy_qcos.common.library import Library
from wy_qcos.user.user_manager import UserManager

logger = logging.getLogger(__name__)


# OAuth2 scheme for JWT token extraction
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"/{Constant.API_VERSION}/auth/login", auto_error=False
)


def get_user_manager(request: Request) -> UserManager:
    """Get user manager from request state.

    This function retrieves the UserManager instance from the FastAPI
    application state. It is used as a dependency in routes that need
    to perform user management operations.

    Args:
        request: FastAPI request object containing app state

    Returns:
        UserManager instance from application state
    """
    return request.app.state._user_manager


def decode_jwt_token(token: str) -> dict | None:
    """Decode JWT token manually.

    This function decodes a JWT token using the SECRET key.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload as dictionary, or None if invalid
    """
    try:
        payload = jwt.decode(
            token,
            Config.USERS.JWT_AUTH_SECRET_KEY,
            algorithms=[Config.USERS.JWT_AUTH_ALGORITHM],
            audience=Constant.JWT_AUTH_AUDIENCE,
            options={"verify_exp": True},
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("JWT token has expired")
        return None
    except PyJWTError as e:
        logger.warning(f"Invalid JWT token: {e}")
        return None


def build_anonymous_user() -> user_schemas.User:
    """Build the anonymous user used when ``AUTH_MODE`` is ``no``.

    The terminal REST / WebSocket routes authenticate on their own
    (they do not go through the JSON-RPC ``auth`` dependency), so they
    share this helper to stay consistent with the no-auth behaviour of
    the main API.

    Returns:
        Anonymous user object with the well-known anonymous user id.
    """
    return user_schemas.User(
        id=uuid.UUID(Constant.ANONYMOUS_USER_ID),
        user_name=Constant.ANONYMOUS_USERNAME,
        hashed_password="",  # placeholder; never used in this path
        password_expiry_days=None,
    )


def get_current_user_from_token(
    token: str | None, user_manager: UserManager
) -> user_schemas.User | None:
    """Extract and validate current user from JWT token.

    This function decodes the JWT token and retrieves the
    corresponding user. It validates token validity, blacklist
    status, and all user account conditions.

    Validation checks (in order):
    1. Token must be present and decodable
    2. Token must not be blacklisted
    3. User must exist (Case 1: Deleted users with valid
    tokens are rejected)
    4. User account must be enabled
    5. User account must not be locked
    6. User password must not be expired

    Args:
        token: JWT token string
        user_manager: UserManager instance for user lookup

    Returns:
        User object if all validations pass, None otherwise
    """
    if not token:
        return None

    try:
        # Decode JWT token manually
        user_data = decode_jwt_token(token)

        if not user_data or "sub" not in user_data:
            logger.warning("Token decode failed or 'sub' claim missing")
            return None

        # Check if token is blacklisted
        token_jti = user_data.get("jti")
        logger.debug(f"Checking blacklist for token jti: {token_jti}")

        if token_jti and user_manager.is_blacklisted(token_jti):
            logger.warning(
                f"Token {token_jti} is blacklisted, rejecting access"
            )
            return None

        # Retrieve user from manager using user name from token
        user = user_manager.get_user_by_name(user_data["sub"])

        # Case 1: User has been deleted after token was issued
        if not user:
            logger.warning(
                f"User '{user_data['sub']}' not found - "
                "account may have been deleted"
            )
            return None

        # User account is disabled
        if not user.is_enabled:
            logger.warning(f"User '{user_data['sub']}' is disabled")
            return None

        # User is locked
        if user.is_locked:
            logger.warning(f"User '{user_data['sub']}' is locked")
            return None

        # Password has expired
        if UserManager.is_password_expired(user):
            logger.warning(f"User '{user_data['sub']}' password has expired")
            return None

        logger.debug(f"User '{user_data['sub']}' authenticated successfully")
        return user
    except Exception as e:
        logger.error(f"Token validation failed: {e}", exc_info=True)
        return None


async def auth(
    request: Request,
    x_qcos_virtual_instance_id: str | None = Header(
        None, alias="x-qcos-virtual-instance-id"
    ),
    user_manager: UserManager = Depends(get_user_manager),
):
    """Main authentication dependency for API endpoints.

    This function handles authentication for both virtual instance mode
    and user management mode.

    Args:
        request: HTTP request object for path-based permission checking
        x_qcos_virtual_instance_id: Virtual instance ID from header
            (for virt mode)
        user_manager: UserManager instance for user operations

    Returns:
        Authentication data dictionary containing user info and roles

    Raises:
        Various JSON-RPC errors based on authentication failures
    """
    auth_data: dict[str, list[str] | str | bool | None] | None = None

    # No authentication
    if Config.DEFAULT.AUTH_MODE == Constant.AUTH_MODE_NO:
        auth_data = {
            Constant.AUTH_MODE_KEY: Constant.AUTH_MODE_NO,
            "user_id": Constant.ANONYMOUS_USER_ID,
            "user_name": Constant.ANONYMOUS_USERNAME,
            "project_id": Constant.DEFAULT_PROJECT_ID,
            "roles": [Constant.ROLE_ADMIN],
            "is_super_admin": True,
            "is_project_admin": True,
        }
        return auth_data

    # Virtual instance authentication
    if Config.DEFAULT.AUTH_MODE == Constant.AUTH_MODE_VIRTUAL_INSTANCE:
        auth_data = auth_virt(x_qcos_virtual_instance_id, user_manager)
        return auth_user(request, auth_data, user_manager)

    # JWT authentication (when user management is enabled)
    if Config.DEFAULT.AUTH_MODE == Constant.AUTH_MODE_JWT:
        # Extract token from Authorization header
        access_token = await oauth2_scheme(request)

        # Get current user from token
        current_user = get_current_user_from_token(access_token, user_manager)

        auth_data = None
        if current_user:
            # Get roles from user_roles association table
            user_roles = (
                current_user.get_role_names()
                if hasattr(current_user, "get_role_names")
                else current_user.roles
            )
            is_project_admin = False
            is_super_admin = False
            if Constant.ROLE_ADMIN in user_roles:
                is_super_admin = True
                is_project_admin = True
            auth_data = {
                Constant.AUTH_MODE_KEY: Constant.AUTH_MODE_JWT,
                "user_id": str(current_user.id),
                "user_name": current_user.user_name,
                "project_id": str(current_user.project_id),
                "roles": user_roles,
                "auth_mode": "jwt",
                "is_super_admin": is_super_admin,
                "is_project_admin": is_project_admin,
            }

        # Perform permission check
        return auth_user(request, auth_data, user_manager)

    return auth_data


def auth_virt(x_qcos_virtual_instance_id, user_manager):
    """Authenticate using virtual instance ID.

    This function validates the virtual instance ID header and returns
    authentication data containing device names and instance ID.

    Args:
        x_qcos_virtual_instance_id: Virtual instance ID from request header
        user_manager: user manager

    Returns:
        Authentication data dictionary or None for admin users

    Raises:
        JSON-RPC unauthorized error if validation fails
    """
    success = True
    device_names = []
    instance_id = None
    user_id = None
    auth_data = {}

    if x_qcos_virtual_instance_id is None:
        success = False

    if success:
        success, err_msg, device_names, instance_id = (
            Library.decrypt_virtual_instance_id(
                x_qcos_virtual_instance_id,
                salt=Config.VIRT.PASSWORD_SALT,
                encode=True,
            )
        )

    if not success:
        jsonrpc_errors.handle_error_unauthorized(
            "authentication",
            "auth",
            (False, ["Unauthorized access to the instance"]),
        )

    # query user db
    project_id = Constant.DEFAULT_PROJECT_ID
    user_name = Constant.ANONYMOUS_USERNAME
    auth_data["allow_all_devices"] = False
    if "all" in device_names:
        auth_data["allow_all_devices"] = True
    else:
        auth_data["device_names"] = device_names
    if instance_id == "all":  # admin user
        auth_data["is_super_admin"] = True
        auth_data["is_project_admin"] = True
        auth_data["instance_id"] = Constant.ANONYMOUS_USER_ID
        auth_data["allow_all_devices"] = True
        auth_data["roles"] = [Constant.ROLE_ADMIN]
        user = user_manager.get_user_by_name(user_name)
        user_id = str(user.id)
    else:
        auth_data["instance_id"] = instance_id
        auth_data["roles"] = [Constant.ROLE_USER]
        user_id = instance_id
        user_name = instance_id

    # create new user if user not exists (using instance_id as user_id)
    user = user_manager.get_user_by_id(user_id)
    if not user:
        user = user_manager.create_user(
            project_id,
            user_name,
            Constant.DEFAULT_VIRTUAL_INSTANCE_PASSWORD,
            [Constant.ROLE_ADMIN],
            True,
            False,
            0,
            description="Virtual Instance user",
            user_id=user_id,
        )
    auth_data[Constant.AUTH_MODE_KEY] = Constant.AUTH_MODE_VIRTUAL_INSTANCE
    auth_data["user_id"] = str(user.id)
    auth_data["user_name"] = user_name
    auth_data["project_id"] = project_id
    return auth_data


def auth_user(
    request: Request, auth_data: dict | None, user_manager: UserManager
) -> dict | None:
    """Check user permissions using Casbin RBAC.

    This function validates that the authenticated user has sufficient
    permissions to access the requested resource based on their roles.

    Args:
        request: HTTP request object containing URL path
        auth_data: Authentication data containing user roles
        user_manager: UserManager instance for permission checking

    Returns:
        Updated auth_data if permissions are sufficient

    Raises:
        UnauthorizedError: If no authentication data provided
        ForbiddenError: If user has no roles or insufficient permissions
    """
    obj = request.url.path
    act = "call"

    # Reject access if no authentication data
    if not auth_data:
        jsonrpc_errors.handle_error_unauthorized(
            "authentication",
            "auth_user",
            (False, ["Authentication required"]),
        )

    # Get user roles
    user_roles = auth_data.get("roles", [])
    if not user_roles:
        jsonrpc_errors.handle_error_forbidden(
            "authentication",
            "auth_user",
            (False, ["No roles assigned to user"]),
        )

    # Check permissions
    has_permission = False
    for role in user_roles:
        if user_manager.perms_enforce(role, obj, act):
            has_permission = True
            break

    if not has_permission:
        jsonrpc_errors.handle_error_forbidden(
            "authentication",
            "auth_user",
            (False, [f"Insufficient permissions for {obj}:{act}"]),
        )
    return auth_data


def auth_match_user_id(user_id, auth_data, allow_admin=False):
    """Authenticate: user ids are matched.

    Args:
        user_id: User ID
        auth_data: Authentication data containing user roles
        allow_admin: Allow admin user
    """
    if allow_admin and Constant.ROLE_ADMIN in auth_data.get("roles", []):
        return
    if user_id == auth_data.get("user_id", None):
        return
    jsonrpc_errors.handle_error_forbidden(
        "authentication",
        "auth_match_user_id",
        (False, ["User is not allowed to access the requested resource"]),
    )


def fill_project_user_id(body, auth_data):
    """Fill project id and user id.

    Args:
        body: body
        auth_data: auth data

    Returns:
        body with project id and user id
    """
    if auth_data is None:
        return body

    user_id = auth_data.get("user_id")
    project_id = auth_data.get("project_id")

    # Convert string UUIDs to UUID objects
    if user_id and isinstance(user_id, str):
        try:
            user_id = UUID(user_id)
        except (ValueError, AttributeError):
            logger.warning(f"Invalid user_id format: {user_id}")
            user_id = None

    if project_id and isinstance(project_id, str):
        try:
            project_id = UUID(project_id)
        except (ValueError, AttributeError):
            logger.warning(f"Invalid project_id format: {project_id}")
            project_id = None

    # Set these on body object (will be stored in DB)
    if hasattr(body, "user_id"):
        body.user_id = user_id
    if hasattr(body, "project_id"):
        body.project_id = project_id


def validate_virtual_instance(auth_data, backend=None):
    """Validate virtual instance.

    Args:
        auth_data: auth data
        backend: backend

    Returns:
        success/fail, error messages
    """
    if not auth_data:
        return True, None
    if (
        auth_data[Constant.AUTH_MODE_KEY]
        != Constant.AUTH_MODE_VIRTUAL_INSTANCE
    ):
        return True, None
    if backend:
        if auth_data.get("allow_all_devices", False):
            return True, None
        device_names = auth_data.get("device_names", [])
        if backend not in device_names:
            err_msg = f"no such device: {backend}"
            return False, [err_msg]
    return True, None
