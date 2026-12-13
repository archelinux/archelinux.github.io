# Tunnel setup guide

The tunnel is an optional part of archelinux. It sends the internet traffic of your computer through one Xray server that you run yourself or trust. A kill switch blocks traffic that tries to go around it. If the tunnel stops working, your connections stop too. They don't fall back to the normal network.

Read this page before you turn the tunnel on, above all the next two sections. For the details of how it works, see the [tunnel technical reference](tunnel-internals.html).

## Who it is for

Use the tunnel if you don't want the local network, the internet provider or someone who watches them to see which sites and services you use. You need a server outside that network, and a link to it.

| Who | What they can see while the tunnel is on |
| --- | --- |
| The local network and the internet provider | One computer with a random hardware (MAC) address. Encrypted traffic to one address, your server. When you are connected, and how much you send and receive. |
| The server, and whoever runs or watches it | Your public IP address. The address and port of everything you connect to, often the name of the site too, and everything you send without encryption. |
| The sites you use | The server's address instead of yours. They still know you if you sign in, and they can recognize your browser. |

## What it does not hide

- **That you use a proxy.** REALITY makes the traffic look like a connection to another website, the cover site. An observer can still suspect it, record it or block it. In some places, using a tunnel can itself put you at risk. This page can't judge that for you.
- **Anything from the server.** Choose who runs it with care. If you run it yourself, the hosting company and its network can still watch it.
- **What happened before you turned it on.** See the setup sections below for what the network sees until then.
- **What the computer does before Linux starts.** The firmware can use the network cable on its own, for example to look for a network boot server. That shows the factory MAC address. Turn off network boot (PXE, HTTP boot) and the network stack in the firmware settings, before you start the USB as well.
- **Remote management hardware**, such as Intel AMT (vPro). It can use the network without the operating system. Turn it off in the firmware settings.
- **The kind of Wi-Fi device you have.** Joining a network shows a random MAC address, but also the capabilities of your Wi-Fi hardware. Don't save hidden networks: the computer calls out their names when it looks for them.
- **Bluetooth.** If it is on, it announces the device name to anyone nearby. The installer leaves it off when you set a tunnel. Turning on the tunnel later does not turn Bluetooth off.
- **Your browser.** WebRTC can show websites the local address of your computer. On a connection without a router, that can be your public IP address. Fonts, screen size and time zone can also identify a browser.
- **Your location, if an app asks for it.** Location services in GNOME, COSMIC and Budgie can send the names of nearby Wi-Fi networks to a location provider, through the tunnel. Turn them off in the desktop's settings.
- **The tunnel on your disk.** The installed packages, the server address and the system logs show that you use it. Full-disk encryption protects them only while the computer is off.
- **Anything you do in another system.** Another operating system on the same computer, the live USB, and a Btrfs snapshot from before you turned the tunnel on all start without it.

## What you need

### A link

You need one share link that starts with `vless://`. It looks like this, with your own values in place of the words in capitals:

```text
vless://YOUR_UUID@203.0.113.10:443?type=tcp&security=reality&encryption=none&flow=xtls-rprx-vision&sni=COVER_SITE&fp=chrome&pbk=YOUR_PUBLIC_KEY&sid=YOUR_SHORT_ID
```

Treat the link like a password. Anyone who has it can use your server.

| Part | What is accepted |
| --- | --- |
| Start | `vless://`, in lower case |
| User ID | A UUID, before the `@` |
| Server | An IPv4 address. Not a name, and not an IPv6 address |
| Port | A number from 1 to 65535 |
| `security` | `reality`, required |
| `flow` | `xtls-rprx-vision`, required |
| `sni` | The host name of the cover site, required |
| `pbk` | The server's REALITY public key, required |
| `type` | `tcp` or `raw`, or left out |
| `encryption` | `none`, or left out |
| `fp` | `chrome`, `firefox`, `safari`, `ios` or `edge`. If it is left out, `chrome` is used |
| `sid` | Up to 16 hexadecimal digits, an even number of them. It can be empty |
| `spx` | A path that starts with `/`. Optional |
| `pqv` | The server's ML-DSA-65 public key. Optional |

