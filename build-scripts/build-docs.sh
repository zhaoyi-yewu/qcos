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
# QCOS documentations:  sphinix docs, api docs
# build docs: ./build-docs.sh [-t html] [-t pdf]

set -e
export LC_ALL=C.UTF-8
export LANG=C.UTF-8

function usage {
  echo "Usage: $0 [OPTION] ..."
  echo "Build QCOS documentation"
  echo ""
  echo "  -t, --type TYPE  Document type: html or pdf; may be repeated"
  echo "                   Default: build both html and pdf"
  echo "  -h, --help       Print this usage message"
  echo ""
  echo "Examples:"
  echo "  $0 -t html"
  echo "  $0 -t html -t pdf"
}

function select_type {
  case "$1" in
    html) build_html=true ;;
    pdf) build_pdf=true ;;
    *)
      echo "Error: unsupported document type: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
}

build_html=false
build_pdf=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    -t | --type)
      if [[ $# -lt 2 ]]; then
        echo "Error: $1 requires a document type" >&2
        usage >&2
        exit 1
      fi
      select_type "$2"
      shift 2
      ;;
    --type=*)
      select_type "${1#*=}"
      shift
      ;;
    -h | --help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ "${build_html}" == false && "${build_pdf}" == false ]]; then
  build_html=true
  build_pdf=true
fi

BASE_DIR=$(dirname "$0")
BASE_DIR=$(readlink -f ${BASE_DIR})
TOP_DIR=$(readlink -f ${BASE_DIR}/..)
DOCS_DIR=${TOP_DIR}/docs

# 1. create sphinx docs
SPHINX_DOCS_DIR=${DOCS_DIR}/sphinx
cd ${SPHINX_DOCS_DIR}
# create sphinx dist dir
make clean
rm -rf ./dist
rm -rf ./source/api
mkdir -p ./dist
mkdir -p ./source/api
mkdir -p ./source/_static

# generate openapi html and copy to sphinx _static
OPENAPI_DOCS_DIR=${DOCS_DIR}/openapi-docs
cd ${OPENAPI_DOCS_DIR}
rm -rf ./dist
mkdir -p ./dist
# copy dir js
cp -rf ${OPENAPI_DOCS_DIR}/js ${OPENAPI_DOCS_DIR}/dist/
# make openapi docs (also emits qcos-mcp-docs.html for the MCP tool catalog)
./make-openapi-docs.py
# copy openapi html and js to sphinx _static
cp -rf ${OPENAPI_DOCS_DIR}/dist/qcos-api-docs.html ${SPHINX_DOCS_DIR}/source/_static/
cp -rf ${OPENAPI_DOCS_DIR}/dist/qcos-mcp-docs.html ${SPHINX_DOCS_DIR}/source/_static/
cp -rf ${OPENAPI_DOCS_DIR}/dist/js ${SPHINX_DOCS_DIR}/source/_static/

cd ${SPHINX_DOCS_DIR}

# create sphinx docs
if [[ "${build_html}" == true ]]; then
  make html
fi

if [[ "${build_pdf}" == true ]]; then
  # make pdf
  make latexpdf

  # copy pdf
  mkdir -p ./dist/pdf
  cp -rf ./dist/latex/qcos-full-docs.pdf ./dist/pdf/qcos-full-docs.pdf
  cp -rf ./dist/latex/qcos-chapter1-user-guide.pdf ./dist/pdf/qcos-chapter1-user-guide.pdf
  cp -rf ./dist/latex/qcos-chapter2-design-guide.pdf ./dist/pdf/qcos-chapter2-design-guide.pdf
  cp -rf ./dist/latex/qcos-chapter3-developer-guide.pdf ./dist/pdf/qcos-chapter3-developer-guide.pdf
  cp -rf ./dist/latex/qcos-chapter4-other-docs.pdf ./dist/pdf/qcos-chapter4-other-docs.pdf
fi

# make docx (not working yet)
# make docx

# print results
echo -e "\n======DOCS OUTPUT======"
if [[ "${build_html}" == true ]]; then
  echo "Sphinx docs (html) : ${SPHINX_DOCS_DIR}/dist/html/index.html"
fi
if [[ "${build_pdf}" == true ]]; then
  echo "Sphinx docs (latex): ${SPHINX_DOCS_DIR}/dist/latex/"
  echo "Sphinx docs (pdf)  : ${SPHINX_DOCS_DIR}/dist/pdf/qcos-full-docs.pdf"
fi
# echo "Sphinx docs (docx) : ${SPHINX_DOCS_DIR}/dist/docx/qcos-full-docs.docx"
echo "OpenAPI docs (html): ${OPENAPI_DOCS_DIR}/dist/qcos-api-docs.html"
echo "MCP docs (html)    : ${OPENAPI_DOCS_DIR}/dist/qcos-mcp-docs.html"
