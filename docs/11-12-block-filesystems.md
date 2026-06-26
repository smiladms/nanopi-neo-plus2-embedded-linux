# Days 11–12 — Block Filesystems

## Goal

Transition from NFS boot to local SD card boot using a production-style three-partition layout: SquashFS (read-only root) + ext4 (writable data) + tmpfs (RAM temp), with OverlayFS layering writes on top of the read-only root.

---

## Day 11 — SquashFS + ext4 + tmpfs

### Why SquashFS for the Root?

SquashFS is a compressed, read-only block filesystem. Benefits for embedded:
- Smaller storage footprint (LZ4 achieved ~80% compression: 764 MB → 150 MB)
- The read-only property prevents accidental corruption of the root
- Fast mount (no fsck needed)
- Writable data lives on a separate ext4 partition

### Kernel Config

SquashFS must be **built-in** (`=y`) — it's needed to mount the root filesystem, so it cannot be a module:

```bash
./scripts/config --enable CONFIG_SQUASHFS
./scripts/config --set-val CONFIG_SQUASHFS y   # ensure =y, not =m
```

Rebuild kernel, reflash.

### SD Card Layout (3 partitions)

```
sdb1  (256 MB, FAT32)  →  BOOT — kernel Image + DTB
sdb2  (250 MB, raw)    →  SquashFS image (written with dd, not mkfs)
sdb3  (rest, ext4)     →  Writable data partition
```

```bash
sudo parted /dev/sdb mklabel msdos
sudo parted /dev/sdb mkpart primary fat32 1MiB 257MiB
sudo parted /dev/sdb mkpart primary 257MiB 507MiB
sudo parted /dev/sdb mkpart primary ext4 507MiB 100%

sudo mkfs.vfat -F 32 /dev/sdb1
# sdb2: no mkfs — SquashFS image is written raw
sudo mkfs.ext4 /dev/sdb3
```

Reflash U-Boot SPL after partitioning.

### Build SquashFS Image

```bash
sudo mksquashfs /srv/nfs/rootfs \
    /tmp/rootfs.squashfs \
    -comp lz4 -Xhc \
    -e /tmp
```

### Write SquashFS to SD Card

```bash
# dd writes the image raw to the partition block device
sudo dd if=/tmp/rootfs.squashfs of=/dev/sdb2 bs=4M
sudo sync
```

### Format Data Partition

```bash
sudo mkfs.ext4 /dev/sdb3
```

### /etc/fstab

```
/dev/mmcblk0p3  /data   ext4    defaults    0   2
none            /tmp    tmpfs   size=64M    0   0
```

### U-Boot Local Boot Variables

```
setenv bootargs_local "console=ttyS0,115200 root=/dev/mmcblk0p2 rootwait ro"
setenv localboot "setenv bootargs ${bootargs_local}; fatload mmc 0:1 ${kernel_addr_r} Image; fatload mmc 0:1 ${fdt_addr_r} sun50i-h5-nanopi-neo-plus2.dtb; booti ${kernel_addr_r} - ${fdt_addr_r}"
saveenv
```

Boot with: `run localboot`

### Result

```
VFS: Mounted root (squashfs filesystem) readonly on device 179:2.
```

```sh
mount | grep squashfs   # / on /dev/mmcblk0p2 type squashfs (ro)
mount | grep ext4       # /data on /dev/mmcblk0p3 type ext4 (rw)
df -h /tmp              # tmpfs 64M
```

---

## Day 12 — OverlayFS

### What Is OverlayFS?

OverlayFS merges two directory trees: a read-only **lower** layer (SquashFS root) and a writable **upper** layer (on ext4 or tmpfs). The merged view is presented at the **merged** mount point.

```
merged/  ← what processes see (read-write view)
  ├── upper/   ← changes go here (on writable storage)
  └── lower/   ← original read-only content (SquashFS)
```

Key behaviors:
- **New files:** written directly to `upper/`
- **Modified files:** copied from `lower/` to `upper/` on first write (copy-up), then modified in `upper/`
- **Deleted files:** a whiteout (character device 0,0) is created in `upper/` to mask the `lower/` entry

### Load the Module

```bash
modprobe overlay
# (CONFIG_OVERLAY_FS=m was built as module)
```

### Mount Example

```bash
mkdir -p /tmp/lower /tmp/upper /tmp/work /tmp/merged
mount -t overlay overlay \
    -o lowerdir=/tmp/lower,upperdir=/tmp/upper,workdir=/tmp/work \
    /tmp/merged
```

### tmpfs for /var and /run

Added to `/etc/fstab` for volatile directories that must be writable but don't need persistence:

```
none  /var  tmpfs  size=32M  0  0
none  /run  tmpfs  size=8M   0  0
```

`rcS` creates required subdirectories after mount:
```sh
mkdir -p /var/log /var/run /run/lock
```

### Rebuild and Reflash SquashFS

After rootfs changes, rebuild from NFS source while booted from NFS:

```bash
# On Ubuntu host
sudo mksquashfs /srv/nfs/rootfs \
    /srv/nfs/rootfs/root/rootfs.squashfs \
    -comp lz4 -Xhc \
    -e /srv/nfs/rootfs/root \
    -e /srv/nfs/rootfs/tmp

# On board (booted from NFS)
dd if=/root/rootfs.squashfs of=/dev/mmcblk0p2 bs=4M
```

> Do not stage the image in `/tmp/` — tmpfs mounts hide NFS-provided content in `/tmp/`.

### Final tmpfs Mounts at Boot

```
tmpfs on /tmp  (64 MB)
tmpfs on /var  (32 MB)
tmpfs on /run  (8 MB)
devtmpfs on /dev
```