A name after `#` is ignored and not saved. Settings that some panels always add, such as `headerType=none`, are accepted when they change nothing. Every other setting is refused, because the link may mean something that this tunnel doesn't do.

Why other links are refused:

- **A server name instead of an address.** Looking the name up would send it to the local network's DNS server without encryption, so the network would learn the name.
- **An IPv6 address.** The tunnel turns IPv6 off on the network.
- **Plain TLS, WebSocket, gRPC, XHTTP, mKCP, VMess, Trojan and Shadowsocks.** Only one kind of connection is supported: VLESS over TCP with REALITY and Vision. With REALITY, the server answers strangers who test it as the cover site would. Vision avoids a pattern in packet lengths that appears when encrypted traffic is encrypted again.
- **Other fingerprints**, such as `random`. Old, rare or changing fingerprints stand out.

If your link contains a name, ask the person who runs the server for a link with the IPv4 address. Don't look the name up on the network you want to hide it from.

### A server

If someone else runs the server, send them this section. The server needs:

- an IPv4 address that your network can reach
- Xray with a VLESS inbound that uses REALITY, raw TCP and the `xtls-rprx-vision` flow
- permission to forward both TCP and UDP to the internet. Name lookups use TCP port 853 to `1.1.1.1` and `9.9.9.9`. The clock uses UDP port 123 to `162.159.200.1` and `162.159.200.123`.

This is a minimal Xray server configuration that fits the link above. Replace `YOUR_UUID`, `YOUR_PRIVATE_KEY`, `YOUR_SHORT_ID` and both `COVER_SITE` entries:

```json
{
  "log": { "loglevel": "warning", "access": "none" },
  "inbounds": [
    {
      "listen": "0.0.0.0",
      "port": 443,
      "protocol": "vless",
      "settings": {
        "clients": [
          { "id": "YOUR_UUID", "flow": "xtls-rprx-vision" }
        ],
        "decryption": "none"
      },
      "streamSettings": {
        "network": "raw",
        "security": "reality",
        "realitySettings": {
          "target": "COVER_SITE:443",
          "serverNames": ["COVER_SITE"],
          "privateKey": "YOUR_PRIVATE_KEY",
          "shortIds": ["YOUR_SHORT_ID"]
        }
      }
    }
  ],
  "outbounds": [
    { "protocol": "freedom" }
  ]
}
```

Make the values on the server:

- `xray uuid` prints a user ID.
- `xray x25519` prints a key pair. `PrivateKey` goes into the server configuration and stays there. `Password (PublicKey)` goes into the link as `pbk`.
- `openssl rand -hex 8` prints a short ID. Use the same one in the configuration and as `sid` in the link.
- `COVER_SITE` is the host name of a real website that the server can reach and that supports TLS 1.3 and HTTP/2. Use the same name as `sni` in the link.

Check the file with `xray run -test -c config.json`. It must end with `Configuration OK.` Keep the file readable only for the server's administrator, because it holds the private key.

`"access": "none"` keeps Xray from logging every connection. Xray itself warns that a port other than 443 makes a block by China's national firewall more likely. It gives the same warning for cover sites that end in `.ru`, `.ir` or `.cn`, or that contain `apple`, `icloud` or `microsoft`.

This example covers only Xray. Updating and securing the server is up to whoever runs it.

## Choose how to set it up

| Your situation | Section to follow |
| --- | --- |
| New installation, and the network may see that you install a system | In the installer |
| New installation, and the network must not see the real MAC address or the downloads | Before the first connection |
| archelinux is already installed | On an installed system |

## In the installer

Follow the [installation guide](installation.html) until the installer's menu is open. At this point the computer is already connected, and not through the tunnel. The local network and the internet provider can see:

