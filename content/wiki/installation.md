# Installation guide

The recommended system is a keyboard-driven Sway desktop with Zsh, Oh My Zsh, Neovim and tmux. The USB boots to a console and needs internet access to install. The root filesystem is XFS by default, or Btrfs with snapshots or ext4 if you prefer. You can enable LUKS and choose your software. If you depend on booting filesystem snapshots, choose Btrfs: XFS and ext4 installs have individual cached-package rollback only.


## Install from USB

The ISO starts the guided archelinux installer on TTY1. The USB boots Linux LTS and includes Wi-Fi firmware. Once you choose your tools, the installer verifies the signed stable channel before modifying the disk, then downloads the selected packages. The screen shows only the installation stages. Command output goes to `/var/log/archinstall/install.log`, and if a step fails the installer shows the last lines of its output. After your first login, run `sudo pacman -Syu` to update the installed system.

1. [Download the signed ISO](../download/index.html) and verify it using the [verification guide](verify.html), then write it to installation media.
2. Boot the console and connect to the network. This shows the network the computer's real hardware (MAC) address. If it must not, keep the cable unplugged and [turn the tunnel on before the first connection](tunnel.html). Ethernet uses DHCP. For Wi-Fi, open `iwctl`, run `device list`, then run `station wlan0 scan`, `station wlan0 get-networks` and `station wlan0 connect "Your SSID"` with the device name from the list. Type `exit` to return to the console. The default install copies saved Wi-Fi profiles to the new system. Choose another mode under **Network** for fresh DHCP or manual addressing.
3. Optional: open **Tunnel** to send all internet traffic through your own Xray server, from the first start of the new system. Paste is not available, so you type a `vless://` link. Read the [tunnel setup guide](tunnel.html) first. It explains which link you need and what the tunnel doesn't hide. Leave this setting alone for a normal connection.
4. Open **Profile** to choose the desktop. **Sway**, the default, is SwayFX with the archelinux configuration: Alt+Return terminal, Alt+D launcher, Alt+h/j/k/l focus, Alt+1–9 workspaces, Foot, Fuzzel, Mako, Waybar, screen locking, media keys and region screenshots (`grim -g "$(slurp)" - | wl-copy --type image/png`). Every other desktop archinstall offers, such as GNOME, KDE Plasma, Hyprland or niri, installs as it does on Arch, with its own login screen and default configuration. Stock Sway is not offered. Choose **Minimal** for a console system.
5. Open **Software** to toggle tools with Space. Optional tools include **github-cli** (`gh`), **yazi** (terminal file manager and removable drive controls), **btop** (system monitor) and **paru** (AUR helper). For unread GitHub PRs and issues on the Sway bar, select **arche-waybar-github**, then run `gh auth login` after login. If your token needs notification access, run `gh auth refresh -h github.com -s notifications`. Hover for thread titles or click to open your inbox. Choose **spotify** for the desktop app from Flathub or **spotify-player** for the terminal client (Spotify Premium required). You can select both. Choose **firefox** for Mozilla Firefox or **google-chrome** for Google Chrome Stable. Chrome is installed through the Flathub wrapper, which fetches Google's binary. Update Chrome with `flatpak update`. Select other packages in **Packages**.
6. Open **Shell** to choose the login shell for new accounts: Zsh with Oh My Zsh (default: the `bureau` theme and the [shell plugins and shortcuts](shell.html)), plain Zsh, Bash or Fish. Each one gets `cd` with zoxide jumping and direnv. Edit `~/.zshrc`, `~/.bashrc` or `~/.config/fish/config.fish` to personalize it.
7. In **Disks**, select the target and layout, then the root filesystem: XFS (default), Btrfs or ext4. With Btrfs, the default subvolume layout gets Snapper snapshots every hour and before and after each package update, and the GRUB boot menu lists them so you can boot into an earlier state. Change or turn off snapshots under **Btrfs snapshots**. UEFI uses a separate FAT32 EFI partition. Configure LUKS encryption here if wanted and retain your passphrase. The installer does not choose a target disk for you.
8. Review kernels, bootloader, network, locale, time zone, time sync and authentication. The default **Bootloader** is the themed GRUB menu with the archelinux boot splash. Choose systemd-boot, Limine or another stock option, or turn the splash off, under **Bootloader**. Check the final configuration and selected disk before confirming. Formatting erases the selected partitions.
9. Reboot. The boot menu starts Zen after three seconds. If you enabled encryption, type the passphrase on the boot splash. Sign in on the login screen to start the desktop.

Release signing-key fingerprint:

    E446 C26A 0B7B A1A6 6A3D CC9F 7EC5 6400 3573 C80B

See the [verification commands](verify.html) and [signed package-repository setup](publication.html). Download the [public key](../assets/archelinux-release-public.asc).

On first launch, Neovim downloads the LazyVim plugins. Keep the internet connection active until setup finishes. Change the default `archevim` colorscheme in `~/.config/nvim/lua/plugins/colors.lua`.

If you want to run graphical tasks separately from your desktop, select **arche-agent-desktop**. The [agent desktops guide](agent-desktops.html) walks through the first session.
