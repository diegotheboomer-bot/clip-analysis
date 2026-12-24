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
  echo "Button, battery, heat:"; python3 "$DIR/box.py" check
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
  # the camera program runs as a normal user: let it read the button and the battery meter, and switch the camera off, nothing else
  groupadd -f haukcam; [ "$USER_NAME" = root ] || usermod -aG haukcam,video "$USER_NAME"
  printf 'SUBSYSTEM=="gpio", KERNEL=="gpiochip*", GROUP="haukcam", MODE="0660"\nSUBSYSTEM=="i2c-dev", GROUP="haukcam", MODE="0660"\n' > /etc/udev/rules.d/60-haukcam.rules
  udevadm control --reload && udevadm trigger --subsystem-match=gpio --subsystem-match=i2c-dev || true
  echo "$USER_NAME ALL=(root) NOPASSWD: $(command -v systemctl) poweroff" > /etc/sudoers.d/haukcam.new
  chmod 440 /etc/sudoers.d/haukcam.new; visudo -cqf /etc/sudoers.d/haukcam.new && mv /etc/sudoers.d/haukcam.new /etc/sudoers.d/haukcam
  # the very last step of switching off, when every file is safe: cut the battery. Not on a restart.
  mkdir -p /usr/lib/systemd/system-shutdown /etc/systemd/system.conf.d
  printf '#!/bin/sh\n[ "$1" = poweroff ] && exec /usr/bin/python3 -B "%s/box.py" off\nexit 0\n' "$DIR" > /usr/lib/systemd/system-shutdown/haukcam
  chmod 755 /usr/lib/systemd/system-shutdown/haukcam
  # if the whole board hangs, its own watchdog starts it again
  printf '[Manager]\nRuntimeWatchdogSec=30\n' > /etc/systemd/system.conf.d/haukcam.conf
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
WatchdogSec=60
NotifyAccess=main
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload && systemctl enable --now haukcam-live
  check ;;
*) sed -n 2,4p "$0" ;;
esac
