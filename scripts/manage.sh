#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
dest=${SKILLS_TARGET_DIR:-"$HOME/.agents/skills"}
action=$1
shift
dry=0
name=''
prefix=my-
name_pattern="^${prefix}[a-z0-9]+(-[a-z0-9]+)*$"
for arg in "$@"; do
  if [[ $arg == --dry-run ]]; then dry=1
  elif [[ -z $name && $arg =~ $name_pattern ]]; then name=$arg
  else echo "无效参数 $arg" >&2; exit 2; fi
done
if [[ $action == uninstall && -z $name ]]; then echo '请指定技能名' >&2; exit 2; fi
rc=0
inspect() {
  local n=$1 src="$root/skills/$1" link="$dest/$1" actual='' state
  if [[ -L $link ]]; then
    actual=$(readlink "$link")
    if [[ ! -e $link ]]; then state=失效链接
    elif [[ $actual == "$src" ]]; then state=已安装
    else state=冲突; fi
    if [[ $actual != "$src" && $state == 失效链接 ]]; then state=冲突及失效链接; fi
  elif [[ -e $link ]]; then state=冲突
  else state=未安装; fi
  printf '%s | %s | %s | %s\n' "$n" "$state" "$src" "${actual:--}"
  case "$action" in
    install)
      [[ $state != 已安装 ]] || return 0
      if [[ $state != 未安装 || ! -f $src/SKILL.md || -L $src ]]; then rc=1; return 0; fi
      if ((dry)); then echo "拟安装 $link"
      elif mkdir -p "$dest" && ln -s "$src" "$link"; then echo "已安装 $link"
      else echo "安装失败 $link" >&2; rc=1; fi ;;
    uninstall)
      [[ $state != 未安装 ]] || return 0
      if [[ $actual != "$src" ]]; then rc=1; return 0; fi
      if ((dry)); then echo "拟移除 $link"; else unlink "$link"; fi ;;
    list) ;;
    *) exit 2 ;;
  esac
}
if [[ -n $name ]]; then inspect "$name"
else
  for dir in "$root"/skills/"$prefix"*; do
    [[ ${dir##*/} =~ $name_pattern && -f $dir/SKILL.md ]] || continue
    inspect "${dir##*/}"
  done
  if [[ $action == list ]]; then
    for link in "$dest"/"$prefix"*; do
      [[ ${link##*/} =~ $name_pattern && -L $link && ! -f "$root/skills/${link##*/}/SKILL.md" ]] || continue
      inspect "${link##*/}"
    done
  fi
fi
exit "$rc"
