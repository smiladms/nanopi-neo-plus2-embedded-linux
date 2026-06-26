# Day 10 — Embedded HTTP Server

## Goal

Run BusyBox httpd on the board and control it from a browser on the Windows PC. Implement a CGI script that returns live board status.

## Document Root

Create the web directory on the NFS rootfs (visible on the board immediately):

```bash
mkdir -p /srv/nfs/rootfs/www/cgi-bin
```

## Static Page

See `rootfs/www/index.html` in this repository.

## CGI Status Script

See `rootfs/www/cgi-bin/status.cgi` in this repository.

The script outputs:
- HTTP header (`Content-type: text/html`)
- Hostname, kernel version, uptime
- CPU model (from `/sys/firmware/devicetree/base/model` — AArch64 lacks the `Hardware:` field in `/proc/cpuinfo`)
- Core count, memory usage, load average
- IP address, root filesystem info

```bash
chmod +x /srv/nfs/rootfs/www/cgi-bin/status.cgi
```

## Start httpd Manually

```sh
# On the board
httpd -h /www -p 80
```

Access from Windows browser: `http://192.168.10.20/`

## Auto-start via Init Script

See `rootfs/etc/init.d/S50httpd` in this repository.

The `&` at the end of the `httpd` command is critical — without it, the init process blocks waiting for httpd to exit, and the boot sequence hangs.

## Service Auto-Discovery in rcS

`rcS` uses a loop to auto-execute all `S??*` scripts in `/etc/init.d/`:

```sh
for script in /etc/init.d/S??*; do
    [ -x "$script" ] && "$script" start
done
```

New services are picked up automatically — no need to edit `rcS`.

## Notes

- **Browser cache:** First access from a new browser session may return a cached blank page. Use incognito/private mode to bypass cache.
- **AArch64 CPU info:** `/proc/cpuinfo` on AArch64 does not have a `Hardware:` field (unlike ARM32). Use `/sys/firmware/devicetree/base/model` instead.
- **NFS `/proc/mounts` quirk:** Under NFS boot, `/proc/mounts` has two entries for `/`. Use awk's `LAST` accumulation pattern when parsing root filesystem info.
