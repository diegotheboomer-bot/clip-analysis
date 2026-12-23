#!/bin/bash
# Live camera on the NanoPC-T6 (RK3588) with FriendlyElec's Ubuntu image. Not run on a real board yet.
#   ./setup_live.sh check                                  look what is there, change nothing
#   sudo ./setup_live.sh install LEFT RIGHT "wifi-pass"    e.g. /dev/video11 /dev/video20; starts the phone page at every power-on
DIR="$(cd "$(dirname "$0")" && pwd)"
ok() { if eval "$2" >/dev/null 2>&1; then echo "ok       $1"; else echo "MISSING  $1${3:+: $3}"; fi; }
check() {
  ok "4K recording on the video chip" "gst-inspect-1.0 mpph265enc" "use FriendlyElec's image, plain Ubuntu lacks the Rockchip plugin"
  ok "live encoder on the video chip" "ffmpeg -hide_banner -encoders | grep -q h264_rkmpp" "needs an ffmpeg built with rkmpp; until then the processor does it"
  ok "AI chip library" "python3 -c 'import rknnlite'" "pip3 install rknn-toolkit-lite2"
  ok "Python parts" "python3 -c 'import cv2,numpy,gi'"
  ok "models" "ls $DIR/ball.rknn $DIR/player.rknn" "make them with to_rknn.py on a PC"
  ok "calibration" "ls $DIR/rig_new.json" "see README, Live on the new camera"
  echo "Cameras found:"; v4l2-ctl --list-devices 2>/dev/null
}
case "$1" in
check) check ;;
install)
  if [ "$(id -u)" -ne 0 ] || [ -z "$3" ] || [ ${#4} -lt 8 ]; then sed -n 3,4p "$0"; exit 1; fi
  set -e
  apt-get update
  apt-get install -y python3-gi gir1.2-gst-plugins-base-1.0 gstreamer1.0-plugins-good gstreamer1.0-plugins-bad python3-opencv python3-numpy ffmpeg v4l-utils network-manager
  nmcli connection delete HaukCam >/dev/null 2>&1 || true
  # hotspot only when no known Wi-Fi is near: going live needs the club's Wi-Fi or a phone hotspot
  WIFI=$(nmcli -t -f DEVICE,TYPE device | awk -F: '$2=="wifi"{print $1;exit}')
  [ -n "$WIFI" ] && nmcli connection add type wifi ifname "$WIFI" con-name HaukCam ssid HaukCam autoconnect yes 802-11-wireless.mode ap 802-11-wireless.band bg \
    ipv4.method shared wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn wifi-sec.pairwise ccmp wifi-sec.group ccmp wifi-sec.psk "$4" connection.autoconnect-priority -10
  USER_NAME="${SUDO_USER:-root}"
  cat > /etc/systemd/system/haukcam-live.service <<EOF
[Unit]
Description=Hauk Cam live
After=network.target
[Service]
User=$USER_NAME
WorkingDirectory=$DIR
ExecStart=/usr/bin/python3 $DIR/liveserver.py --cal $DIR/rig_new.json --left $2 --right $3 --ball $DIR/ball.rknn --players $DIR/player.rknn
Restart=always
RestartSec=3
TimeoutStopSec=40
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload && systemctl enable --now haukcam-live
  check ;;
*) sed -n 2,4p "$0" ;;
esac
