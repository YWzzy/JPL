#!/bin/zsh
# 双击即可：启动本机预览服务并打开浏览器。按 Ctrl+C 或关闭窗口停止。
cd "$(dirname "$0")"
PORT="${1:-5183}"
if ! command -v python3 >/dev/null; then
  echo "没有找到 python3，请先安装 Python 3。"; read -k 1 "?按任意键关闭"; exit 1
fi
if lsof -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "端口 $PORT 已被占用，直接打开浏览器。若打不开，请运行：./一键运行.command 5184"
  open "http://127.0.0.1:$PORT/roam.html"; exit 0
fi
( sleep 1; open "http://127.0.0.1:$PORT/roam.html" ) &
exec python3 '场景/风过青湾/网页预览/preview_server.py' --port "$PORT"
