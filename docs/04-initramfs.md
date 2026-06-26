# Day 4 — Minimal Initramfs

## Goal

Build a minimal userspace init binary using raw AArch64 syscalls (no glibc), package it as an initramfs CPIO archive, and boot it under U-Boot.

## Why Raw Syscalls?

glibc startup code (`crt1.o`, `crti.o`) contains architecture-specific instructions that can cause `SIGILL` on certain hardware. For a minimal init that runs before any library infrastructure, raw syscalls via `svc #0` (AArch64 convention) are simpler and dependency-free.

On AArch64: syscall number goes in `x8`, arguments in `x0–x5`, invoke with `svc #0`.

## init.c

```c
// Minimal init using raw AArch64 syscalls
// No glibc — compiled with -nostdlib -nostartfiles -static

static void write_str(const char *s) {
    int len = 0;
    while (s[len]) len++;
    // syscall write(1, s, len)
    register long x0 asm("x0") = 1;
    register long x1 asm("x1") = (long)s;
    register long x2 asm("x2") = len;
    register long x8 asm("x8") = 64; // __NR_write
    asm volatile("svc #0" : "+r"(x0) : "r"(x1),"r"(x2),"r"(x8) : "memory");
}

void _start(void) {
    write_str("Hello from init! NanoPi NEO Plus2 is alive.\n");
    // syscall pause() — keep PID 1 alive
    register long x8 asm("x8") = 34; // __NR_pause
    asm volatile("svc #0" ::"r"(x8):);
}
```

## Build

```bash
aarch64-linux-gnu-gcc -nostdlib -nostartfiles -static -o init init.c
```

## Package as CPIO Initramfs

```bash
mkdir -p initramfs_staging
cp init initramfs_staging/
cd initramfs_staging
find . | cpio -H newc -o | gzip > ../initramfs.cpio.gz
cd ..
```

## Copy to SD Card

```bash
sudo cp initramfs.cpio.gz /media/milad/BOOT/
```

## Boot Command

At U-Boot prompt:

```
fatload mmc 0:1 $kernel_addr_r Image
fatload mmc 0:1 $fdt_addr_r sun50i-h5-nanopi-neo-plus2.dtb
fatload mmc 0:1 0x43000000 initramfs.cpio.gz
setenv initrd_size ${filesize}
booti $kernel_addr_r 0x43000000:${initrd_size} $fdt_addr_r
```

## Expected Result

```
Run /init as init process
Hello from init! NanoPi NEO Plus2 is alive.
```

No panic. PID 1 is running. Both storage devices detected:
- `mmcblk0` — SD card (59.5 GiB)
- `mmcblk1` — eMMC (7.28 GiB)
