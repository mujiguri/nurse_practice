#!/bin/zsh
# 이 파일을 더블클릭하면 앱이 실행돼요. (맥 전용)
# 끌 때는 이 터미널 창에서 Control + C 를 누르거나 창을 닫으면 돼요.
cd "$(dirname "$0")"
PY=/opt/anaconda3/bin/python3
if [ ! -x "$PY" ]; then PY=python3; fi
# 서버가 켜질 시간을 2초 준 뒤 브라우저를 연다
(sleep 2; open "http://127.0.0.1:5050") &
"$PY" app.py
