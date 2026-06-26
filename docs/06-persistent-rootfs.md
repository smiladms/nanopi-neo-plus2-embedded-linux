# Day 6 — Persistent Root Filesystem

## Goal

Move from ephemeral initramfs (lost on reboot) to a persistent ext4 root filesystem on the SD card.

## SD Card Layout

```
/dev/sdb1  (256 MB, FAT32)  →  BOOT — kernel Image + DTB
/dev/sdb2  (rest, ext4)     →  rootfs — persistent root filesystem
```

## Repartition SD Card

```bash
sudo parted /dev/sdb mklabel msdos
sudo parted /dev/sdb mkpart primary fat32 1MiB 257MiB
sudo parted /dev/sdb mkpart primary ext4 257MiB 100%
sudo mkfs.vfat -F 32 /dev/sdb1
sudo mkfs.ext4 /dev/sdb2
```

Then reflash U-Boot SPL (see Day 2).

## Populate the Rootfs

```bash
sudo mount /dev/sdb2 /media/milad/rootfs

# Install BusyBox
sudo make -C ~/embedded-linux-neo/busybox-1.36.1 \
    ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    install CONFIG_PREFIX=/media/milad/rootfs

# Create required directories
sudo mkdir -p /media/milad/rootfs/{proc,sys,dev,tmp,etc/init.d}

# Seed essential device nodes (devtmpfs will populate the rest at boot)
sudo mknod /media/milad/rootfs/dev/console c 5 1
sudo mknod /media/milad/rootfs/dev/null c 1 3
```

## BusyBox Init Configuration

`/etc/inittab` — tells BusyBox init what to run:
```
::sysinit:/etc/init.d/rcS
::askfirst:/bin/sh
::ctrlaltdel:/sbin/reboot
::shutdown:/sbin/swapoff -a
::shutdown:/bin/umount -a -r
```

`/etc/init.d/rcS` — startup script:
```sh
#!/bin/sh
mount -t proc none /proc
mount -t sysfs none /sys
mount -t devtmpfs none /dev
```

```bash
sudo chmod +x /media/milad/rootfs/etc/init.d/rcS
```

## U-Boot Boot Command

```
setenv bootargs "console=ttyS0,115200 root=/dev/mmcblk0p2 rootwait rw"
fatload mmc 0:1 $kernel_addr_r Image
fatload mmc 0:1 $fdt_addr_r sun50i-h5-nanopi-neo-plus2.dtb
booti $kernel_addr_r - $fdt_addr_r
```

The `-` in `booti` tells U-Boot there is no initramfs.

## Save to U-Boot Environment

```
setenv bootcmd 'fatload mmc 0:1 $kernel_addr_r Image; fatload mmc 0:1 $fdt_addr_r sun50i-h5-nanopi-neo-plus2.dtb; booti $kernel_addr_r - $fdt_addr_r'
saveenv
```

Board now boots Linux automatically on power-on.

## Verify Persistence

```sh
echo "test" > /tmp/persist_test.txt
reboot
# After reboot:
cat /tmp/persist_test.txt   # file survives — rootfs is persistent
```
