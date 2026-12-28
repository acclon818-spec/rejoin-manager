#!/data/data/com.termux/files/usr/bin/bash
# ==================================================================
#  REJOIN AGENT - BAN SHELL
#  Chay truc tiep trong Termux, KHONG CAN PYTHON, KHONG CAN Cai GI THEM
#
#  Chi dung nhung lenh da co san san trong Termux mac dinh:
#    bash, curl, cat, grep, awk, sed, sleep, date, base64
#
#  Cach dung:
#    cp agent.sh ~/rejoin/agent.sh
#    cd ~/rejoin
#    sh agent.sh
#
#  Hoac truyen tham so bang bien moi truong:
#    DASH=http://192.168.1.10:8787 DEVICE=may-01 sh agent.sh
#
#  File tai khoan (accounts.txt), moi dong 1 acc:
#    acc_garden_01|1234567890|
#    acc_garden_02|1234567890|
# ==================================================================

# ------------------------------- CAU HINH
DASH="${DASH:-http://192.168.1.10:8787}"   # dia chi dashboard
DEVICE="${DEVICE:-may-01}"                  # ten thiet bi
CFG="${CFG:-accounts.txt}"                  # file danh sach tai khoan
INTERVAL="${INTERVAL:-10}"                  # giay giua 2 lan bao cao
THRESH="${THRESH:-5}"                       # goi UDP/s toi thieu de coi la "dang choi"
GRACE="${GRACE:-10}"                        # giay cho xac nhan disconnect that
UDPWIN="${UDPWIN:-2}"                       # do UDP trong bao nhieu giay
SHOTDELAY="${SHOTDELAY:-7}"                 # giay cho truoc khi chup + gui anh
SHOTS="${SHOTS:-1}"                         # 1 = co chup anh, 0 = khong

# ------------------------------- TIM LENH HE THONG
# Termux khong co san `am`/`screencap` trong PATH -> tim truc tiep o /system/bin
find_cmd() {
  command -v "$1" 2>/dev/null && return 0
  for p in "/system/bin/$1" "/system/xbin/$1" \
           "/data/data/com.termux/files/usr/bin/$1"; do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done
  return 1
}
AM=$(find_cmd am 2>/dev/null)
SC=$(find_cmd screencap 2>/dev/null)

say() { echo "[$(date '+%H:%M:%S')] $*"; }

# ============================================================ DO LUU LUONG UDP
# Cach phat hien bi kick DUY NHAT chac chan:
#   dang choi : ~100-350 goi UDP den moi giay
#   bi kick   : 0 goi
# Doc tu /proc/net/snmp + snmp6 -> KHONG CAN ROOT
udp_count() {
  local t=0 v
  v=$(awk '/^Udp:/{print $2}' /proc/net/snmp 2>/dev/null | head -1)
  t=$(( t + ${v:-0} ))
  v=$(awk '/^Udp6:/{print $2}' /proc/net/snmp6 2>/dev/null | head -1)
  t=$(( t + ${v:-0} ))
  echo "$t"
}

udp_rate() {
  local a b
  a=$(udp_count)
  [ -z "$a" ] && { echo -1; return; }
  sleep "$UDPWIN"
  b=$(udp_count)
  [ -z "$b" ] && { echo -1; return; }
  [ "$b" -lt "$a" ] && { echo -1; return; }   # bo dem bi reset -> bo qua
  echo $(( (b - a) / UDPWIN ))
}

# ============================================================ RAM / CPU
ram_pct() {
  awk '/^MemTotal:/{t=$2} /^MemAvailable:/{a=$2} END{
    if(t>0) printf "%.0f", (t-a)*100/t; else print 0}' /proc/meminfo 2>/dev/null
}

PREV_CPU=""
cpu_pct() {
  local cur tot idle dt di pct
  cur=$(awk '/^cpu /{print $2+$3+$4, $5}' /proc/stat 2>/dev/null)
  [ -z "$cur" ] && { echo 0; return; }
  set -- $cur
  tot=$1; idle=$2
  if [ -n "$PREV_CPU" ]; then
    set -- $PREV_CPU
    dt=$((tot - $1)); di=$((idle - $2))
    if [ "$dt" -gt 0 ]; then pct=$(( (1000*(dt-di))/dt )); else pct=0; fi
  else
    pct=0
  fi
  echo "$pct"
  PREV_CPU="$tot $idle"
}

# ============================================================ TAI KHOAN
# File accounts.txt, moi dong:  username|place_id|job_id
mk_items() {
  local det="$1" st="$2" out="[" first=1 u p j
  while IFS='|' read -r u p j; do
    u=$(echo "$u" | tr -d '\r')
    [ -z "$u" ] && continue
    case "$u" in \#*) continue;; esac
    [ $first -eq 0 ] && out="$out,"
    first=0
    out="$out{\"username\":\"$u\",\"place_id\":\"${p:-}\",\"job_id\":\"${j:-}\",\"detected\":\"$det\",\"state\":\"$st\"}"
  done < "$CFG"
  printf '%s]' "$out"
}

# ============================================================ GUI / NHAN DU LIEU
heartbeat() {
  local body="$1"
  printf '%s' "$body" > /tmp/_hb.json
  curl -s -X POST -H "Content-Type: application/json" \
       --max-time 20 --data @/tmp/_hb.json "$DASH/api/agent/heartbeat" 2>/dev/null
  rm -f /tmp/_hb.json
}

