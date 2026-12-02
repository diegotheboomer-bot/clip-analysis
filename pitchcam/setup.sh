#!/bin/bash
# HaukCam setup for Raspberry Pi OS (Bookworm or newer, 64-bit).
# Usage:  sudo ./setup.sh "YourWifiPassword"
# Installs packages, creates the "HaukCam" Wi-Fi hotspot and starts the recorder on boot.
set -euo pipefail

PASS="${1:-}"
if [ "$(id -u)" -ne 0 ] || [ ${#PASS} -lt 8 ]; then
  echo 'Run as: sudo ./setup.sh "hotspot-password-at-least-8-characters"'; exit 1
fi
USER_NAME="${SUDO_USER:-pi}"
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== Installing packages"
apt-get update
apt-get install -y python3-picamera2 python3-pil python3-gpiozero python3-boto3 python3-filelock ffmpeg

echo "== Creating Wi-Fi hotspot 'HaukCam' (phone page: http://10.42.0.1:8080)"
if ! nmcli connection show HaukCam >/dev/null 2>&1; then
  nmcli connection add type wifi ifname wlan0 con-name HaukCam ssid HaukCam
fi
nmcli connection modify HaukCam connection.autoconnect yes \
  802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared \
  wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp \
  wifi-sec.psk "$PASS" connection.autoconnect-priority -10
# Low priority: a known home Wi-Fi in range is used first (for updates / copying files);
# at the pitch, with no known Wi-Fi around, the Pi starts its own hotspot.

echo "== Installing service"
sed -e "s|__USER__|$USER_NAME|g" -e "s|__DIR__|$DIR|g" "$DIR/pitchcam.service" > /etc/systemd/system/pitchcam.service
systemctl daemon-reload
systemctl enable --now pitchcam

echo "== Done. Check it with:  systemctl status pitchcam   and   journalctl -u pitchcam -f"

for unit in pitchcam-watchdog.service pitchcam-watchdog.timer pitchcam-led.service; do
  sed -e "s|__USER__|$USER_NAME|g" -e "s|__DIR__|$DIR|g" "$DIR/$unit" > "/etc/systemd/system/$unit"
done
install -d /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/hauk.conf <<'CONF'
[Journal]
SystemMaxUse=100M
MaxRetentionSec=7day
CONF
systemctl daemon-reload
systemctl enable --now pitchcam-watchdog.timer pitchcam-led.service
