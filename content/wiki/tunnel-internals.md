# Tunnel technical reference

This page describes how the archelinux tunnel works, what it protects against and where it stops. To set it up, use the [tunnel setup guide](tunnel.html).

The tunnel is made of two packages. `arche-tunnel` holds one Python program, systemd units, and configuration for systemd-networkd, systemd-resolved, systemd-timesyncd and iwd. `xray` is Xray-core built from the upstream source with one small patch. The sources are in [`pkgs/arche-tunnel`](https://github.com/archelinux/archelinux/tree/main/pkgs/arche-tunnel) and [`pkgs/xray`](https://github.com/archelinux/archelinux/tree/main/pkgs/xray).

The examples use the server `203.0.113.10:443`, the mark `0x5ac31e07`, the priority `5ac3:1e00`, and the user IDs 968 (`xray`) and 976 (`systemd-network`). All of these differ between computers.

## The path of a packet

1. A program opens a connection. Routing rules send it to the TUN interface `xray0`.
2. Xray reads the packet from `xray0` and sends its contents to the server, inside a VLESS connection with REALITY over TCP.
3. Xray's own connection uses the normal routing table, and leaves through the cable or Wi-Fi.
4. Two filters check what leaves. The first one works on IP packets. The second one works on every frame that a network interface is about to send.

Xray's configuration has one VLESS outbound and one that discards. It has no `freedom` outbound, the kind that connects directly, so no rule in it can send traffic around the server.

## Boot order

| Step | What happens |
| --- | --- |
| `arche-kill-switch.service` | Runs after the local file systems are mounted and before any network service. Checks the stored settings, writes the rules again and loads them. |
| `systemd-networkd.service`, `iwd.service`, `systemd-resolved.service`, `systemd-timesyncd.service` | Each requires the kill switch unit and checks for itself that the rules are loaded. |
| `arche-tunnel.service` | Starts Xray as the user `xray`, after the kill switch and networkd. Xray is restarted every two seconds until `xray0` exists. |

The order comes from these lines in `arche-kill-switch.service`:

```ini
DefaultDependencies=no
Wants=network-pre.target
Before=network-pre.target sysinit.target systemd-networkd.service iwd.service systemd-resolved.service systemd-timesyncd.service
After=local-fs.target
```

The unit has no condition. systemd counts a unit that was skipped by a condition as started, and the network would then come up without rules. Without a configured tunnel the unit runs, loads nothing and changes nothing. It has no stop command either, so stopping it doesn't remove the rules.

The four network services get this drop-in, `arche-kill-switch.conf`:

```ini
[Unit]
Requires=arche-kill-switch.service
After=arche-kill-switch.service

[Service]
ExecStartPre=+/usr/bin/arche-tunnel guard
```

`guard` covers the cases that the dependency can't see, such as a masked kill switch unit or rules that were deleted. It stops the service from starting when a tunnel is configured but the rules are not loaded.

A tunnel counts as configured when any of its files exists: the settings, the rules or one of the links described under "Files and permissions". A half-removed configuration therefore blocks the network.

## The kill switch

The rules are nftables tables named `arche_tunnel` in four families. `nft -f` loads the file as one transaction. The old rules are replaced in one step, and a file with an error changes nothing.

| Table | Job |
| --- | --- |
| `inet` | First filter: IP packets to, from and through this computer |
| `bridge` | Frames that pass between the ports of a bridge |
| `arp` | Puts the mark on this computer's own ARP packets |
| `netdev` | Second filter: every frame that any interface is about to send |

The `inet` and `netdev` filters drop everything that no rule allows. In the `inet` output chain, the last rule rejects instead, so that programs get an error at once.

### First filter: IP packets

Incoming traffic:

```text
iifname "lo" accept
ct state invalid drop
ct state established,related accept
meta nfproto ipv4 udp sport 67 udp dport 68 accept
```

Only loopback, replies to connections that this computer opened, and DHCP answers come in. Other requests from the local network get no answer, not even a ping. The same holds for containers and virtual machines that try to reach a service on this computer. ARP doesn't pass this filter and is described below.

Outgoing traffic:

```text
oifname "lo" accept
oifname "xray0" meta skuid 968 drop
oifname "xray0" ip daddr 203.0.113.10 tcp dport 443 ct mark 0x5ac31e07 drop
oifname "xray0" accept
ip saddr 198.18.0.0/30 drop
meta skuid 968 ip daddr 203.0.113.10 tcp dport 443 ct mark set 0x5ac31e07 meta mark set 0x5ac31e07 meta priority set 5ac3:1e00 accept
ip daddr 203.0.113.10 tcp dport 443 ct mark 0x5ac31e07 ct state established ct direction original meta mark set 0x5ac31e07 meta priority set 5ac3:1e00 accept
meta nfproto ipv4 meta skuid 976 udp sport 68 udp dport 67 accept
reject with icmpx admin-prohibited
```

Line by line:

- Loopback is free.
- Xray's own connections never go into `xray0`. They would loop.
- Everything else may go into `xray0`.
- The tunnel's own address never appears on another interface.
- The user `xray` may connect to the one configured address and port. The rule marks the connection and the packet.
- The kernel can still send packets for such a connection after Xray has closed it. Those have no user any more, so they are recognized by the mark on the connection.
- systemd-networkd may renew its DHCP lease.
- Everything else is refused, for IPv4 and IPv6.

Forwarded traffic, from containers and virtual machines:

```text
meta mark & 0x20000000 == 0x20000000 drop
ct state invalid drop
meta iifkind { "bridge", "veth", "tun" } oifname "xray0" accept
iifname "xray0" ct state established,related accept
```

Only virtual interfaces may forward, and only into the tunnel. Another computer on the local network can't use this one as a router into the tunnel. The first line handles a bridge that has a physical interface in it, described under "Bridges, containers and virtual machines".

An `accept` in another nftables table, such as Docker's, doesn't cancel a drop in these tables.

### Second filter: every frame

Some frames never pass the first filter. Examples are frames from packet sockets, and from macvlan, ipvlan and macvtap interfaces. The second filter runs at the egress hook of all interfaces, including ones that are added later:

```text
type filter hook egress devices = { "*" } priority filter; policy drop;
oifname "lo" accept
ether type 0x888e meta oifkind { "bridge", "veth", "tun", "macvlan", ... } drop
meta oifkind { "bridge", "veth", "tun", "macvlan", ... } accept
meta skuid 0 ether type 0x888e accept
meta mark 0x5ac31e07 meta priority 5ac3:1e00 ether type arp accept
meta mark 0x5ac31e07 meta priority 5ac3:1e00 ip daddr 203.0.113.10 tcp dport 443 accept
meta skuid 976 udp sport 68 udp dport 67 accept
```

The list of virtual kinds is shortened here. The full list is `bridge`, `veth`, `tun`, `macvlan`, `macvtap`, `ipvlan`, `ipvtap`, `vlan`, `dummy`, `bond`, `team`, `wireguard`, `vxlan`, `geneve`, `vrf` and `ifb`. Frames on those interfaces pass here, because they reach the network only through a physical interface, where they are checked again. An interface of any other kind is treated as physical.

A physical interface can send only four things:

- Wi-Fi authentication frames (EAPOL, `0x888e`) from root. iwd runs as root. The user is checked only in the computer's own network namespace, so containers with their own network don't match.
- ARP from this computer's own network stack.
- Xray's connection to the server.
- DHCP from systemd-networkd. Its first requests use a packet socket and skip the first filter.

### The secret mark and priority

The second filter needs to know that the first one approved a packet. The first filter therefore sets a mark and a priority, and the second one checks them.

A container with `CAP_NET_RAW`, which Docker gives by default, can set any mark it likes on what it sends through a macvlan or ipvlan interface. So the values are secret. They are random and new each time the kill switch unit runs, which is at every boot and at every `arche-tunnel set`. They exist only in the rules, which only root can read.

The mark has 32 bits. That alone could be found by trying within hours, because a refused frame returns an error. The priority adds about 27 bits.

## Routing and the TUN interface

systemd-networkd creates `xray0` from a `.netdev` file. It is a persistent TUN interface that belongs to the user `xray`:

```ini
[NetDev]
Name=xray0
Kind=tun
MTUBytes=1500

[Tun]
User=xray
Group=xray
```

It has the address `198.18.0.1/30`. The default route through it is in its own routing table, 7353. Four rules choose the table, in the order of their priority:

- **7350:** User `xray` uses the table `main`. Xray reaches the server through the physical interface.
- **7351:** User `xray`: unreachable. Without a network, Xray's connections fail. They don't fall into the tunnel.
- **7352:** Everyone uses `main`, but not its default route. Networks that are directly connected, such as container bridges.
- **7353:** Everyone uses table 7353. The rest goes into the tunnel.

Rule 7352 also matches addresses on the local network. The kill switch blocks those, so there is no exception for the local network.

The interface, its address and the routes stay when Xray stops. The interface then has no carrier, and the kernel drops what is sent to it.

`xray0` is the only interface that `network-online.target` waits for while the tunnel is on. Services that wait for this target, such as Docker, start when Xray is attached. Reaching the target doesn't mean that the server answers.

## Xray

### The configuration

`/etc/xray/arche.json` is written by `arche-tunnel`. It is the only file that Xray loads. The parts that don't depend on the server are:

```json
"log": { "loglevel": "none", "access": "none", "error": "none", "dnsLog": false },
"inbounds": [
  { "tag": "tun", "protocol": "tun", "settings": { "name": "xray0", "mtu": 1500 } }
]
```

The routing rules send everything from `xray0` to the server, and discard anything else. Xray doesn't look at site names for routing. It logs nothing, and the unit sends its output to `/dev/null`, because an error could name the server.

Two effects are visible to programs:

- **UDP port 443 is dropped.** The `xtls-rprx-vision` flow doesn't carry it, and the program gets no error. HTTP/3 therefore times out, and browsers use HTTP/2 instead.
- **Ping is answered locally.** Xray answers echo requests itself and doesn't send them to the server. A successful ping shows nothing about the server or the destination.

### The patch and the missing capabilities

Upstream Xray always sets the MTU of the TUN interface and brings it up. Both need the `CAP_NET_ADMIN` capability. A program with that capability could also change routes and remove the kill switch.

The patch `tun-persistent.patch` skips each step when it is already done:

```go
if tunLink.Attrs().MTU != MTU {
```

```go
if t.tunLink.Attrs().Flags&net.FlagUp == 0 {
```

systemd-networkd does that work in advance, so Xray only attaches to the interface it owns. `arche-tunnel` depends on the exact patched build of `xray`.

`arche-tunnel.service` contains:

```ini
User=xray
Group=xray
ExecStart=/usr/bin/xray run -c /etc/xray/arche.json
Restart=always
RestartSec=2
StandardOutput=null
StandardError=null
CapabilityBoundingSet=
NoNewPrivileges=yes
DevicePolicy=closed
DeviceAllow=/dev/net/tun rw
ProtectSystem=strict
```

The unit has further limits on system calls, namespaces, kernel settings and memory.

## DNS

systemd-resolved gets this configuration:

```ini
[Resolve]
DNS=1.1.1.1#cloudflare-dns.com 9.9.9.9#dns.quad9.net
DNSOverTLS=yes
Domains=~.
FallbackDNS=
LLMNR=no
MulticastDNS=no
```

All lookups through the system resolver use DNS over TLS to Cloudflare or Quad9, inside the tunnel. There is no fallback to plain DNS. DNS servers from DHCP are ignored. The resolvers see the lookups coming from your server's address.

A program or container with its own DNS settings doesn't use this resolver. Its lookups still go through the tunnel. If it uses plain DNS, the server can read them, and so can networks between the server and the DNS server.

## Time

systemd-timesyncd uses `162.159.200.1` and `162.159.200.123`, the addresses of `time.cloudflare.com`, through the tunnel. They are IP addresses, because a lookup needs DNS over TLS, and that needs a roughly correct clock.

The REALITY client connects with a wrong clock as long as the server has no `maxTimeDiff` limit. If it has one, a clock outside the limit stops the tunnel, and then the time can't be set through it.

## What the local network sees

### DHCP

The network files for Ethernet and Wi-Fi contain:

```ini
[DHCPv4]
Anonymize=yes
ClientIdentifier=mac
SendHostname=no
UseDNS=no
UseNTP=no
```

`Anonymize=yes` is the RFC 7844 anonymity profile. Requests have no host name, no vendor name and no ID made from the machine ID. The client ID is the MAC address, which is random. The address, the gateway and other routes from DHCP are used. DNS servers, domains, time servers, host name, time zone and captive portal address are ignored. If a DHCP server sends extra routes, traffic that follows them is blocked. It doesn't go out.

The files are named `00-arche-tunnel-ether.network` and `00-arche-tunnel-wlan.network`. Their names put them before other files in `/etc/systemd/network`, so your own settings for these interfaces, such as static addresses, have no effect.

### MAC addresses

**Ethernet.** `00-arche-tunnel-ether.link` sets `MACAddressPolicy=random`. The address changes each time the interface appears, normally once per boot. When you turn the tunnel on in a running system, `arche-tunnel set` gives every Ethernet interface a new random address, also if it already had one that you or another program set. `arche-tunnel off` gives the factory address back. An address used without the tunnel is therefore never used with it, and the other way round. If an interface doesn't accept a new address, it stays off while the tunnel is on.

**Wi-Fi.** iwd runs with its own configuration, and `/etc/iwd/main.conf` is not read:

```ini
[General]
EnableNetworkConfiguration=false
AddressRandomization=once
AddressRandomizationRange=full

[Network]
EnableIPv6=false
NameResolvingService=none
```

iwd picks a new, fully random address each time it starts. iwd also has a mode with one fixed address per network. It isn't used, because the network could then recognize every visit.

Within one boot, every network sees the same address.

### ARP

By default, Linux answers ARP for all of its addresses on every interface. The local network could then ask for the tunnel's address or a container bridge, and learn what runs here. These settings limit answers to the interface's own address and to computers in the same subnet:

```ini
net.ipv4.conf.all.arp_ignore = 2
net.ipv4.conf.default.arp_ignore = 2
net.ipv4.conf.all.arp_announce = 2
net.ipv4.conf.default.arp_announce = 2
```

### IPv6, LLMNR and multicast DNS

IPv6 is off on every interface except loopback, through `net.ipv6.conf.all.disable_ipv6` and `net.ipv6.conf.default.disable_ipv6`. The network files also turn off link-local addresses and router advertisements. The kill switch has no rule that lets IPv6 out.

LLMNR and multicast DNS are off in systemd-resolved and on each interface. They would announce the host name to the local network.

### Wi-Fi frames below nftables

Scanning and joining a Wi-Fi network is done by iwd, the driver and the hardware. These management frames don't pass nftables. They carry the random MAC address and the capabilities of the hardware. Saved hidden networks are searched for by name.

The WPA handshake can go either way. With most drivers, iwd sends it through the kernel's Wi-Fi interface, past nftables. Otherwise it uses a packet socket, and the EAPOL rule lets it out.

## Bridges, containers and virtual machines

| Setup | Result |
| --- | --- |
| Bridge or veth pair, such as Docker's default network | Internet through the tunnel only |
| Two containers on the same bridge | They can reach each other, if the port names start with `veth`, `vnet` or `tap` |
| Containers on different bridges | Blocked |
| This computer to the address of a container or virtual machine | Blocked |
| This computer to a published Docker port, through its own address on the local network | Works |
| This computer to a published Docker port, through `localhost` | Fails |
| The local network to a published Docker port | Blocked |
| Container or virtual machine to a service on this computer | Blocked |
| macvlan, ipvlan, macvtap | No connection to the network. The second filter drops the frames |
| Device passed through to a virtual machine (PCI passthrough) | Not covered. The device is outside this computer's control |

A published Docker port works through this computer's own address because Docker's NAT rule changes the destination after the kernel has chosen loopback as the way out, and the first filter lets loopback pass. By default, connections to `localhost` go to a Docker helper program instead. It connects to the container's address directly, which is blocked.

Blocking services on this computer includes DHCP and DNS on a bridge:

- **Docker** is not affected. Its name service for networks that you create answers inside the container.
- **Podman** runs the name service for networks that you create on this computer, so names don't resolve there. `podman network create --disable-dns` avoids it. The default network doesn't use it.
- **libvirt** runs DHCP and DNS for its default network on this computer. Virtual machines need an address, a gateway and an external DNS server set by hand.

A bridge can also contain a physical interface. Frames that would pass between such a port and the others are dropped. A neighbor on the local network could still use the bridge as a router. The `bridge` table therefore marks everything that comes from a port that isn't `veth` or `tun`, and the first filter doesn't forward what has this mark:

```text
meta iifkind { "veth", "tun" } return
meta mark set meta mark or 0x20000000
```

### Limits for Docker and containerd

An AF_XDP socket sends frames below every nftables hook, so neither filter sees them. With `--network host`, the `CAP_NET_RAW` capability that Docker gives by default is enough to use one. The services `docker` and `containerd` therefore get this drop-in, and containers inherit it:

```ini
[Service]
RestrictAddressFamilies=~AF_XDP
SystemCallArchitectures=native
SystemCallFilter=~io_uring_setup
SystemCallErrorNumber=EPERM
```

The last three lines close ways around the first one, through 32-bit system calls and io_uring. As a result, 32-bit programs don't run in these containers.

The limits cover only containers that these two services start:

- A container that was already running, or a `dockerd` started by hand, doesn't have them. `arche-tunnel status` warns about that.
- Podman as root with `--network host --cap-add NET_RAW`, and `systemd-nspawn` without a private network, are not covered, and `status` doesn't warn about them.
- With `--privileged` or `CAP_NET_ADMIN` on the host's network, a container can remove the kill switch.
- Root in a container on the host's network can act as the users that the rules let through. It can send its own DHCP requests, Wi-Fi authentication frames and connections to the server.

## Other network programs

Other network managers, DHCP clients and programs that log in to a network get a drop-in with one condition. They are NetworkManager, connman, netctl, ifplugd, PPP, dhcpcd, dhclient, wpa_supplicant and `ead`, which is part of iwd and logs in to wired networks. Templates such as `dhcpcd@` and `wpa_supplicant-wired@` are covered too:

```ini
[Unit]
ConditionPathExists=!/etc/arche-tunnel
```

They don't start while the tunnel is on. Some desktops install NetworkManager as a dependency. It would take over the interfaces with its own settings. Wired networks that need a login (802.1X) and PPP connections therefore don't work.

The services that wait for NetworkManager, connman or netctl to be online get the same condition. Otherwise Docker and others could wait for a program that never starts. `arche-tunnel status` warns when one of the managers runs anyway.

`nftables.service` gets a drop-in too. While a tunnel is configured, it loads `/etc/nftables.conf` and the kill switch in one transaction. A `flush ruleset` line in that file is therefore safe. Running `nft -f /etc/nftables.conf` by hand is not: it removes the kill switch, until you run `systemctl restart arche-kill-switch`.

## Commands

| Command | What it does |
| --- | --- |
| `arche-tunnel set [FILE]` | Turns the tunnel on from a link, or changes the server. Reads a file, standard input (`-`) or a hidden prompt |
| `arche-tunnel check [FILE]` | Tests a link and changes nothing |
| `arche-tunnel status` | Shows the state of the kill switch, Xray and IPv6, missing files and warnings |
| `arche-tunnel test [--wait SECONDS]` | Looks up `archlinux.org` and connects to it on port 443. Goes out directly if the tunnel is off |
| `arche-tunnel off` | Removes the settings and the kill switch, and goes back to normal networking |
| `arche-tunnel apply [--boot]` | Writes the rules again. Used at boot and by pacman |

`set --offline` and `off --offline` only change files. The installer uses the first one inside the new system. `off --offline` refuses to run on a computer whose tunnel is active. `set`, `status`, `off` and `apply` need root.

`status` ends with one of these exit codes:

- **0:** The kill switch is active and Xray is attached. The server may still be unreachable.
- **1:** The kill switch is active, but Xray is not attached. Nothing gets through.
- **2:** Everything is blocked, the kill switch is not active, or files are missing.
- **3:** No tunnel is configured.

`status` sends nothing. It shows `Xray is running` when the service is active and attached to `xray0`. On a kernel without IPv6, the IPv6 line reads `not in this kernel`.

## Turning it on in a running system

`arche-tunnel set` works in this order:

1. It checks the link. An invalid link changes nothing.
2. It has the kernel check the new rules, then writes the settings.
3. It loads the rules without DHCP, ARP and Wi-Fi authentication. From here on, only Xray could reach the server, and nothing else goes out.
4. It applies the kernel settings and stops the network services and their sockets, including NetworkManager and similar programs.
5. It takes the physical interfaces down, removes their addresses and gives Ethernet a random MAC address.
6. It restarts Docker and containerd if they are running, so that they get their limits.
7. It loads the complete kill switch, then starts the network services and Xray.

systemd-networkd and systemd-resolved always start. Wi-Fi and time sync start if they were running or are enabled, so `set` also repairs a computer whose boot was blocked.

`set` can fail before the rules of step 3 are loaded, for example when the kernel refuses them. A kill switch that was already active stays active. If there was none, nothing protects the connection, and the message ends with `The tunnel is NOT on. Traffic goes out directly.` If a network service doesn't start in step 7, the kill switch stays active, and `set` names the service and fails.

Programs ask systemd-networkd and systemd-resolved for information all the time, which starts them again through their sockets or D-Bus. `set` and `off` therefore stop the sockets as well, and hold a lock that keeps the kill switch unit from running halfway through. The list of stopped units is in `/run/arche-tunnel.stopped` until all of them run again, so a second run after an interruption or a failed start also starts them.

## When something fails

| Failure | Result |
| --- | --- |
| Xray stops or crashes | Nothing gets through. systemd starts it again after two seconds |
| The server can't be reached | Nothing gets through |
| A network service doesn't start after `set` | The kill switch is active, so nothing gets around the tunnel. `set` names the service and fails |
| The stored settings are damaged | Rules that block everything except loopback and virtual interfaces are loaded. The unit fails and the network services don't start. The log names the damaged field, not its value |
| The rules file is missing | It is made again from the settings at boot |
| The disk is full at boot | The rules on the disk are loaded with the mark they have |
| The kill switch unit is masked, or the kernel refuses the rules | No rules are loaded. The four network services don't start, so the network stays down. Another program run by root could still bring it up |
| `arche-tunnel set` is interrupted | Once the block from step 3 is loaded, nothing gets around the tunnel, also after an update. Run `set` or `off` again, or restart the computer: it then starts with the tunnel on. Before step 3, traffic goes out as it did before. Check `status` |
| `arche-tunnel off` is interrupted | In steps 1 to 4, everything stays blocked, also after a restart. In step 5, traffic can go out directly. Check `status` and run it again |

## Upgrade and removal

After an update of `arche-tunnel` or `xray`, a pacman hook runs `arche-tunnel apply`. It writes the rules and the Xray settings for the new version, and loads the rules if the kill switch is active. The mark stays the same, so open connections continue unless Xray itself has to restart.

If Xray still runs from the file that the update replaced, or if its settings file changed, the hook restarts it. The kill switch and `xray0` stay in place while it restarts, so nothing goes around the tunnel.

Two things keep the old settings until you restart the computer:

- Docker, containerd and their containers. They keep the old limits. The hook prints a reminder.
- The running network services, if their files changed.

A second hook stops pacman from removing `arche-tunnel` or `xray` while the tunnel is on. Without it, the network would be configured for a tunnel that is gone, and the kill switch would not load at the next boot. Run `arche-tunnel off` first.

## Turning it off

`arche-tunnel off` works in this order:

1. It loads rules that block everything, including DHCP.
2. It deletes the settings and the links. The rules file stays until step 5 and blocks everything. Until then, the computer counts as configured.
3. It stops Xray, the network services and their sockets, deletes `xray0` and closes open connections.
4. It takes the interfaces down and gives them their factory MAC addresses. Connections from the tunnel session, and its MAC address, don't appear together with the host name.
5. It deletes the rules file and the rules, turns IPv6 on again and starts the network services that are enabled or were running.

If an interface can't change its MAC address back, the network services stay off until you restart the computer. If a service doesn't start in step 5, `off` names it and ends with exit code 1. The tunnel and the kill switch are gone then, so traffic goes out directly when the network works. The limits for Docker and containerd last until those services restart.

## Files and permissions

| Path | Contents | Access |
| --- | --- | --- |
| `/etc/xray/arche.json` | Server address, user ID, REALITY settings | `0640`, root and the group `xray`. The directory is `0750` |
| `/etc/arche-tunnel/kill-switch.nft` | The rules, with the secret mark and the server address | `0600`, root. The directory is `0700` |
| `/etc/systemd/network/00-arche-tunnel-*` | Links to the network files | Exist only while the tunnel is on |
| `/etc/systemd/resolved.conf.d/arche-tunnel.conf`, `/etc/systemd/timesyncd.conf.d/arche-tunnel.conf`, `/etc/sysctl.d/99-arche-tunnel.conf` | Links to the DNS, time and kernel settings | Exist only while the tunnel is on |
| `/etc/systemd/system/*.service.d/arche-tunnel.conf` | Links to the drop-ins for iwd, Docker, containerd and other network programs | Exist only while the tunnel is on |
| `/run/arche-tunnel.lock`, `/run/arche-tunnel.stopped` | The lock, and the list of units to start again | `0600`, root. Gone after a restart |
| `/usr/lib/arche-tunnel/` | The packaged files that the links point to | Part of the package |

The link itself is not saved, and neither is the name after `#`. The settings in `arche.json` are enough to use the server, so the file needs the same care as the link.

The link is never accepted as a command argument, because every user can see those. The installer keeps it in memory and passes it on through standard input. It is not in the saved installer configuration or the installation log.

## Threat model

The tunnel is meant to protect against:

- a local network or internet provider that records destinations and lookups
- one that uses the factory MAC address, the host name or other DHCP details to recognize the computer
- other computers on the local network that probe this one or try to use it as a router
- traffic that leaves directly when the tunnel fails, at boot or during an update
- programs without special rights, and containers with Docker's default rights, that send traffic directly

It does not protect against:

- **The server.** Whoever controls or watches it sees your address and all destinations.
- **Traffic analysis.** The network sees one server, the times and the amount of traffic. Someone who can watch both your connection and the server, or the sites behind it, can compare them.
- **Detection and blocking.** REALITY imitates a connection to the cover site. An observer can still suspect the server or block its address.
- **Root.** A program that runs as root can remove the kill switch or send frames around it. Whoever may use Docker can become root.
- **Local programs that report on you.** A program without special rights can't read the secret files. It can read the server's address from the list of open connections, and the local network and MAC address, and send them to someone through the tunnel.
- **Applications.** Browsers, accounts and documents can identify you through any tunnel.
- **Firmware and remote management.** They can use the network before or beside Linux.
- **Someone with your disk.** The files above show the server. After `off`, old copies can remain on SSDs, in file system journals and in Btrfs snapshots.

`arche-tunnel status` checks the rules, the files, the services it knows and the Docker limits. It can't find every way in which root could have changed the system.

## The leak test

The test is `tests/qemu/tunnel-leak.py` in the [source repository](https://github.com/archelinux/archelinux/tree/main/tests/qemu). It starts a virtual machine with an installed system and a real Xray server on the host. It records every frame that the virtual network card sends and receives, from the moment the machine is switched on.

It covers:

- normal use: lookups, connections, ping, IPv6, and packet sockets as root
- a stopped and a killed Xray, and restarts of the network
- restarts of `nftables.service` with `flush ruleset`, while traffic tries to leave
- a neighbor that sends ARP, ping, TCP, UDP, multicast and IPv6 router messages, and tries to use the computer as a router
- containers on a bridge, a bridge with the physical interface in it, macvlan, ipvlan and macvtap, with forged frames
- Docker and Podman containers on the host's network that try AF_XDP, 32-bit system calls and io_uring
- Wi-Fi with simulated radios (`mac80211_hwsim`), recorded at the simulated access point
- turning the tunnel on and off while programs keep asking systemd-networkd for its state, changing the server, and an `off` that is interrupted
- an upgrade of `arche-tunnel`, and a refused removal of both packages
- replacing the `xray` program as an upgrade does, while programs try to send traffic
- boots without the rules file, with a masked kill switch, with damaged settings and after an interrupted `off`
- a server on the same network, and one behind the default gateway

The test fails if the machine sends anything except these:

- ARP for its own address
- DHCP with only the options of the anonymity profile
- connections to the server that begin as REALITY connections do

It also fails if the host name, the machine ID or the factory MAC address appears, if the MAC address or the mark stays the same between boots, if an address appears both with and without the tunnel anywhere in the test, or if a boot with a broken kill switch sends a single frame. For Wi-Fi, the handshake is allowed as well, and the recording has no scanning or joining frames.

One part checks only that the commands work, and doesn't record frames. It interrupts `set` and `off` while the network services and their sockets are stopped, and runs them again. It also turns the tunnel on and off eight times while programs look up names and ask for the state of the network. The network, its sockets and the tunnel must work again each time.

As a control, the same attempts run with the tunnel off. They must get out and be reported as leaks. That shows that the test can see them.

The test has limits. It uses one virtual machine with a minimal system. It doesn't test the live USB, the installer, the desktops, browsers or the firmware. It checks what leaves the machine, not whether an observer can recognize the traffic to the server. The result is valid only for the versions that were tested.
