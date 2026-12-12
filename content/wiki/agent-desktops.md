# Agent desktops

Give an agent its own Linux desktop while you keep using yours. Each task gets separate windows, a pointer, keyboard focus, a clipboard, and a browser profile. The task can keep clicking and typing with its viewer closed. Open the viewer whenever you want to see the same desktop.

![A test agent's terminal shows that it continued after its viewer was closed.](../assets/agent-desktop-preview.png)

## Get a desktop running in a few minutes

A new desktop starts empty. This walkthrough uses a terminal so you can try the viewer before connecting an AI agent.

1. On installation media that lists **arche-agent-desktop** under **Software**, select it there. On an existing system or after installing from older media, get it from the [stable package repository](rolling-updates.html) with:

   ```sh
   sudo pacman -Syu arche-agent-desktop
   ```

2. From a terminal, start a desktop and open Foot inside it. Run these lines in the same terminal. The first command saves the new desktop's ID in the shell variable `desktop`.

   ```sh
   desktop=$(arche-agent-desktop start --name "First desktop")
   arche-agent-desktop launch "$desktop" -- foot
   ```

3. Press **Alt+Shift+A**. On configurations from 2.0.0 and earlier, use **Super+Shift+A**, where Super is the Windows or Command key. Select **First desktop**, then **Watch**. The viewer opens as a regular Sway tile. You can move it to another workspace or make it full screen with your usual Sway shortcuts.

4. Close the viewer with **Alt+Shift+Q** while its tile is focused, then open **Watch** again. Foot is still there. To end the task and free its resources, run:

   ```sh
   arche-agent-desktop stop "$desktop"
   ```

If Foot is missing, install `foot` or use an installed Wayland application in the `launch` command. After installing the package into a running Sway session, run `swaymsg reload` so the default shortcut is loaded. You can always open the picker from a terminal with `arche-agent-desktop pick`.

## Watch, take over, and return control

| Action | What happens |
| --- | --- |
| **Watch** | See the agent's live desktop. The watch endpoint accepts no pointer or keyboard input. |
| **Take over** | Open an interactive tile and pause the agent's keyboard and pointer actions for this desktop. Other agent desktops continue. |
| **Close an interactive viewer** | The desktop stays alive and input stays paused. This also applies if the interactive viewer crashes. |
| **Resume agent** | Return input to the agent. Its driver must take a fresh screenshot before acting on the new state. |
| **Stop** | End the desktop, its apps, and its driver. The session's temporary home directories are deleted. Files saved to a shared project remain there. |

The terminal equivalents are `arche-agent-desktop watch ID`, `arche-agent-desktop take-over ID`, and `arche-agent-desktop hand-back ID`. Use `arche-agent-desktop list --json` to recover an ID after closing your terminal. Use `arche-agent-desktop status ID` to see whether the controller is `agent`, `owner`, or `parked`. A parked desktop is waiting for someone to resume it.

## Share a project and open a browser

A desktop starts offline with a fresh home directory. Share a folder explicitly when the task needs to read or write files. It appears inside the desktop at `/project`. For agents editing the same Git repository simultaneously, give each one its own worktree.

For an online browser task, install Firefox and the optional `passt` network helper. Start the desktop from the directory you want to share.

```sh
sudo pacman -Syu firefox passt
desktop=$(arche-agent-desktop start --name "Browser research" --project "$PWD" --network)
arche-agent-desktop launch "$desktop" -- firefox
```

The network helper gives each launched process a private network namespace with outbound connections. The task can reach services on its network. The built-in viewer uses a local Unix socket and starts with clipboard sharing disabled. The task gets a fresh Firefox profile. Sign in there if it needs a browser account. Save downloads and results you want to keep to `/project` before stopping.

## Connect a computer-use driver

Use an agent runner that accepts screenshots and can send keyboard and pointer actions. Launch graphical apps with `launch`, then launch its driver with `run`. For example, placing `driver.py` in the shared project makes it available to the driver at `/project/driver.py`:

```sh
arche-agent-desktop run "$desktop" -- python /project/driver.py
```

The driver runs with a private home and gets the `ARCHE_AGENT_SOCKET` environment variable. The Unix socket accepts one newline-terminated JSON request per connection and replies with one line of JSON. Each response has an `ok` field. The bundled `arche-agent-desktop action` command reads one request from stdin inside the driver sandbox.

| Operation | Request fields and behavior |
| --- | --- |
| `observe` | Returns `image` as a base64 PNG, `width`, `height`, and a `frame` token. |
| `move`, `click` | Provide `frame` and integer `x`, `y`. Click defaults to the left button and accepts `left`, `middle`, or `right`. |
| `scroll` | Provide `frame`, `x`, `y`, and signed `steps`. Negative scrolls up and positive scrolls down. Use 1–20 steps in either direction. |
| `key` | Provide `frame` and an ordered list of XKB names, such as `["Control_L", "a"]`. |
| `text` | Provide `frame` and up to 4,096 characters of Unicode text. |
| `status` | Returns the desktop ID, dimensions, and current input owner. |

Take a new observation before each action. Coordinates are pixels from the top-left of the 1280×800 agent desktop. The size and position of the host's viewer tile are independent of the agent's coordinates. A smaller tile can scroll within the full desktop. During takeover, input requests return `paused` and `observe` returns a null frame token. After hand-back, discard pre-takeover actions and observe again.

### Try the protocol with Foot

Open Foot in a desktop with a shared project, then save this as `driver.py` in the project folder. It takes a screenshot and types a short message into the focused app. Run it with the `run` command above.

```python
import base64
import json
import os
import socket
from pathlib import Path


def request(operation, **fields):
    with socket.socket(socket.AF_UNIX) as connection:
        connection.connect(os.environ["ARCHE_AGENT_SOCKET"])
        message = {"op": operation, **fields}
        connection.sendall(json.dumps(message).encode() + b"\n")
        with connection.makefile("rb") as reply:
            result = json.loads(reply.readline())
    if not result["ok"]:
        raise RuntimeError(result["error"])
    return result


frame = request("observe")
Path("/project/before.png").write_bytes(base64.b64decode(frame["image"]))
request("text", frame=frame["frame"], text="Hello from an agent desktop")
```

The [repository guide](https://github.com/archelinux/archelinux/blob/main/docs/agent-desktops.md) includes an example with clicks, scrolling, and key chords.

## Architecture and custom viewers

The physical Sway or SwayFX session owns your monitor, mouse, and keyboard. Each agent desktop runs a separate, software-rendered Sway compositor with its own virtual output and local sockets. A headless desktop has no physical monitor attached. Its apps continue rendering while the owner viewer is disconnected.

Bubblewrap provides private app and driver environments. The driver uses its scoped socket to operate the display. Graphical apps can use the Wayland protocols of their own session, so choose apps you trust to run inside that session. Applications need native Wayland support. The packaged TigerVNC viewer uses XWayland on the physical desktop. An unprivileged user systemd service owns the session processes and keeps them alive independently of the terminal or viewer that started them.

To use a different trusted viewer, run:

```sh
arche-agent-desktop watch --viewer /absolute/path/to/viewer "$desktop"
```

The executable receives two arguments, a private RFB Unix socket path and a mode of `watch` or `control`. Keep it in the foreground while connected. The watch server disables input and both servers reject attempts to resize the remote desktop. Set your custom client to keep clipboard sharing disabled. The interactive command accepts the same `--viewer` option.

## Troubleshoot an empty picker, missing window, or paused agent

| What you see | What to check |
| --- | --- |
| Pacman cannot find the package | Run `pacman -Si arche-agent-desktop` to check your signed package source. Use a release whose stable repository includes the package. See [repository mirrors](mirrors.html). |
| The shortcut does nothing | Run `arche-agent-desktop pick` from a graphical terminal. Reload Sway after installing. If your custom config skips `/etc/sway/config.d/`, add `bindsym $mod+Shift+a exec arche-agent-desktop pick` or choose a free chord. |
| The picker says there are no running agent desktops | Run `arche-agent-desktop list`, then start a desktop if the list is empty. An unavailable desktop has lost its compositor or input server. Create a fresh desktop after stopping the old one. |
| The viewer shows an empty desktop | Run `arche-agent-desktop launch ID -- foot` and look at the session journal if the application exits. |
| The agent does not resume after you close a tile | Choose **Resume agent** if the tile was interactive. In the driver, check for `paused` and request a new frame when ownership returns. |
| A desktop fails to start | Use the journal command printed by the CLI. Bubblewrap requires working unprivileged namespaces, and the supervisor requires a running user systemd manager. |
| The browser can't reach a site | Check that `passt` is installed and that you started this desktop with `--network`. Restart the task with that option if needed. |

To inspect a session's log from a terminal, substitute its ID:

```sh
journalctl --user -u arche-agent-desktop-ID.service
```
