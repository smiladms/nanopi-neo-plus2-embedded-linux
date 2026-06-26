# Day 5 — BusyBox Userspace

## Goal

Replace the minimal raw-syscall init with BusyBox to get a real interactive shell in the initramfs.

## What Is BusyBox?

BusyBox is a single statically-linked binary that implements over 300 Unix utilities (sh, ls, mount, ping, httpd, init, etc.). It detects which utility to run based on the name it was invoked as — either via symlinks or the `busybox <command>` syntax. The static build has no runtime dependencies.

## Build BusyBox

```bash
cd ~/embedded-linux-neo
wget https://busybox.net/downloads/busybox-1.36.1.tar.bz2
tar xf busybox-1.36.1.tar.bz2
cd busybox-1.36.1

make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig

# Enable static linking
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- menuconfig
# Settings → Build Options → [*] Build BusyBox as a static binary
```

### Fix build error (Linux 6.x headers incompatibility)

`networking/tc.c` references CBQ kernel structs removed in Linux 6.x:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- menuconfig
# Networking Utilities → [ ] tc (traffic control)  ← disable
```

Then build:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- install CONFIG_PREFIX=../rootfs_staging
```

## Initramfs Structure

```bash
mkdir -p rootfs_staging/{bin,sbin,etc,proc,sys,dev,tmp}
```

BusyBox install creates `bin/busybox` and populates symlinks automatically.

## Init Script

`rootfs_staging/init`:
```sh
#!/bin/sh
mount -t proc none /proc
mount -t sysfs none /sys
mount -t devtmpfs none /dev
exec /bin/sh
```

```bash
chmod +x rootfs_staging/init
```

## Repackage and Deploy

```bash
cd rootfs_staging
find . | cpio -H newc -o | gzip > ../initramfs.cpio.gz
cd ..
sudo cp initramfs.cpio.gz /media/milad/BOOT/
```

## Fix: KASLR Boot Failure

After adding BusyBox the initramfs grew, shifting where it lands in RAM. KASLR picked a relocation address that conflicted. Fix by passing `nokaslr` in bootargs:

```
setenv bootargs "console=ttyS0,115200 nokaslr"
```

> KASLR was later permanently disabled via kernel config (`CONFIG_RANDOMIZE_BASE=n`) in Day 7, retiring this workaround.

## Result

```
Please press Enter to activate this console.
/ # uname -a
Linux (none) 7.1.0 #1 SMP ... aarch64 GNU/Linux
/ # nproc
4
```

Four Cortex-A53 cores, ~477 MB RAM, interactive BusyBox shell.
