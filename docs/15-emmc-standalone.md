# Day 15 — eMMC Standalone Boot

## Goal

Move the entire system from SD card + NFS to internal eMMC. After this, the board boots with no SD card, no host machine, and no network dependency.

## H5 Boot Source Priority

The Allwinner H5 BootROM scans boot sources in fixed order:
1. SPI flash (not present on this board)
2. SD card
3. eMMC

Remove the SD card → BootROM falls through to eMMC automatically.

## eMMC Layout

```
mmcblk1 (raw, offset 8 KB)  →  U-Boot SPL
mmcblk1p1 (FAT32, 256 MB)   →  Kernel Image + DTB
mmcblk1p2 (SquashFS, ~244 MB) →  Read-only rootfs
mmcblk1p3 (ext4, remaining)  →  Writable data partition
```

## Step 1: Flash U-Boot SPL to eMMC

Boot from SD card (or NFS), then from the board:

```sh
# On board — flash SPL to eMMC at offset 8 KB
dd if=/path/to/u-boot-sunxi-with-spl.bin of=/dev/mmcblk1 bs=1024 seek=8 conv=fsync
```

Or from the Ubuntu host (eMMC appears as `/dev/mmcblk1` on the board but is not directly accessible from host without booting):

```bash
# Transfer the SPL to the board first (via NFS or scp)
scp u-boot-sunxi-with-spl.bin milad@192.168.10.20:/tmp/
# Then on the board:
dd if=/tmp/u-boot-sunxi-with-spl.bin of=/dev/mmcblk1 bs=1024 seek=8 conv=fsync
```

## Step 2: Partition the eMMC

From the board (booted from SD/NFS):

```sh
parted /dev/mmcblk1 mklabel msdos
parted /dev/mmcblk1 mkpart primary fat32 1MiB 257MiB
parted /dev/mmcblk1 mkpart primary 257MiB 501MiB
parted /dev/mmcblk1 mkpart primary ext4 501MiB 100%

mkfs.vfat -F 32 /dev/mmcblk1p1
# mmcblk1p2: no mkfs — SquashFS image written raw
mkfs.ext4 /dev/mmcblk1p3
```

## Step 3: Copy Kernel and DTB to eMMC BOOT Partition

```sh
mkdir -p /mnt/emmc_boot
mount /dev/mmcblk1p1 /mnt/emmc_boot
cp /boot/Image /mnt/emmc_boot/
cp /boot/sun50i-h5-nanopi-neo-plus2.dtb /mnt/emmc_boot/
umount /mnt/emmc_boot
```

## Step 4: Write SquashFS to eMMC

```sh
dd if=/root/rootfs.squashfs of=/dev/mmcblk1p2 bs=4M
sync
```

## Step 5: Update U-Boot bootargs

In U-Boot, update `root=` to point at eMMC partition:

```
setenv bootargs_local "console=ttyS0,115200 root=/dev/mmcblk1p2 rootwait ro"
setenv bootcmd "setenv bootargs ${bootargs_local}; fatload mmc 1:1 ${kernel_addr_r} Image; fatload mmc 1:1 ${fdt_addr_r} sun50i-h5-nanopi-neo-plus2.dtb; booti ${kernel_addr_r} - ${fdt_addr_r}"
saveenv
```

> `mmc 1:1` refers to eMMC (device 1) partition 1.

## Step 6: Remove SD Card and Boot

Power off → remove SD card → power on.

## Expected Boot Output

```
VFS: Mounted root (squashfs filesystem) readonly on device 179:2.
EXT4-fs (mmcblk1p3): mounted filesystem r/w without journal.
Run /sbin/init as init process
Please press Enter to activate this console.
```

## Verify

```sh
uname -a
# Linux (none) 7.1.0-neo-g6edc20078ad0 ... aarch64 GNU/Linux

mount | grep mmcblk1
# /dev/mmcblk1p2 on / type squashfs (ro)
# /dev/mmcblk1p3 on /data type ext4 (rw)
```

Board is fully self-contained. No SD card. No host. No NFS.
