# Day 8 — Loadable Kernel Modules

## Goal

Enable module support in the kernel, write an out-of-tree module, build it, load it on the board, and integrate it with the module system via `modprobe`.

## Enable Module Support in Kernel

```bash
./scripts/config --enable CONFIG_MODULES
./scripts/config --enable CONFIG_MODULE_UNLOAD
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
```

> **Critical:** Run bare `make` (no target restriction) to regenerate `Module.symvers`. `make Image` skips `vmlinux`/modpost if `Image` is up-to-date, so `Module.symvers` never gets created. Without it, out-of-tree module builds fail with `"_printk" undefined`.

```bash
# Full kernel rebuild — generates Module.symvers
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
```

Reflash both `Image` and `DTB` after this rebuild (vermagic must match).

## Module Source

See `modules/hello/hello.c` in this repository.

The module demonstrates:
- `module_init` / `module_exit` lifecycle
- `printk` with `KERN_INFO` log level
- `module_param` for runtime parameters
- `MODULE_LICENSE`, `MODULE_AUTHOR`, `MODULE_DESCRIPTION`

## Build the Module

```bash
make -C ~/embedded-linux-neo/kernel/linux \
    ARCH=arm64 \
    CROSS_COMPILE=aarch64-linux-gnu- \
    M=$(pwd) \
    modules
```

Output: `hello.ko`

## Deploy to Board

```bash
# Copy the .ko file
sudo cp hello.ko /media/milad/rootfs/lib/modules/$(uname -r)/extra/
# or copy to board via NFS mount
```

## Load / Unload

```bash
# Load by path
insmod hello.ko

# Verify
lsmod | grep hello
dmesg | tail -5

# Unload
rmmod hello

# With parameters
insmod hello.ko name="Milad" count=3
# Check parameter values via sysfs:
cat /sys/module/hello/parameters/name
```

## Register with Module System

```bash
# Install modules into the module tree
sudo make -C ~/embedded-linux-neo/kernel/linux \
    ARCH=arm64 \
    CROSS_COMPILE=aarch64-linux-gnu- \
    INSTALL_MOD_PATH=/media/milad/rootfs \
    modules_install

# On the board — regenerate module dependency index
depmod -a

# Now load by name without path
modprobe hello name="Milad" count=2
modprobe -r hello
```
