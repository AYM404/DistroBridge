#!/bin/bash
# Run only in a fresh, disposable archlinux:base Docker container.
set -euo pipefail
[[ -f /.dockerenv && $EUID == 0 ]] || exit 2
. /etc/os-release
[[ $ID == arch ]] || exit 2
export LC_ALL=C
# Exercise the transport relied on by the mixed HTTPS-helper translation.
printf '%s\n' 'Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch' > /etc/pacman.d/mirrorlist
pacman -Syu --noconfirm
pacman -Q pacman curl

# Literal reviewed commands only. Never execute a pasted command or a community recipe.
printf 'y\n' | pacman -S --needed mono nuget
pacman -Qo /usr/bin/{mono,mcs,nuget}
printf '%s\n' 'class Probe {public static void Main(){System.Console.WriteLine("ok");}}' >/tmp/probe.cs
mcs /tmp/probe.cs
[[ $(mono /tmp/probe.exe) == ok ]]
nuget help > /tmp/nuget.txt
grep '^NuGet Version:' /tmp/nuget.txt

printf 'y\n' | pacman -S --needed openvswitch
pacman -Qo /usr/bin/ovs-vswitchd
ovs-vswitchd --version | grep '^DPDK '
grep -q dpdk_initialized /usr/share/openvswitch/vswitch.ovsschema

printf 'y\n' | pacman -S --needed qemu-img
for tool in qemu-img qemu-io qemu-nbd qemu-storage-daemon; do
  pacman -Qo "/usr/bin/$tool"
  "$tool" --version
done
qemu-img create -f qcow2 /tmp/probe.qcow2 1M
qemu-img check /tmp/probe.qcow2
pacman -Q mono nuget openvswitch dpdk qemu-img
echo 'Arch mapping checks passed'