# Chup man hinh roi gui len dashboard
shoot() {
  [ "$SHOTS" = "0" ] && return
  if [ -z "$SC" ]; then
    say "khong tim thay screencap -> bo qua chup anh (tool van chay binh thuong)"
    return
  fi
  local f=/tmp/_shot.png
  "$SC" -p > "$f" 2>/dev/null || { say "chup anh that bai"; rm -f "$f"; return; }
  local sz=$(wc -c < "$f" 2>/dev/null || echo 0)
  if [ "$sz" -lt 100 ]; then
    say "anh qua nho ($sz B) -> bo qua"
    rm -f "$f"; return
  fi
  local b64
  b64=$(base64 -w0 "$f" 2>/dev/null || base64 "$f" 2>/dev/null | tr -d '\n')
  printf '{"device":"%s","image":"%s"}' "$DEVICE" "$b64" > /tmp/_shot.json
  local r
  r=$(curl -s -X POST -H "Content-Type: application/json" \
        --max-time 90 --data @/tmp/_shot.json "$DASH/api/agent/screenshot" 2>/dev/null)
  say "da gui anh chup ($((sz/1024)) KB) -> ${r:-khong co phan hoi}"
  rm -f "$f" /tmp/_shot.json
}

# Mo game bang deeplink roblox://
launch() {
  local link="$1"
  if [ -n "$AM" ]; then
    "$AM" start -a android.intent.action.VIEW -d "$link" >/dev/null 2>&1
    return 0
  fi
  # khong co am -> thu mo bang trinh duyet (chi chay tren PC)
  command -v xdg-open >/dev/null 2>&1 && xdg-open "$link" >/dev/null 2>&1
}

# ============================================================ VONG LAP CHINH
[ -f "$CFG" ] || {
  printf 'acc_garden_01|1234567890|\n' > "$CFG"
  say "Chua co file $CFG - da tao file mau. Hay sua lai roi chay lai."
  exit 1
}

case "${1:-}" in
  -h|--help)
    cat <<EOF
REJOIN AGENT - ban SHELL (chay truc tiep trong Termux, khong can Python)

  sh agent.sh              chay lien tuc
  sh agent.sh --once       chay 1 vong roi thoat
  sh agent.sh --help       huong dan nay

Tham so (dat bang bien moi truong truoc khi chay):
  DASH=http://...    dia chi dashboard        (mac dinh 192.168.1.10:8787)
  DEVICE=ten-may     ten thiet bi             (mac dinh may-01)
  CFG=accounts.txt   file danh sach tai khoan
  INTERVAL=10        giay giua 2 lan bao cao
  THRESH=5           goi UDP/giay toi thieu de coi la "dang choi"
  GRACE=10           giay cho xac nhan disconnect that
  SHOTDELAY=7        giay cho truoc khi chup + gui anh
  SHOTS=1            1 = chup anh, 0 = khong

Vi du:
  DASH=http://192.168.1.5:8787 DEVICE=redfinger-01 sh agent.sh
EOF
    exit 0
    ;;
esac
ONCE=0
[ "${1:-}" = "--once" ] && ONCE=1

say "Agent shell san sang -> $DASH"
say "thiet bi: $DEVICE | UDP nguong: ${THRESH} goi/s | grace: ${GRACE}s | anh sau ${SHOTDELAY}s"
[ -z "$AM" ] && say "CHU Y: khong tim thay lenh 'am' -> se khong tu mo duoc game"
[ -z "$SC" ] && say "CHU Y: khong tim thay lenh 'screencap' -> se khong chup duoc anh"

MISSING=""
SHOT_TAKEN=""

while true; do
  NOW=$(date +%s)
  R=$(udp_rate)

  if [ "$R" = "-1" ]; then
    DET="online"; ST="unknown"
  elif [ "$R" -ge "$THRESH" ]; then
    DET="online"; ST="in_game"
    MISSING=""; SHOT_TAKEN=""
  else
    ST="kicked"
    if [ -z "$MISSING" ]; then
      MISSING="$NOW"
      say "PHAT HIEN KICKED (UDP ${R} goi/s) -> cho ${GRACE}s xac nhan"
    fi
    if [ $((NOW - MISSING)) -ge "$GRACE" ]; then
      DET="offline"
      if [ -z "$SHOT_TAKEN" ]; then
        SHOT_TAKEN=1
        if [ "$SHOTS" = "1" ] && [ -n "$SC" ]; then
          say "cho ${SHOTDELAY}s roi chup man hinh..."
          sleep "$SHOTDELAY"
          shoot
        fi
      fi
    else
      DET="online"
    fi
  fi

  CPU=$(cpu_pct); RAM=$(ram_pct)
  BODY="{\"device\":\"$DEVICE\",\"items\":$(mk_items "$DET" "$ST"),\"device_stats\":{\"mode\":\"local\",\"cpu\":${CPU:-0},\"ram_pct\":${RAM:-0},\"gpu\":0,\"gpu_name\":\"-\",\"cpu_cores\":8}}"

  RESP=$(heartbeat "$BODY")
  say "$ST | UDP ${R} goi/s | CPU ${CPU}% | RAM ${RAM}% | detected=$DET"

  # Xu ly lenh rejoin tu dashboard
  if echo "$RESP" | grep -q 'roblox://'; then
    echo "$RESP" | grep -o 'roblox://[^"]*' | while read -r link; do
      say "REJOIN -> $link"
      launch "$link"
    done
  fi

  [ "$ONCE" = "1" ] && break
  sleep "$INTERVAL"
done
