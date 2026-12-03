#!/usr/bin/env bash
# Artefactos públicos de recuperación; no descarga ni exporta datos de usuarios.
set -euo pipefail
umask 077
mkdir -p /var/tmp/moodsitto-dr-os
cd /var/tmp/moodsitto-dr-os
curl -fsS --retry 2 https://cloud-images.ubuntu.com/noble/current/SHA256SUMS -o SHA256SUMS
curl -fsS --retry 2 https://cloud-images.ubuntu.com/noble/current/SHA256SUMS.gpg -o SHA256SUMS.gpg
gpgv --keyring /usr/share/keyrings/ubuntu-cloudimage-keyring.gpg SHA256SUMS.gpg SHA256SUMS
expected=$(awk '$2=="*noble-server-cloudimg-amd64.img" || $2=="noble-server-cloudimg-amd64.img" {print $1}' SHA256SUMS)
[[ "$expected" =~ ^[0-9a-f]{64}$ ]] || exit 2
if [[ ! -s ubuntu.img ]] || ! printf '%s  ubuntu.img\n' "$expected" | sha256sum --check --status; then
  curl -fsS --retry 2 https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img -o ubuntu.img
fi
printf '%s  ubuntu.img\n' "$expected" | sha256sum --check
nice -n 19 ionice -c 3 qemu-img convert -f qcow2 -O vhdx -o subformat=dynamic ubuntu.img ubuntu.vhdx
curl -fsS --retry 2 https://download.docker.com/linux/static/stable/x86_64/docker-29.10.1.tgz -o docker.tgz
curl -fsS https://download.docker.com/linux/static/stable/x86_64/docker-29.10.1.tgz.sha256 -o docker.sha256
sed 's/docker-29.10.1.tgz/docker.tgz/' docker.sha256 | sha256sum --check
sha256sum ubuntu.img ubuntu.vhdx docker.tgz
echo VM_ARTIFACTS_READY
