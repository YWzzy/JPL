#!/bin/zsh
# 双击打开《风过青湾 · 河弯样区》。需要本机装有 Godot 4.7（/Applications/Godot.app）。
cd "$(dirname "$0")"
GODOT="/Applications/Godot.app/Contents/MacOS/Godot"
if [ ! -x "$GODOT" ]; then
  echo "没有找到 $GODOT，请先安装 Godot 4.7，或把上面的 GODOT 改成你的安装位置。"
  read -k 1 "?按任意键关闭"; exit 1
fi
exec "$GODOT" --path . "$@"
