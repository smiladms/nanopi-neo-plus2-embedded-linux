# Day 9 — NFS Root Filesystem

## Goal

Boot the board with its root filesystem served over NFS from the Ubuntu host. This eliminates the SD card swap cycle during development — file changes on the host are instantly visible on the board.

## Kernel Requirements

Ethernet must be compiled **built-in** (`=y`), not as a module (`=m`). A module cannot be loaded before the rootfs is mounted — circular dependency.

Required symbols (all `=y`):
```
CONFIG_ARCH_SUNXI=y
CONFIG_NET=y
CONFIG_ETHERNET=y
CONFIG_STMMAC_ETH=y
CONFIG_STMMAC_PLATFORM=y
CONFIG_DWMAC_SUN8I=y
CONFIG_NFS_FS=y
CONFIG_ROOT_NFS=y
CONFIG_IP_PNP=y
CONFIG_IP_PNP_DHCP=y   (or BOOTP/RARP)
```

> Adding `ARCH_SUNXI=y` triggers the Sunxi pinctrl subsystem, which causes a mid-boot console transition. Add `earlycon` to bootargs to keep output visible.

Rebuild kernel and reflash after config changes.

## Host: Export NFS Share

```bash
sudo apt-get install nfs-kernel-server

# Create the rootfs export directory
sudo mkdir -p /srv/nfs/rootfs

# Export it
echo "/srv/nfs/rootfs 192.168.10.0/24(rw,sync,no_subtree_check,no_root_squash)" \
    | sudo tee -a /etc/exports

sudo exportfs -ra
sudo systemctl restart nfs-kernel-server
```

## Populate NFS Rootfs

Copy BusyBox userspace and config files to `/srv/nfs/rootfs/`:

```bash
sudo make -C ~/embedded-linux-neo/busybox-1.36.1 \
    ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    install CONFIG_PREFIX=/srv/nfs/rootfs
sudo mkdir -p /srv/nfs/rootfs/{proc,sys,dev,tmp,etc/init.d}
# Copy inittab, rcS from rootfs/etc/ in this repo
```

## U-Boot Environment Variables

```
setenv nfsroot "192.168.10.13:/srv/nfs/rootfs"
setenv nfsip "192.168.10.20::192.168.10.1:255.255.255.0::eth0:off"
setenv nfsargs "root=/dev/nfs nfsroot=${nfsroot},v3,tcp ip=${nfsip} earlycon"
setenv loadimg "fatload mmc 0:1 ${kernel_addr_r} Image"
setenv loaddtb "fatload mmc 0:1 ${fdt_addr_r} sun50i-h5-nanopi-neo-plus2.dtb"
setenv nfscmd "setenv bootargs ${nfsargs} console=ttyS0,115200"
setenv nfsgo "booti ${kernel_addr_r} - ${fdt_addr_r}"
setenv nfsboot "run nfscmd; run loadimg; run loaddtb; run nfsgo"
setenv bootcmd "run nfsboot"
saveenv
```

> **U-Boot variable expansion is not recursive.** `setenv bootargs ${nfsargs}` does not expand `${nfsroot}` inside `nfsargs`. The `nfscmd` variable sets `bootargs` inline so sub-variables expand at execution time.

## Verify

On the board:
```sh
cat /proc/mounts | grep nfs
# 192.168.10.13:/srv/nfs/rootfs / nfs ...

# Live edit test: on Ubuntu host:
echo "hello" > /srv/nfs/rootfs/tmp/test.txt
# On board immediately:
cat /tmp/test.txt
# hello
```
