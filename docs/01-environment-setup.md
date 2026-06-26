# Day 1 — Environment Setup

## Goal

Wipe both the SD card and eMMC clean, install the cross-compiler, and verify the serial console works with a blank board.

## Host Environment

- Ubuntu host at `192.168.10.13`, accessed via SSH from Windows at `192.168.10.12`
- USB-to-TTL serial adapter at `/dev/ttyUSB0`, 3.3V logic level
- minicom for serial console

## Steps

### 1. Wipe the eMMC

The board had a previous FriendlyElec image on eMMC. To wipe it, boot from the existing SD card image first (needed to get a shell), then zero the eMMC from within:

```bash
# On the board (booted from old SD card image)
dd if=/dev/zero of=/dev/mmcblk1
# Board will kernel panic mid-wipe — that's expected. Power off.
```

### 2. Wipe the SD card (from Ubuntu host)

```bash
# Unmount all partitions first
sudo umount /dev/sdb1 /dev/sdb2 /dev/sdb3

# Zero the first 800 MB (partition table + old boot data)
sudo dd if=/dev/zero of=/dev/sdb bs=4M count=200
```

### 3. Install the cross-compiler

```bash
sudo apt-get install gcc-aarch64-linux-gnu
aarch64-linux-gnu-gcc --version
# Expected: aarch64-linux-gnu-gcc 13.3.0
```

### 4. Configure minicom

```bash
sudo minicom -s
# Set: /dev/ttyUSB0, 115200 baud, 8N1, no hardware flow control
```

### 5. Verify blank board behavior

Power on with no SD card → no UART output. The H5 BootROM enters FEL (USB recovery) mode silently when no valid boot image is found. The minicom banner you see is minicom itself starting — not the board.

## Project Directory Structure

```bash
mkdir -p ~/embedded-linux-neo/{toolchain,bootloader,kernel,rootfs,images,modules}
```

## Network Setup

The Ubuntu host requires `eno1` to be configured before SSH is reachable. A `setup_network.sh` script handles this. See [scripts/setup_network.sh](../scripts/setup_network.sh).
