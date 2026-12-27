#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
if [[ -z "$ROS_DISTRO" ]]; then
  . /etc/os-release
  case "$VERSION_ID" in
    22.04) distro=humble ;;
    24.04) distro=jazzy ;;
    *) echo "请先 source 已安装的 ROS 2 环境"; exit 1 ;;
  esac
  setup="/opt/ros/$distro/setup.bash"
  [[ -f "$setup" ]] || { echo "未找到 $setup，请先安装 ROS 2 $distro"; exit 1; }
  source "$setup"
fi
command -v colcon >/dev/null || { echo '请先安装 python3-colcon-common-extensions'; exit 1; }
echo "ROS 2 $ROS_DISTRO"
colcon build --packages-up-to lab_nodes
source install/setup.bash
mkdir -p runs
export PYTHONUNBUFFERED=1
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-42}"
pids=()
stop_nodes() {
  for pid in "${pids[@]}"; do
    kill -TERM "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
  pids=()
}
trap stop_nodes EXIT
pause_case() {
  if [[ -t 0 && "$AUTO" != 1 ]]; then
    read -r -p "请截图保存为 $1.png，按回车继续 " || true
    clear
  fi
}
bin="$(ros2 pkg prefix lab_nodes)/lib/lab_nodes"
echo '=== 01  Topic /numbers ==='
"$bin/sum_sub" >runs/sub.log 2>&1 &
pids+=($!)
"$bin/numbers_pub" >runs/pub.log 2>&1 &
pids+=($!)
for i in {1..20}; do
  if [[ $(grep -c ' + 7 = ' runs/sub.log || true) -ge 3 ]]; then break; fi
  sleep 0.5
done
stop_nodes
cat runs/pub.log runs/sub.log
python3 - <<'PY'
import re
pub = set(re.findall(r"num1=(\d+), num2=(\d+)", open("runs/pub.log").read()))
rows = re.findall(r"(\d+) \+ (\d+) = (\d+)", open("runs/sub.log").read())
if len(rows) < 3 or any((a,b) not in pub or int(a)+int(b)!=int(c) for a,b,c in rows):
    raise SystemExit("Topic verification failed")
PY
pause_case 01-topic
"$bin/count_server" >runs/server.log 2>&1 &
pids+=($!)
run_case() {
  echo "=== ros2 run lab_nodes count_client $* ==="
  timeout 30s ros2 run lab_nodes count_client "$@" | tee "runs/$1.log"
}
run_case 5
grep -q '^SUCCEEDED final_count=5$' runs/5.log
[[ "$(grep '^current_count=' runs/5.log | cut -d= -f2 | paste -sd,)" == 1,2,3,4,5 ]]
pause_case 02-success
run_case 0
grep -q '^target=0 REJECTED$' runs/0.log
if grep -q '^current_count=' runs/0.log; then exit 1; fi
pause_case 03-rejected
run_case 10 --cancel
grep -q '^Requesting cancellation' runs/10.log
grep -Eq '^CANCELED final_count=[3-9]$' runs/10.log
grep -q "^Cancel accepted=True$" runs/10.log
grep -Fxq "$(grep "^CANCELED final_count=" runs/10.log)" <(sed -n "s/^.*\[count_server\]: \(CANCELED final_count=.*\)/\1/p" runs/server.log)
pause_case 04-canceled
echo '四组检查通过。终端记录保存在 runs/。'
