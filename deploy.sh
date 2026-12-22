#!/usr/bin/env bash
# Install or update Transcript API as a systemd service on Debian or Ubuntu.
#
#   sudo API_KEY=<your secret> ./deploy.sh    first install
#   sudo ./deploy.sh                          update, keeping /etc/transcript-api.env

set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV=/opt/transcript-api/venv
ENV_FILE=/etc/transcript-api.env
PORT="${PORT:-8000}"

fail() { echo "Error: $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || fail "run this with sudo."
[[ -n "${API_KEY:-}" || -f "$ENV_FILE" ]] || fail "set API_KEY, for example: sudo API_KEY=\$(openssl rand -hex 24) ./deploy.sh"
[[ "${API_KEY:-}" != *[[:space:]\"\'\\]* ]] || fail "API_KEY must not contain spaces, quotes or backslashes."

echo "Installing system packages..."
apt-get update -qq
apt-get install -y -qq ffmpeg python3 python3-venv
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' \
    || fail "Python 3.11 or newer is needed (Debian 12, Ubuntu 24.04 or later). Use Docker on older systems."

echo "Installing the app..."
python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade --upgrade-strategy eager "$SOURCE_DIR"

if [[ -n "${API_KEY:-}" ]]; then
    touch "$ENV_FILE"
    chmod 600 "$ENV_FILE"
    sed -i '/^API_KEY=/d' "$ENV_FILE"
    echo "API_KEY=$API_KEY" >> "$ENV_FILE"
fi

cat > /etc/systemd/system/transcript-api.service <<UNIT
[Unit]
Description=Transcript API
After=network-online.target
Wants=network-online.target

[Service]
DynamicUser=yes
StateDirectory=transcript-api
WorkingDirectory=/var/lib/transcript-api
Environment=HOME=/var/lib/transcript-api
EnvironmentFile=$ENV_FILE
ExecStart=$VENV/bin/uvicorn --factory transcript_api.main:create_app --host 0.0.0.0 --port $PORT
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --quiet transcript-api
systemctl restart transcript-api

for _ in $(seq 20); do
    if "$VENV/bin/python" -c "import urllib.request as r; r.urlopen('http://127.0.0.1:$PORT/health', timeout=2)" 2>/dev/null; then
        echo "Transcript API is running on port $PORT. Settings are in $ENV_FILE."
        exit 0
    fi
    sleep 1
done
journalctl -u transcript-api -n 30 --no-pager
fail "the service did not start."
