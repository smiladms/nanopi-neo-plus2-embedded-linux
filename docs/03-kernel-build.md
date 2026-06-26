# Day 3 — Kernel Build

## Goal

Clone, configure, and build the Linux kernel for the H5 SoC. Boot it under U-Boot to confirm it runs (expected to panic — no rootfs yet).

## Clone the Kernel

```bash
cd ~/embedded-linux-neo/kernel
git clone --depth=1 https://github.com/torvalds/linux.git
cd linux
```

## Configure

The `arm64` defconfig already includes `CONFIG_ARCH_SUNXI=y` for Allwinner SoCs:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig
```

## Build

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) Image dtbs
```

Output files:
- `arch/arm64/boot/Image` — uncompressed kernel image (~47 MB)
- `arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-neo-plus2.dtb` — Device Tree Blob

## Partition the SD Card

> **Do this BEFORE flashing U-Boot.** `mklabel` wipes the raw sector where the SPL lives.

```bash
sudo parted /dev/sdb mklabel msdos
sudo parted /dev/sdb mkpart primary fat32 1MiB 257MiB
sudo mkfs.vfat -F 32 /dev/sdb1
```

Then reflash U-Boot SPL (see Day 2).

## Copy Kernel to SD Card

```bash
sudo mount /dev/sdb1 /media/milad/BOOT
sudo cp arch/arm64/boot/Image /media/milad/BOOT/
sudo cp arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-neo-plus2.dtb /media/milad/BOOT/
sudo umount /media/milad/BOOT
```

## Boot via U-Boot

At the U-Boot `=>` prompt:

```
fatload mmc 0:1 $kernel_addr_r Image
fatload mmc 0:1 $fdt_addr_r sun50i-h5-nanopi-neo-plus2.dtb
booti $kernel_addr_r - $fdt_addr_r
```

## Expected Result

The kernel boots and panics with:

```
VFS: Cannot open root device "(null)" or unknown-block(0,0)
Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(0,0)
```

This is correct. The kernel ran. It found no rootfs — that comes in later days.

The board identifies as:
```
Machine model: FriendlyARM NanoPi NEO Plus2
```