- the factory MAC address of the network card and the host name `archelinux`
- on networks with IPv6, an address that contains the factory MAC address. Servers that the computer contacts over IPv6 see it too
- lookups of `geo.mirror.pkgbuild.com` and `0.arch.pool.ntp.org`, downloads of package lists, a clock sync and a ping to `1.1.1.1`

They can tell that an Arch-based system is being installed on this computer, and when. If that is a problem, use the next section instead.

1. Open **Tunnel** and type the link. The text is hidden while you type. The console has no clipboard. If the link is too long to type, use the next section, which can read it from a USB drive.
2. Press Enter. If the link is refused, the reason appears and nothing changes.
3. Wait while the installer starts the tunnel. From here on, the USB system also sends its traffic through the server, including the downloads. The network card gets a random MAC address. The network can still guess that it is the same computer, because the new address appears in the same place.
4. Check the information next to **Tunnel** in the menu. It must say `on` and show the address of your server.
   - `no connection, everything is blocked`: the kill switch works, but the server doesn't answer. Check the server and enter the link again.
   - `NOT on here, traffic goes out directly`: the tunnel did not start in the USB system. Stop here, and see "The installer says that the tunnel is NOT on" under "Troubleshooting".
5. Finish the other settings. The final review must have a line that starts with `Tunnel:` and shows your server. If it says `Tunnel: off`, go back. If it says `NOT on in this live system: traffic goes out directly`, the new system gets the tunnel, but the installation itself would use the network directly.

The new system uses the same tunnel from its first start. Connect it to the network, then follow "Check that it works" below.

If you want to install without a tunnel after all, restart the computer. The USB system forgets the tunnel when it restarts.

Only the installer's menu sets up a tunnel. A saved installer configuration never contains the link. If you install with `--config` and `--silent`, turn the tunnel on at the command prompt first, as in the next section.

## Before the first connection

Use this if the network must never see the factory MAC address. The computer joins the network only after the tunnel is on.

First, on a computer you trust, save the link as one line in a file named `link.txt` on a second USB drive. Turn off network boot and remote management in the firmware settings, as described above.

1. Unplug the network cable. Start the installer USB.
2. The installer needs a connection. Without one, it closes and leaves you at a command prompt. If it asks whether you want to connect to Wi-Fi, choose **No**. The installer's own Wi-Fi setup would use the network before the tunnel is on.
3. Plug in the drive with the link. Run `lsblk` to find its name, then open it. Replace `sdX1` with the name from the list:

   ```sh
   mount --mkdir /dev/sdX1 /run/usb
   arche-tunnel check /run/usb/link.txt
   arche-tunnel set /run/usb/link.txt
   umount /run/usb
   ```

   `check` only tests the link and changes nothing. You can also run `arche-tunnel set` without a file and type the link at the hidden prompt.
4. Wait for `Tunnel on: all traffic goes to` and the address of your server. If you see an error instead, don't connect. Solve the error first.
5. Now plug the cable in, or join Wi-Fi as described below.
6. Run `arche-tunnel test --wait 60`. It must print `Connected: names resolve and connections work.`
7. Run `arche-install`. The menu shows the tunnel as `on`, and the new system gets the same one. You don't have to enter the link again.

Check the final review as in the section above. The installer copies the saved Wi-Fi networks to the new system, unless you choose another mode under **Network**.

## On an installed system

Until the tunnel is on, this computer uses the network directly. The network can see that it contacts the package servers. It has also seen the computer's MAC address before, and normally its host name.

Don't do this over SSH from another computer. Turning the tunnel on ends the connection, and the local network can't reach the computer afterwards.

1. Save your work. Connections are interrupted, and Docker and containerd restart if they are running.
2. Update the system and install the tunnel:

   ```sh
   sudo pacman -Syu arche-tunnel
   ```

3. If that updated the kernel, restart the computer.
4. Turn the tunnel on, and paste the link at the hidden prompt:

   ```sh
   sudo arche-tunnel set
   ```

   You can also read the link from a file with `sudo arche-tunnel set link.txt`. Delete the file afterwards, or keep it somewhere safe. Never put the link itself in the command. Other users could see it, and it would stay in your shell history. The program refuses it for that reason.
