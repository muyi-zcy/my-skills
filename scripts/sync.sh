#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
status=$(git status --porcelain)
if [[ -n $status ]]; then echo '工作区有未提交变更，已停止同步。' >&2; exit 1; fi
git pull --ff-only
bash scripts/list.sh
bash scripts/install.sh
