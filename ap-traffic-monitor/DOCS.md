# AP Traffic Monitor

See the [repository README](../README.md) for installation and pairing with Hassio Access Point and Pi-hole.

## Start order

1. Hassio Access Point  
2. Mosquitto (if not already running)  
3. AP Traffic Monitor  

## WAN vs LAN

Traffic is classified using `ap_subnet_cidr`:

- **WAN upload:** client IP → Internet  
- **WAN download:** Internet → client IP  
- **LAN:** both ends inside the AP subnet (e.g. Matter / mDNS between clients)  

DNS (UDP/TCP 53) is not published as HA sensors; use Pi-hole for domain logs.
