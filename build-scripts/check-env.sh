#!/bin/bash
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

# Password-related environment variable checks for the QCOS containers.
# Source this file AFTER setup-env.sh (which loads build-scripts/.env),
# then call the check function matching the containers to start. When a
# required variable is unset or empty, the operator is told to configure
# it in build-scripts/.env and the function returns 1, which aborts the
# calling script via its `set -e`.

# Generic checker: fails when any variable passed as argument is unset
# or empty. With no arguments it is a no-op and returns 0.
check_required_env_vars() {
  local missing=()
  local var
  for var in "$@"; do
    if [ -z "${!var}" ]; then
      missing+=("${var}")
    fi
  done

  if [ ${#missing[@]} -gt 0 ]; then
    echo "ERROR: the following password-related environment variables are not configured:" >&2
    for var in "${missing[@]}"; do
      echo "  - ${var}" >&2
    done
    echo "Please configure them in build-scripts/.env and try again." >&2
    return 1
  fi
}

# run-docker.sh: postgres + prefect-server + redis + qcos containers.
# The postgres-only passwords are required only when DB_BACKEND=postgres.
check_qcos_env() {
  local vars=(
    REDIS_PASSWORD
    DEFAULT_ADMIN_PASSWORD
    JWT_AUTH_SECRET_KEY
    PASSWORD_SALT
  )
  if [ "${DB_BACKEND,,}" = "postgres" ]; then
    vars+=(
      POSTGRES_ADMIN_PASSWORD
      QCOS_DATABASE_PASSWORD
      PREFECT_DATABASE_PASSWORD
    )
  fi
  check_required_env_vars "${vars[@]}"
}

# run-docker-metrics.sh: grafana container (GF_SECURITY_ADMIN_PASSWORD).
check_metrics_env() {
  check_required_env_vars GRAFANA_ADMIN_PASSWORD
}

# run-docker-ai.sh: qcos-text-embeddings container.
# docker-compose-ai.yaml uses no password-related variables.
check_ai_env() {
  check_required_env_vars
}

# run-docker-cli.sh: qcos-cli / qcos-dev-cli containers.
# docker-compose-cli.yaml / docker-compose-dev-cli.yaml use no
# password-related variables.
check_cli_env() {
  check_required_env_vars
}

# run-docker-webui.sh: qcos-webui / qcos-webui-dev containers.
# docker-compose-webui.yaml / docker-compose-webui-dev.yaml use no
# password-related variables.
check_webui_env() {
  check_required_env_vars
}

# run-prefect.sh: prefect-server container.
# docker-compose-prefect.yaml uses no password-related variables.
check_prefect_env() {
  check_required_env_vars
}

# run-qcos-base.sh: qcos-base container.
# docker-compose-base.yaml uses no password-related variables.
check_qcos_base_env() {
  check_required_env_vars
}

# run-sandbox.sh: qcos-sandbox container.
# docker-compose-sandbox.yaml / docker-compose-sandbox-temp.yaml use no
# password-related variables.
check_sandbox_env() {
  check_required_env_vars
}