5. If you used NetworkManager or another network program, it is off from now on. For Wi-Fi, run `sudo systemctl enable --now iwd` and join the network as described below.

The tunnel stays on after a restart. The network can see that one device left and another appeared in the same place at the same moment, so it can guess that both are yours. If that matters, turn the tunnel on while you are disconnected, and connect later or somewhere else.

## Join Wi-Fi

With the tunnel on, the network menus of GNOME, KDE Plasma and other desktops don't work. Use `iwctl` in a terminal:

```sh
iwctl device list
iwctl station wlan0 scan
iwctl station wlan0 get-networks
iwctl station wlan0 connect "NETWORK NAME"
```

Use the device name from the first command if it is not `wlan0`. On an installed system, put `sudo` in front if your user may not change the network. The last command asks for the Wi-Fi password. The network is saved, and the computer joins it again by itself.

Wi-Fi gets a new random MAC address each time the Wi-Fi service starts, normally once per start of the computer. An address that you set yourself is replaced too, so that an address used without the tunnel never appears with it. Until then, every network you join sees the same address. Restart the computer between two networks that must not recognize it.

## Check that it works

Run both commands, in this order. The second one alone is not enough: it also succeeds when the tunnel is off and traffic goes out directly.

```sh
sudo arche-tunnel status
arche-tunnel test --wait 60
```

`status` should look like this, with your own server:

```text
Kill switch: ACTIVE. Nothing leaves this machine except through the tunnel.
Tunnel:      Xray is running (xray0, arche-tunnel.service). This does not show whether the server answers;
             run "arche-tunnel test" to check the connection.
Server:      203.0.113.10:443 (VLESS REALITY, cover site www.example.com)
IPv6:        off on physical interfaces
```

There should be no lines that start with `Missing:` or `Warning:`.

- **Kill switch: ACTIVE** means the blocking rules are loaded for this server.
- **Xray is running** means that Xray runs on this computer and is connected to the tunnel's network interface. `status` sends nothing, so it can't tell whether the server answers.
- `test` shows whether the server answers. It looks up `archlinux.org` and connects to it. If that works, it prints `Connected: names resolve and connections work.` If not, it prints `No connection:` and the reason.

When the kill switch is active and the test succeeds, you can also ask a website which address it sees:

```sh
curl https://www.cloudflare.com/cdn-cgi/trace
```

The line that starts with `ip=` should show an address of your server, not your own.

Don't use `ping` to test the tunnel. Xray answers pings on your own computer, so they succeed even when the server is down.

## What changes in daily use

- **The local network is out of reach.** Printers, file shares and other devices on it don't work. They can't reach this computer either.
- **Login pages of hotel, airport and similar Wi-Fi can't open.** See "Troubleshooting".
- **Static network addresses are not used.** The computer always asks the network for an address with DHCP, even if you set one in the installer.
- **Another VPN on this computer won't work** if it uses its own network interface. The kill switch blocks it.
- **HTTP/3 doesn't work** (UDP port 443). Xray drops it without an answer. Browsers use HTTP/2 instead. A program that only tries HTTP/3 waits until it times out.
- **Name lookups go to Cloudflare and Quad9**, encrypted and through the tunnel. Programs with their own DNS settings use those, also through the tunnel.
- **Containers and virtual machines** use the tunnel too, with limits. See "Docker, Podman and virtual machines" below.
- **Wired networks that need a login (802.1X) and PPP connections don't work.** The programs for them stay off while the tunnel is on.
- **After an update of `arche-tunnel`, restart the computer**, so that the new settings apply everywhere. After an update of `xray`, Xray restarts by itself. Connections break for a moment, and the kill switch stays active.

## Change the server

Run `sudo arche-tunnel set` again with the new link. The old server's settings are replaced. A link that is refused changes nothing.

Everything is blocked during the change. The network can see that the computer stops using one server and starts using another. Then repeat "Check that it works".

## Turn it off

```sh
sudo arche-tunnel off
```

