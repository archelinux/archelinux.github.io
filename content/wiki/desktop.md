# SwayFX and Litho Dark

![SwayFX desktop with Waybar and Twin Blades wallpaper](../assets/archelinux-desktop.jpg)

The installer's **Profile** menu offers every desktop archinstall offers. Sway is first and preselected. It is the one desktop archelinux configures: SwayFX with our keys, bar and login screen. The others, such as GNOME, KDE Plasma, Hyprland and niri, install as they do on Arch, with their own login screens and configuration. Stock Sway is not offered. The rest of this page describes the archelinux Sway desktop.

The desktop adapts [okubax/dotfiles](https://github.com/okubax/dotfiles)'s
Litho Dark palette and inset Waybar panel with a centered clock. Provenance and the upstream
license are installed in `/usr/share/doc/arche-tui-stack/`. Tiled and floating windows have a one-pixel outline. The SwayFX compositor adds backdrop blur and gives Waybar and windows a nine-pixel corner radius. The workspace highlight sits eight pixels inside the panel and has a three-pixel radius. Applications that draw their own
internal chrome remain responsible for that chrome.

Alt+Return opens Foot; Alt+d opens Fuzzel; Alt+Shift+q closes a window;
Alt+h/j/k/l moves focus; Alt+r enters resize mode; Alt+Shift+c reloads
configuration; Alt+Shift+e exits Sway. Alt is Sway's Mod1 key. Configurations from 2.0.0 and earlier use Super in place of Alt. No upstream dotfile installer or personal
cloud/service configuration is run. Media keys use WirePlumber and playerctl.

## Login

On new installs, Sway starts from a login screen. The installer enables `greetd` with tuigreet, which starts Sway through `arche-session`. Press F2 to choose another installed session and F12 for power options. The greeter is configured in `/etc/greetd/arche.toml`, and its look and keys are in `/etc/greetd/tuigreet.toml`. Preview edits with `tuigreet --mock --config /etc/greetd/tuigreet.toml`. Other desktops use their own login screen. If you install Sway next to another desktop, that desktop's login screen is used. A console-only install keeps the text login.

Installs from 2.0.0 and earlier log in on the TTY and start Sway from a login hook in your Zsh, Bash or Fish startup files. The hook runs only for a local non-root TTY1
session with no existing display, no SSH connection and no enabled login screen. It does nothing on a system where a login screen is enabled. NVIDIA/nouveau detection
sets `WLR_NO_HARDWARE_CURSORS=1` and passes `--unsupported-gpu`; this is a fallback,
not a guarantee for every driver. No hook is added to the live root installer.
`useradd -m -U -k /usr/share/arche/skel` copies all templates directly into the
new user's home and assigns their ownership. Package templates never claim
Bash-owned `/etc/skel` files.

## Defaults you can override

The archelinux settings are defaults, not requirements, and only Sway accounts get them. The installer copies the Sway, Waybar, Foot, Fuzzel and Mako files into `/etc/skel` only when Sway is selected. Other desktops get the terminal, editor and shell templates only.

The Sway configuration comes in two layers. The defaults live in `/usr/share/arche/sway/config`, and package updates keep them current. Your `~/.config/sway/config` is a short file with `include /usr/share/arche/sway/config`. Anything after that line overrides the default: a setting, a bind for the same keys, or nothing at all if you delete the line and write your own configuration. Accounts created by 2.0.0 and earlier keep their full Sway file and do not receive later changes to the defaults until they run `arche-defaults reset sway`.

Use `arche-defaults` to see how your files compare:

- `arche-defaults list` shows which files still match the defaults.
- `arche-defaults diff sway` compares yours with a fresh copy.
- `arche-defaults reset sway` restores it after backing up yours.

It works for `sway`, `waybar`, `foot`, `fuzzel` and `mako`.

Sway fills the output with Twin Blades from `/usr/share/arche/twin-blades.jpg`. The artwork comes from the [dharmx/walls collection](https://github.com/dharmx/walls/blob/e8d8a42e4fbecb2cf9619995edbc7ce19610bbd8/anime/aeb9uhrbr41a1.webp). The [collection’s credits](https://github.com/dharmx/walls/blob/e8d8a42e4fbecb2cf9619995edbc7ce19610bbd8/.github/README.md#sources) attribute the images to their respective artists. We could not verify an artist credit or a redistribution license for this image.

For automated UEFI installation acceptance on a disposable qcow2 disk, see
[QEMU installation tests](qemu.html).

Use [agent desktops](agent-desktops.html) to give computer-use agents their own display and open their work on demand with Alt+Shift+A.
