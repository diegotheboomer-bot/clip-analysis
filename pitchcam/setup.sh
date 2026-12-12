#!/bin/bash
# HaukCam setup for Raspberry Pi OS (Bookworm or newer, 64-bit).
# Usage:  sudo ./setup.sh "YourWifiPassword"
# Installs packages, creates the "HaukCam" Wi-Fi hotspot and starts the recorder on boot.
set -e

PASS="$1"
if [ "$(id -u)" -ne 0 ] || [ ${#PASS} -lt 8 ]; then
  echo 'Run as: sudo ./setup.sh "hotspot-password-at-least-8-characters"'; exit 1
fi
USER_NAME="${SUDO_USER:-pi}"
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== Installing packages"
apt-get update
apt-get install -y python3-picamera2 python3-pil ffmpeg

echo "== Creating Wi-Fi hotspot 'HaukCam' (phone page: http://10.42.0.1:8080)"
nmcli connection delete HaukCam >/dev/null 2>&1 || true
nmcli connection add type wifi ifname wlan0 con-name HaukCam ssid HaukCam autoconnect yes \
  802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared \
  wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp \
  wifi-sec.psk "$PASS" connection.autoconnect-priority -10
# Low priority: a known home Wi-Fi in range is used first (for updates / copying files);
# at the pitch, with no known Wi-Fi around, the Pi starts its own hotspot.

echo "== Power trims (nothing the recorder uses)"
# Bluetooth radio off: not used, saves a little power and heat on the battery.
CFG=/boot/firmware/config.txt; [ -f "$CFG" ] || CFG=/boot/config.txt
grep -q '^dtoverlay=disable-bt' "$CFG" || echo 'dtoverlay=disable-bt' >> "$CFG"
# Background services the camera never needs (skipped if not installed).
for svc in bluetooth hciuart cups cups-browsed ModemManager triggerhappy; do
  systemctl disable --now "$svc" >/dev/null 2>&1 || true
done

echo "== Installing service"
sed -e "s|__USER__|$USER_NAME|g" -e "s|__DIR__|$DIR|g" "$DIR/pitchcam.service" > /etc/systemd/system/pitchcam.service
systemctl daemon-reload
systemctl enable --now pitchcam

echo "== Done. Check it with:  systemctl status pitchcam   and   journalctl -u pitchcam -f"
