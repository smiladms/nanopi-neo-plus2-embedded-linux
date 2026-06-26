# Day 2 — Bootloader (ARM Trusted Firmware + U-Boot)

## Goal

Build the complete AArch64 boot chain from source and flash it to the SD card.

## Boot Chain on Allwinner H5

```
Power on
  → H5 BootROM (factory-burned, reads SD at offset 8 KB)
  → U-Boot SPL (Secondary Program Loader — fits in 40 KB SRAM)
  → ARM Trusted Firmware BL31 (EL3, sets up secure monitor)
  → U-Boot proper (EL2, loads kernel)
  → Linux kernel
```

## Build ARM Trusted Firmware

```bash
cd ~/embedded-linux-neo/bootloader
git clone --depth=1 https://git.trustedfirmware.org/TF-A/trusted-firmware-a.git
cd trusted-firmware-a
make PLAT=sun50i_a64 DEBUG=0 bl31
# Output: build/sun50i_a64/release/bl31.bin
export BL31=$(pwd)/build/sun50i_a64/release/bl31.bin
```

## Build U-Boot

```bash
cd ~/embedded-linux-neo/bootloader
git clone --depth=1 https://source.denx.de/u-boot/u-boot.git
cd u-boot

# Install dependencies if needed
sudo apt-get install swig python3-dev python3-setuptools python-is-python3

make ARCH=arm CROSS_COMPILE=aarch64-linux-gnu- nanopi_neo_plus2_defconfig
make ARCH=arm CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)
# Output: u-boot-sunxi-with-spl.bin
```

## Flash to SD Card

The H5 BootROM scans for a valid boot image at byte offset **8192 (8 KB)** on the SD card. Flash there with `dd`:

```bash
# seek=8 means skip 8 × 1024-byte blocks = 8192 bytes
sudo dd if=u-boot-sunxi-with-spl.bin of=/dev/sdb bs=1024 seek=8 conv=fsync
```

> **Critical:** Always partition the SD card with `parted` BEFORE flashing U-Boot SPL. Running `parted mklabel` after flashing destroys the SPL at offset 8192.

## Verify via Serial Console

Connect minicom and power on. Expected output:

```
U-Boot SPL 2024.x (...)
DRAM: 512 MiB
Trying to boot from MMC1
...
U-Boot 2024.x (...)
DRAM:  512 MiB
=> 
```

The `=>` prompt confirms U-Boot is running. Type `help` to see available commands.

## Notes

- The board physically has 512 MB RAM despite the spec sheet advertising 1 GB. The PHY training registers confirm single-rank silicon.
- `Ctrl+C` at the U-Boot prompt interrupts running commands. `reset` reboots the board.
