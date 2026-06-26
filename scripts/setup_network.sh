#!/bin/bash
# setup_network.sh — Configure Ubuntu host eno1 interface
# Run this before SSH-ing to the Ubuntu host from Windows.
# Required because eno1 may not be up after boot without DHCP.

IFACE=eno1
HOST_IP=192.168.10.13
PREFIX=24

echo "Bringing up $IFACE with $HOST_IP/$PREFIX ..."

sudo ip link set $IFACE up
sudo ip addr flush dev $IFACE
sudo ip addr add $HOST_IP/$PREFIX dev $IFACE

echo "Done. Host reachable at $HOST_IP"
echo "Board expected at 192.168.10.20"
