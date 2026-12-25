#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for f in scripts/*.sh tests/*.sh; do bash -n "$f"; done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export SKILLS_TARGET_DIR="$tmp/skills test"
n=my-skill-manager
p="$SKILLS_TARGET_DIR/$n"
reject() { if "$@"; then echo "意外成功 $*" >&2; exit 1; fi; }
test "$(sed -n 's/^name: //p' "skills/$n/SKILL.md")" = "$n"
bash scripts/install.sh --dry-run
test ! -e "$SKILLS_TARGET_DIR"
bash scripts/install.sh "$n"
test -f "$p/SKILL.md"
bash scripts/install.sh
test -L "$SKILLS_TARGET_DIR/my-create-skill"
test -f "$SKILLS_TARGET_DIR/my-create-skill/SKILL.md"
test -L "$SKILLS_TARGET_DIR/my-git-commit-message"
test "$(sed -n 's/^name: //p' "$SKILLS_TARGET_DIR/my-git-commit-message/SKILL.md")" = my-git-commit-message
test -f "$SKILLS_TARGET_DIR/my-git-commit-message/references/angular-format.md"
bash scripts/uninstall.sh --dry-run "$n"
test -L "$p"
bash scripts/uninstall.sh "$n"
test ! -L "$p"
test -f "skills/$n/SKILL.md"
mkdir "$p"
reject bash scripts/install.sh
reject bash scripts/uninstall.sh "$n"
rmdir "$p"
ln -s "$tmp/missing" "$p"
reject bash scripts/install.sh
reject bash scripts/uninstall.sh "$n"
bash scripts/list.sh | grep 失效
test "$(readlink "$p")" = "$tmp/missing"
legacy="$SKILLS_TARGET_DIR/muyi-skill-manager"
ln -s "$tmp/missing" "$legacy"
reject bash scripts/install.sh "${legacy##*/}"
reject bash scripts/uninstall.sh "${legacy##*/}"
listing=$(bash scripts/list.sh)
if [[ $listing == *"${legacy##*/}"* ]]; then
  echo '列表意外包含旧前缀' >&2
  exit 1
fi
test "$(readlink "$legacy")" = "$tmp/missing"
reject bash scripts/uninstall.sh ../x
echo '隔离测试通过'
