# Day 7 — Kernel Configuration Tools

## Goal

Audit the running kernel config, learn the configuration toolchain, disable KASLR permanently, set a custom local version string, and produce a minimal portable defconfig.

## Audit the Running Config

With `CONFIG_IKCONFIG_PROC=y`, the full config is available at runtime:

```bash
# On the board
zcat /proc/config.gz | grep RANDOMIZE_BASE
zcat /proc/config.gz | grep IKCONFIG
```

## menuconfig

The interactive kernel configuration UI:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- menuconfig
```

- `/` — search for a symbol by name
- Space — cycle through built-in (`*`) / module (`M`) / disabled (` `)
- After saving, always verify with `grep` — never assume menuconfig did what you intended

## scripts/config — Command-line Config Editing

Edit `.config` without opening menuconfig:

```bash
cd ~/embedded-linux-neo/kernel/linux

# Disable KASLR permanently (was causing boot failures with initramfs)
./scripts/config --disable CONFIG_RANDOMIZE_BASE

# Set custom version string
./scripts/config --set-str CONFIG_LOCALVERSION "-neo"

# Verify
grep LOCALVERSION .config
```

Always run `make olddefconfig` after editing `.config` directly:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
```

> **Critical:** Always include `ARCH=arm64`. Without it, `olddefconfig` silently drops arm64-specific symbols.

## savedefconfig — Minimal Board Config

The full `.config` is 11,894 lines. `savedefconfig` strips it to only options that differ from defaults:

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- savedefconfig
wc -l defconfig        # 1924 lines — portable, reviewable, version-controllable
cp defconfig ~/embedded-linux-neo/images/nanopi-neo-plus2.defconfig
```

This file is included in this repository at `kernel/nanopi-neo-plus2.defconfig`.

## To restore the config from defconfig

```bash
cp kernel/nanopi-neo-plus2.defconfig \
    ~/embedded-linux-neo/kernel/linux/arch/arm64/configs/

make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
    nanopi-neo-plus2_defconfig
```

## Rebuild After Config Changes

```bash
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) Image dtbs
sudo cp arch/arm64/boot/Image /media/milad/BOOT/
sudo cp arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-neo-plus2.dtb /media/milad/BOOT/
```

## Result

```
uname -r
7.1.0-neo-g6edc20078ad0

cat /proc/cmdline
# No nokaslr — KASLR is off at the kernel level, not via cmdline workaround
```
