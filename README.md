# Embedded Linux from Scratch — NanoPi NEO Plus2
![NanoPi NEO Plus2 Board](images/board.jpg)
A complete embedded Linux system built entirely from source on real hardware, layer by layer. No Buildroot, no Yocto — every component compiled and configured manually.

## Hardware

| Item | Details |
|------|---------|
| Board | FriendlyElec NanoPi NEO Plus2 |
| SoC | Allwinner H5 (quad Cortex-A53, AArch64) |
| RAM | 512 MB LPDDR3 |
| Storage | 8 GB eMMC + microSD slot |
| Network | Gigabit Ethernet (DWMAC/GMAC) |

## What Was Built

| Layer | Component | Details |
|-------|-----------|---------|
| Bootloader | ARM Trusted Firmware + U-Boot | SPL → BL31 (EL3) → U-Boot proper (EL2) |
| Kernel | Linux 7.1.0 from source | arm64 + board-specific config, custom localversion |
| Userspace | BusyBox (static AArch64) | Init, shell, httpd, standard utilities |
| Development root | NFS root filesystem | Board mounts rootfs from host over Ethernet |
| Web server | BusyBox httpd + CGI | Browser control from Windows PC |
| Block filesystems | SquashFS + ext4 + tmpfs + OverlayFS | Read-only root, writable data, RAM temp |
| Flash filesystems | MTD + JFFS2 + UBI/UBIFS | Simulated NAND via nandsim kernel modules |
| Final state | eMMC standalone boot | No SD card, no host, no NFS required |

## Development Environment

| Item | Value |
|------|-------|
| Host machine | Ubuntu (Dell), `192.168.10.13` |
| Board IP | `192.168.10.20` |
| Windows PC | `192.168.10.12` |
| Cross-compiler | `aarch64-linux-gnu-` (GCC 13.3.0) |
| Serial console | USB-to-TTL → `/dev/ttyUSB0`, 115200 baud, 3.3V |
| Project root | `~/embedded-linux-neo/` |
| Kernel source | `~/embedded-linux-neo/kernel/linux` |

## Repository Layout

```
kernel/
  nanopi-neo-plus2.defconfig   ← minimal board kernel config (savedefconfig output)

rootfs/
  etc/
    inittab                    ← BusyBox init configuration
    fstab                      ← filesystem mount table
    init.d/
      rcS                      ← startup script (service auto-discovery loop)
      S50httpd                 ← BusyBox httpd init script
  www/
    index.html                 ← static web page served from board
    cgi-bin/
      status.cgi               ← dynamic board status page (shell CGI)

modules/
  hello/
    hello.c                    ← out-of-tree kernel module example
    Makefile                   ← kbuild-compatible module Makefile

scripts/
  setup_network.sh             ← Ubuntu host network setup (required before SSH)

docs/
  01-environment-setup.md
  02-bootloader.md
  03-kernel-build.md
  04-initramfs.md
  05-busybox.md
  06-persistent-rootfs.md
  07-kernel-config-tools.md
  08-kernel-modules.md
  09-nfs-root.md
  10-http-server.md
  11-12-block-filesystems.md
  13-14-flash-filesystems.md
  15-emmc-standalone.md
```

## Build Order

Follow the docs in numbered order. Each doc covers the theory and exact commands used.

1. [Environment Setup](docs/01-environment-setup.md)
2. [Bootloader — ATF + U-Boot](docs/02-bootloader.md)
3. [Kernel Build](docs/03-kernel-build.md)
4. [Minimal Initramfs](docs/04-initramfs.md)
5. [BusyBox Userspace](docs/05-busybox.md)
6. [Persistent Root Filesystem](docs/06-persistent-rootfs.md)
7. [Kernel Configuration Tools](docs/07-kernel-config-tools.md)
8. [Loadable Kernel Modules](docs/08-kernel-modules.md)
9. [NFS Root Filesystem](docs/09-nfs-root.md)
10. [Embedded HTTP Server](docs/10-http-server.md)
11–12. [Block Filesystems](docs/11-12-block-filesystems.md)
13–14. [Flash Filesystems — MTD, JFFS2, UBI/UBIFS](docs/13-14-flash-filesystems.md)
15. [eMMC Standalone Boot](docs/15-emmc-standalone.md)

## Final eMMC Layout

The board boots completely standalone from internal eMMC:

```
mmcblk1 (raw, offset 8 KB)  →  U-Boot SPL
mmcblk1p1 (FAT32, 256 MB)   →  Kernel Image + sun50i-h5-nanopi-neo-plus2.dtb
mmcblk1p2 (SquashFS)        →  Read-only root filesystem
mmcblk1p3 (ext4)            →  Writable data partition
```

Power on with no SD card, no host machine, no network — boots to shell.

## Key Lessons Learned

- **Partition before flashing U-Boot:** `parted mklabel` destroys data at byte offset 8192 where the Allwinner SPL lives. Always partition first, flash SPL second.
- **Boot-critical drivers must be `=y`:** Ethernet, MMC, pinctrl — any driver needed before the root filesystem mounts cannot be a loadable module. Modules create a circular dependency.
- **Always specify `ARCH=arm64` for defconfig operations:** `make olddefconfig` without it silently drops arm64-specific symbols.
- **U-Boot variable expansion is not recursive:** Sub-variables inside `nfsargs` do not expand when assigned with `setenv`. They expand at execution time via a separate command variable.
- **Sunxi pinctrl causes mid-boot console hang:** Enabling `ARCH_SUNXI=y` triggers a pinctrl console handover. Add `earlycon` to bootargs to keep console output.
- **`make Image` skips Module.symvers:** Use bare `make` (no target) to regenerate `Module.symvers` after enabling `CONFIG_MODULES`.
