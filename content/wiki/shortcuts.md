# Your first few shortcuts

These shortcuts use the Alt key (Sway's Mod1). Configurations from 2.0.0 and earlier use the Super key.

| Action | Shortcut |
| --- | --- |
| Open a terminal | Alt + Return |
| Open the launcher | Alt + D |
| Move focus | Alt + H / J / K / L |
| Close the focused window | Alt + Shift + Q |
| Enter resize mode | Alt + R |
| Reload Sway configuration | Alt + Shift + C |
| Move between editor splits and Tmux panes | Ctrl + H / J / K / L |

The live USB and guided installation default to the hostname `archelinux`. Choose **Hostname** in the installer to set a different name.

Your prompt lives in `~/.zshrc`. Sway bindings live in `~/.config/sway/config`, which loads the packaged defaults and lets your own lines override them. See [the desktop page](desktop.html) for `arche-defaults`. Edit those files in your home directory. Pacman updates the packaged templates under `/usr/share/arche`, so your personal copies keep your changes.
