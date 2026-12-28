#!/bin/sh
# ============================================================
#  SETUP REJOIN AGENT — cai dat TOAN BO trong 1 lenh:
#      sh setup.sh
#  (chay lai lenh nay khi nao muon CAP NHAT tool ban moi)
# ============================================================

DIR="$HOME/rejoin-agent"
BASE="https://raw.githubusercontent.com/acclon818-spec/rejoin-manager/main"

echo "=============================================="
echo "  CAI DAT REJOIN AGENT (Termux / may ao cloud)"
echo "=============================================="
echo ""

# ---------- [1/5] Cai python + wget (neu chua co) ----------
if command -v python3 >/dev/null 2>&1 && command -v wget >/dev/null 2>&1; then
    echo "[1/5] python + wget da co — bo qua cai dat"
else
    echo "[1/5] Cai python + wget (doi 1-2 phut)..."
    pkg update -y >/dev/null 2>&1
    pkg install -y python wget || { echo "  LOI: pkg install that bai — kiem tra internet."; exit 1; }
fi

# ---------- [2/5] Tao thu muc ----------
echo "[2/5] Tao thu muc $DIR ..."
mkdir -p "$DIR"

# ---------- [3/5] Tai agent.py ----------
echo "[3/5] Tai agent.py ..."
if wget -q -O "$DIR/agent.py" "$BASE/agent.py"; then
    echo "      OK $(wc -c < "$DIR/agent.py") bytes"
else
    echo "  LOI: khong tai duoc agent.py!"
    echo "  Nguyen nhan pho bien: repo GitHub chua o che do PUBLIC."
    echo "  Sua: Chrome -> repo -> Settings -> Danger Zone -> Change visibility -> Public"
    exit 1
fi

# ---------- [4/5] Tai menu.py ----------
echo "[4/5] Tai menu.py ..."
if wget -q -O "$DIR/menu.py" "$BASE/menu.py"; then
    echo "      OK $(wc -c < "$DIR/menu.py") bytes"
else
    echo "  LOI: khong tai duoc menu.py! (kiem tra internet / repo Public?)"
    exit 1
fi

# ---------- [5/5] Tao lenh ngan `rejoin` ----------
if grep -q "alias rejoin=" "$HOME/.bashrc" 2>/dev/null; then
    echo "[5/5] Lenh ngan 'rejoin' da co tu truoc"
else
    echo "alias rejoin='cd $DIR && python3 menu.py'" >> "$HOME/.bashrc"
    echo "[5/5] Da tao lenh ngan: go 'rejoin' la mo menu (hieu luc sau khi mo lai Termux)"
fi

# ---------- Xong ----------
echo ""
echo "=============================================="
echo "  CAI DAT XONG!"
echo "  Da tai: $DIR/agent.py + menu.py"
echo ""
echo "  BUOC TIEP THEO:"
echo "   - Mo menu:        python3 menu.py"
echo "   - Bam 5  = tao config (Enter qua het, dien acc + place_id)"
echo "   - Bam 2  = chay nen (tu canh game 24/24)"
echo "   - Lan sau mo menu chi can go: rejoin"
echo "=============================================="
echo ""
printf "Mo menu ngay bay gio? [Y/n]: "
read ans 2>/dev/null
case "$ans" in
    n|N) echo "Xong! Khi can, mo Termux va go: rejoin" ;;
    *)   cd "$DIR" && exec python3 menu.py ;;
esac