This reveals more than it may seem:

- Traffic goes out directly again. The network can see the addresses you connect to. Programs that are still open may reconnect at once. Close them first.
- The network sees the factory MAC address and the host name again.
- It can tell that one device left and another appeared at the same moment, in the same place. If that matters, shut the computer down and turn the tunnel off later, without a connection, or on another network.

`off` closes open connections and deletes the server's settings from this computer. SSDs, file systems and Btrfs snapshots can still hold old copies.

If it says that an interface `could not change the MAC address used with the tunnel`, the network stays down until you restart the computer.

If it starts with `Tunnel off, but` and names a service that `did not start`, the tunnel and the kill switch are gone, but the network may not work. Run `sudo arche-tunnel off` again, or restart the computer. Traffic goes out directly as soon as the network works.

If `off` is interrupted, don't assume that traffic is still blocked. Until shortly before the end, everything stays blocked, also after a restart. After that, traffic goes out directly. Run `sudo arche-tunnel status` to see which it is. Then run `off` again to finish, or `set` to keep the tunnel.

To remove the software as well, run `sudo pacman -Rs arche-tunnel` after `off`. While the tunnel is on, pacman refuses to remove it.

## Troubleshooting

Start with `sudo arche-tunnel status`. While it says `ACTIVE` or `BLOCKING EVERYTHING`, nothing goes around the tunnel, and you can take your time. You don't have to turn the tunnel off for any of these checks. At the installer's command prompt, leave out `sudo`.

### The link is refused

Messages start with `arche-tunnel:` on the command line. They name the part that is wrong and never repeat its value.

| Message | What to do |
| --- | --- |
| `Only vless:// links with REALITY are accepted.` | This is another kind of link. The server must offer VLESS with REALITY. |
| `The server address must be an IPv4 address, not a name.` | Ask for a link with the server's IPv4 address. |
| `IPv6 server addresses are not supported` | Ask for a link with an IPv4 address. |
| `The link has no flow.` (or `security`, `sni`, `pbk`) | The link is incomplete, or the server is not set up for REALITY with Vision. |
| `Only REALITY servers are accepted (security=reality).` | The server uses plain TLS or no encryption. It needs a REALITY inbound. |
| `The transport (type) is not supported` | The server uses WebSocket, gRPC, XHTTP or similar. It needs raw TCP. |
| `Only flow=xtls-rprx-vision is accepted.` | The server and the link must both use this flow. |
| `The fingerprint (fp) is not accepted` | Change `fp` to one of the names in the message. |
| `pbk does not decode to 32 bytes.` or `pbk is not base64url.` | The public key was cut off or mistyped. Copy it again. |
| `Unknown parameter` and a name | The link has a setting that this tunnel doesn't know. Ask for a plain link, like the example above. |
| `Give exactly one share link.` | The file has more than one line of text, or the text is too long. Keep one link. |
| `The link contains spaces, control or non-ASCII characters.` | Something was added while copying. Copy the link again. |
| `Pass the link on standard input or in a file, not as an argument` | Run `sudo arche-tunnel set` without the link. Your shell history now has the link in it, so delete that entry. |

### Turning it on or off fails

Read the whole message. The ones in this table tell you whether traffic is blocked.

| Message | What it means, and what to do |
| --- | --- |
| `The tunnel is NOT on. Traffic goes out directly.` | The settings could not be written, or the kill switch could not be loaded. Disconnect from the network first. The lines above the message give the reason. If you updated the kernel and haven't restarted since, restart the computer, then run `sudo arche-tunnel set` again. |
| `The kill switch still blocks everything outside the tunnel.` | Nothing gets around the tunnel. The line above gives the reason, for example `cannot stop the network services.` or a service that `did not start.` Run the command that the message names again, or restart the computer. |
| A network card `does not accept a new MAC address, so it stays off while the tunnel is on.` | The card can't hide its address, so the tunnel doesn't use it. Use another network card or adapter. |
| A file `comes before the network files of the tunnel and would override them.` | Rename the file as the message says, then run `sudo arche-tunnel set` again. |
| `Tunnel off, but` a service `did not start` | The tunnel is off. Run `sudo arche-tunnel off` again, or restart the computer. Traffic goes out directly when the network works. |
| `cannot change the configuration` | `off` could not write to the disk. The next line says whether traffic is still blocked. Make room on the disk or repair it, then run `sudo arche-tunnel off` again. |

