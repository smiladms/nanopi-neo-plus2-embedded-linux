# Days 13–14 — Flash Filesystems (MTD, JFFS2, UBI/UBIFS)

## Goal

Understand the Linux MTD subsystem and flash filesystem stack. Build and use JFFS2 and UBI/UBIFS on simulated NAND flash (since the NanoPi uses eMMC, not raw NAND).

---

## Day 13 — Theory and MTD Setup

### Why Flash Needs Special Filesystems

Raw NAND flash has properties that make standard block filesystems (ext4, FAT) inappropriate:

| Property | Problem for ext4 |
|----------|-----------------|
| Erase-before-write | Cannot overwrite in place — entire erase block must be erased first |
| Wear leveling needed | Same cells die after ~10,000–100,000 erase cycles |
| Bad block management | Blocks can go bad; must be tracked and skipped |
| OOB area | Extra bytes per page for ECC and metadata |

### MTD Subsystem

The Linux MTD (Memory Technology Device) subsystem is the abstraction layer for raw flash:

```
Application
    ↓
VFS (open/read/write)
    ↓
Flash filesystem (JFFS2 / UBIFS)
    ↓
MTD subsystem (erase, read, write raw flash pages)
    ↓
MTD driver (nandsim / real NAND driver)
    ↓
Hardware
```

### Flash Filesystems Compared

| Filesystem | Design | Use Case |
|-----------|--------|----------|
| JFFS2 | Log-structured, scans entire flash on mount | Simple, small partitions |
| YAFFS2 | Object-based, faster mount | Older design, less common now |
| UBIFS | B-tree index, sits on UBI layer | Modern, recommended |

### UBI Layer

UBI (Unsorted Block Images) sits between MTD and UBIFS:
- Maps logical erase blocks (LEBs) to physical erase blocks (PEBs)
- Handles wear leveling and bad block management
- Supports multiple named volumes on one device

### NanoPi NEO Plus2 and eMMC

This board has **eMMC**, not raw NAND. eMMC exposes a standard block device (`/dev/mmcblk1`) — Linux has no MTD access to it. The eMMC controller handles wear leveling internally.

For hands-on practice with the MTD stack, the kernel provides simulation modules:
- `nandsim` — simulates a NAND chip in RAM
- `MTD_MTDRAM` — simulates a NOR chip in RAM

### Kernel Config for MTD Simulation

```bash
./scripts/config --module CONFIG_JFFS2_FS
./scripts/config --enable CONFIG_MTD_RAW_NAND
./scripts/config --module CONFIG_MTD_NAND_NANDSIM
./scripts/config --module CONFIG_MTD_MTDRAM

make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
```

Deploy kernel + modules, reboot.

---

## Day 14 — JFFS2 and UBI/UBIFS Practical

### JFFS2 on Simulated NAND

```bash
# Load nandsim — creates a simulated NAND at /dev/mtd0
modprobe nandsim first_id_byte=0x20 second_id_byte=0xaa \
    third_id_byte=0x00 fourth_id_byte=0x15

# Verify MTD device
cat /proc/mtd
# mtd0: 08000000 00020000 "NAND simulator partition 0"

modprobe jffs2

# Format (erase) the MTD device
flash_eraseall /dev/mtd0

# Mount JFFS2
mkdir -p /mnt/jffs2
mount -t jffs2 /dev/mtd0 /mnt/jffs2

# Write and read
echo "hello JFFS2" > /mnt/jffs2/test.txt
cat /mnt/jffs2/test.txt
```

### UBI/UBIFS Complete Stack

```bash
# Load modules
modprobe ubi mtd=0
# UBI attaches to /dev/mtd0, creates /dev/ubi0

# Create a volume
ubimkvol /dev/ubi0 -N data -m

modprobe ubifs

# Mount
mkdir -p /mnt/ubifs
mount -t ubifs ubi0:data /mnt/ubifs

# Write
echo "hello UBIFS from board" > /mnt/ubifs/board_write.txt
cat /mnt/ubifs/board_write.txt

# Unmount and detach
umount /mnt/ubifs
modprobe -r ubifs
modprobe -r ubi

# Reattach and remount — verify persistence
modprobe ubi mtd=0
modprobe ubifs
mount -t ubifs ubi0:data /mnt/ubifs
cat /mnt/ubifs/board_write.txt   # file survives UBI detach/reattach
```

### The Complete Flash Stack

```
┌──────────────────────────────────────────────────────┐
│                    Application                        │
├──────────────────────────────────────────────────────┤
│              VFS (open/read/write)                    │
├───────────────────────┬──────────────────────────────┤
│       JFFS2           │          UBIFS               │
│  (log-structured)     │   (B-tree index, journal)    │
├───────────────────────┤          ↕                   │
│                       │          UBI                 │
│   MTD direct          │  (wear leveling, volumes,    │
│                       │   PEB ↔ LEB mapping)         │
├───────────────────────┴──────────────────────────────┤
│                  MTD subsystem                        │
├──────────────────────────────────────────────────────┤
│  nandsim (RAM simulation) │  Real NAND driver        │
├──────────────────────────────────────────────────────┤
│                  Flash hardware                       │
└──────────────────────────────────────────────────────┘
```

> The NanoPi eMMC sits **outside** this stack entirely — it is a block device. The eMMC controller manages wear leveling internally. Use ext4 / SquashFS on eMMC, not JFFS2 / UBIFS.
