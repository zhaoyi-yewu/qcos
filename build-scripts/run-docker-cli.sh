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

set -e

cwd=$(dirname "${BASH_SOURCE[0]}")
abs_cwd=$(realpath ${cwd})
build_scripts_dir=${abs_cwd}

source ${build_scripts_dir}/setup-env.sh
source ${build_scripts_dir}/check-env.sh

export QCOS_LOCAL_SRC_DIR="${top_dir}"

# check password-related env vars required by the cli containers
check_cli_env

echo "Creating QCOS cli dockers ..."
cd ${build_scripts_dir}

if [ "${DEV,,}" = "false" ]; then
  docker_compose_file="./docker-compose-cli.yaml"
  new_docker_compose_file="./.docker-compose-cli.yaml"
  create_temp_docker_compose_file "${docker_compose_file}" "${new_docker_compose_file}"

  docker-compose -f ${new_docker_compose_file} down
  docker-compose -f ${new_docker_compose_file} up -d
  echo "Run QCOS cli bash: docker exec -it qcos-cli bash"
else
  docker_compose_file="./docker-compose-dev-cli.yaml"
  new_docker_compose_file="./.docker-compose-dev-cli.yaml"
  create_temp_docker_compose_file "${docker_compose_file}" "${new_docker_compose_file}"

  docker-compose -f ${new_docker_compose_file} down
  docker-compose -f ${new_docker_compose_file} up -d
  echo "Run QCOS cli bash: docker exec -it qcos-dev-cli bash"
fi