For any other error, run `sudo arche-tunnel status` before you use the network.

### The installer says that the tunnel is NOT on

`The tunnel is NOT on. Traffic goes out directly.` means that the kill switch could not be set up in the USB system. The line above it gives the reason. The new system still gets the tunnel, but the rest of the installation, including the downloads, would go out directly.

If the network must not see that, unplug the cable or turn the computer off. Otherwise, open **Tunnel** again and enter the link once more. If it says `The kill switch still blocks everything outside the tunnel.` instead, traffic is blocked and you can try again safely.

### The installer refuses to start

`arche-install` refuses some ways of installing when the USB system has a tunnel. This keeps you from installing a system without one by accident.

| Message | What to do |
| --- | --- |
| `This live system has a tunnel, and --unattended would install a system without one.` | Run `arche-install` without `--unattended`. |
| `This live system has a tunnel, and the "minimal" script would install a system without one.` (or another script's name) | Run `arche-install` without `--script`. |
| `The tunnel of this live system is damaged or half removed.` | The message also says whether traffic is blocked or goes out directly. If it goes out directly, disconnect first. Run `arche-tunnel set` again, then `arche-install`. |
| `A tunnel is configured, but it is NOT on: this live system uses the network directly.` | Disconnect and run `arche-tunnel set` again. Connect when `arche-tunnel status` says `ACTIVE`, then start `arche-install`. |

If you do want a system without a tunnel, restart the computer first.

### No connection

In the installer, the message is `No connection through the tunnel. Everything else stays blocked.` On the command line, `arche-tunnel test` prints `No connection:`. Check in this order:

1. Run `sudo arche-tunnel status`. If it doesn't say `ACTIVE`, go to the next section.
2. If it says `DOWN: Xray is not running`, wait a few seconds and run `status` again. If that doesn't help, run `sudo systemctl restart arche-tunnel`.
3. Run `networkctl` and `ip -4 addr`. The cable or Wi-Fi interface must have an IPv4 address. If it has none, check the cable, or join the Wi-Fi network with `iwctl`. The network must hand out IPv4 addresses by DHCP. A network with only IPv6 doesn't work. Neither does one that only lets in MAC addresses it knows.
4. Check the clock, as described below.
5. Compare the link with the server: address, port, user ID, public key, short ID and cover site. One wrong value is enough. Xray keeps no log on your computer, so look at the server for errors.
6. Ask whether the server is running, and whether it forwards TCP port 853. Without that, names can't be looked up.
7. Try another network. This one may block the server.

### Everything is blocked after a start

`status` tells you which case it is.

**`Kill switch: BLOCKING EVERYTHING.`** The settings are damaged, or `arche-tunnel set` or `arche-tunnel off` did not finish. See the reason with:

```sh
journalctl -b -u arche-kill-switch
```

To keep the tunnel, run `sudo arche-tunnel set` with your link. It also starts Wi-Fi and the clock service again, if they are enabled. Then repeat "Check that it works". To go back to the normal network, run `sudo arche-tunnel off`, and read "Turn it off" first.

**`Kill switch: NOT ACTIVE. Traffic can leave this machine outside the tunnel!`** Take the network down first: unplug the cable, and stop Wi-Fi with `sudo systemctl stop iwd`. Then run:

```sh
sudo systemctl unmask arche-kill-switch
sudo systemctl restart arche-kill-switch
```

If that works, restart the computer and run `status` again before you reconnect. The network services refuse to start while the kill switch is missing. Their log then says `a tunnel is configured but the kill switch is not loaded; not starting.`

**`Kill switch: OFF. The tunnel is not configured; traffic goes out directly.`** There is no tunnel on this system. If you expected one, disconnect and set it up again. You may have started an old snapshot or another system.

### The clock is wrong

Name lookups need a roughly correct clock. The computer sets it through the tunnel, from servers it reaches by IP address. A wrong clock therefore normally corrects itself soon after the tunnel connects.

In the installer, `Waiting for time sync. Check the network.` means that this has not happened yet.

If it doesn't correct itself, look at the date with `date -u`. If it is wrong, set it by hand in UTC, for example:

```sh
sudo date -u -s "2026-12-31 14:05:00"
sudo systemctl restart systemd-timesyncd arche-tunnel
```

This can be necessary when the server has a limit on clock differences (`maxTimeDiff`). It then refuses the tunnel itself while your clock is wrong, and the clock can't be set through it.

If you turned off automatic time sync in the installer, turn it on with `sudo timedatectl set-ntp true`.

### The Wi-Fi has a login page

Hotels, airports and cafes often show a page where you sign in or accept terms. It can't open while the tunnel is on, so the network never lets you through. There is no exception for such pages.

Use another network if you can, such as a phone's hotspot. Your mobile provider then sees the traffic to your server instead, and usually knows whose phone it is.

Turning the tunnel off to sign in shows the network your factory MAC address and host name, and everything your computer sends in that time. It may not help either. Many login pages remember the MAC address, and the computer gets a different one when the tunnel is turned on again.

### Docker, Podman and virtual machines

Containers and virtual machines on a bridge reach the internet only through the tunnel. This computer and its containers or virtual machines can't connect to each other directly. In practice:

**Docker**

- Containers reach the internet, resolve names and connect to each other, on the default network and on networks you create. On your own networks, they also find each other by name.
- Published ports don't work on `localhost` or from the local network. They answer only programs on this computer that use its own address on the local network. If that address is `192.0.2.20`, use `curl http://192.0.2.20:8080`, not `curl http://localhost:8080`. Find the address with `ip -4 addr`. It can change when you reconnect.
- Opening a container's own address from this computer fails. `docker exec` works.
- Turning the tunnel on stops Docker's containers. Only those with a restart policy start again.
- 32-bit programs, AF_XDP and io_uring don't work in Docker and containerd containers. They could be used to get around the kill switch.

**Podman, run as root**

- On the default network, containers reach the internet and resolve names.
- On networks made with `podman network create`, names don't resolve, because the DNS server for them runs on this computer. Create the network with `--disable-dns`. Internet names then resolve, but containers can't find each other by name.

**Virtual machines on libvirt's default network**

- They get no address and no DNS server, because libvirt runs both services on this computer. Set them by hand inside the virtual machine: an unused address such as `192.168.122.10/24`, the gateway `192.168.122.1` and the DNS server `1.1.1.1`.
- SSH from this computer to the virtual machine doesn't work. Use its console.

macvlan, ipvlan and macvtap interfaces can't reach the network at all, not even through the tunnel.

If `status` warns that `Docker or containerd runs without the limits that arche-tunnel sets`, restart the computer.

Don't run containers you don't trust with `--network host` or `--privileged`. They can get around the kill switch or remove it. Anyone who may use Docker has the same power.

Name lookups from containers and virtual machines go through the tunnel, but usually without the encryption that this computer's own lookups have. Your server and the networks behind it can read them.

### NetworkManager doesn't start

That is intended. Another network program would use its own settings and could work against the kill switch. `systemd-networkd` and `iwd` run the network while the tunnel is on. NetworkManager works again after `arche-tunnel off`, if it was enabled before.

## Get help

Ask in the [community forum](../community/index.html) or [report an issue](../issues/index.html). These are public. Remove the link, the server's address and the cover site from everything you post, including the output of `status`. Report a suspected security problem [privately](security.html).

## Thanks

Thanks to [dante-marshal](https://github.com/dante-marshal), who [asked for the tunnel](https://github.com/archelinux/archelinux/issues/25).
