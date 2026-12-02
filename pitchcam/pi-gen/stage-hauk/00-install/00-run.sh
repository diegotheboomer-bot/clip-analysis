#!/bin/bash -e
# pi-gen exports ROOTFS_DIR and the on_chroot shell function.
: "${ROOTFS_DIR:?pi-gen must supply ROOTFS_DIR}"
install -d "${ROOTFS_DIR}/opt/hauk"
cp -a ../files/pitchcam "${ROOTFS_DIR}/opt/hauk/"
on_chroot <<'CHROOT'
getent passwd hauk >/dev/null || useradd --create-home --groups video,gpio hauk
chown -R hauk:hauk /opt/hauk
sed -e 's|__USER__|hauk|g' -e 's|__DIR__|/opt/hauk/pitchcam|g' /opt/hauk/pitchcam/pitchcam.service > /etc/systemd/system/pitchcam.service
systemctl enable pitchcam.service
CHROOT
