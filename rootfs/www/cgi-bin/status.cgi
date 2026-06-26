#!/bin/sh
echo "Content-type: text/html"
echo ""

cat << 'HTML'
<!DOCTYPE html>
<html>
<head>
  <title>Board Status</title>
  <meta http-equiv="refresh" content="5">
  <style>
    body { font-family: monospace; background: #1a1a2e; color: #e0e0e0; margin: 40px; }
    h1   { color: #00d4ff; }
    table { border-collapse: collapse; }
    td   { padding: 6px 16px 6px 0; border-bottom: 1px solid #333; }
    td:first-child { color: #888; min-width: 140px; }
    a    { color: #00d4ff; }
  </style>
</head>
<body>
  <h1>Board Status</h1>
  <table>
HTML

echo "    <tr><td>Hostname</td><td>$(hostname)</td></tr>"
echo "    <tr><td>Kernel</td><td>$(uname -r)</td></tr>"
echo "    <tr><td>Uptime</td><td>$(uptime)</td></tr>"

CPU_MODEL=$(cat /sys/firmware/devicetree/base/model 2>/dev/null || echo "Allwinner H5 Cortex-A53")
echo "    <tr><td>CPU model</td><td>${CPU_MODEL}</td></tr>"

echo "    <tr><td>Cores</td><td>$(grep -c '^processor' /proc/cpuinfo)</td></tr>"

MEM_TOTAL=$(awk '/MemTotal/  {print $2}' /proc/meminfo)
MEM_AVAIL=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
MEM_USED=$(( MEM_TOTAL - MEM_AVAIL ))
echo "    <tr><td>Memory</td><td>${MEM_USED} kB used / ${MEM_TOTAL} kB total</td></tr>"

echo "    <tr><td>Load avg</td><td>$(cut -d' ' -f1-3 /proc/loadavg)</td></tr>"
echo "    <tr><td>IP (eth0)</td><td>$(ip addr show eth0 | awk '/inet /{print $2}')</td></tr>"

ROOT_FS=$(awk '$2 == "/" {LAST=$1 " (" $3 ")"} END {print LAST}' /proc/mounts)
echo "    <tr><td>Root FS</td><td>${ROOT_FS}</td></tr>"

cat << 'HTML'
  </table>
  <p><small>Refreshes every 5 seconds</small></p>
  <p><a href="/">&#8592; Back</a></p>
</body>
</html>
HTML
