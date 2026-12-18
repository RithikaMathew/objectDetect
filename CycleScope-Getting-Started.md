# Getting started with CycleScope

| Option | When to use it |
|---|---|
| **1. [Open the shared Tailscale website](https://cyclescope-review.tail130b41.ts.net/)** | Start here every time you review videos. All you need is a browser. |
| **2. [Run CycleScope on your computer](#option-2--localhost)** | For video review, use localhost only if the shared site won’t open or **Website** says **Not connected**. |

Both options use the same HiPerGator Orange library. Reopen a recording to see your teammates’ saved changes.

## Option 1 — Shared Tailscale website

1. Open [CycleScope Review](https://cyclescope-review.tail130b41.ts.net/). You don’t need the UF VPN, Tailscale app, a sign-in or a terminal.
2. If **Website** says **Active**, open **Video library**, choose a folder and select a recording.
3. Save your edits and wait for **Saved** before leaving.

If the site won’t open or **Website** says **Not connected**, Rithika’s Mac may be asleep, offline or no longer hosting. Switch to Option 2. If you were editing, keep the original tab open and download any recovery copy from the save indicator first.

If only **HiPerGator** says **Reconnect needed**, the website is still running. You can continue reviewing available videos. If a video won’t load, ask the host to reconnect HiPerGator.

<details>
<summary>Host only — Restore the public link on Rithika’s Mac</summary>

If the browser says **“unexpectedly closed the connection”**, first open [localhost:5174](http://localhost:5174) on the host Mac.

1. If localhost shows **Shared · Orange** and the video library loads, leave it running. Otherwise, follow Option 2 below to reconnect Orange and start CycleScope first.
2. If the sharing Terminal is still running, press **Ctrl+C** in that window only. Leave the localhost Terminal open.
3. Open a new Mac Terminal window and run this command from any folder. It starts public sharing with the IPv4 workaround installed on this Mac.

   ```bash
   TS_DEBUG_ALWAYS_USE_DERP=true "$HOME/.cyclescope-migration.PtYD3I/ipv4-run"
   ```

4. Wait a few seconds, then reopen [CycleScope Review](https://cyclescope-review.tail130b41.ts.net/) and check that **Video library** loads. Keep the Mac awake and both Terminal windows open. You can minimize them.

This restores public access without a sign-in. Anyone with the link can view and edit reviews.

</details>

## Option 2 — Localhost

You can review videos on your own computer even when Rithika’s Mac is off. You’ll need your own HiPerGator account and read/write access to the **xiangyan** Orange folder. No Tailscale installation is required.

### Step 1 — Set up VS Code once

Install [VS Code](https://code.visualstudio.com/download) and [Git](https://git-scm.com/downloads). On Mac, install [Homebrew](https://brew.sh/). On Windows, use [Ubuntu in WSL](https://code.visualstudio.com/docs/remote/wsl).

In VS Code, press **Cmd+Shift+P** on Mac or **Ctrl+Shift+P** on Windows. Choose **Git: Clone**, paste `https://github.com/RithikaMathew/objectDetect.git` and open the **objectDetect** folder. Select the **homography** branch. If your checkout doesn’t include the Orange collaboration update, apply the team package using its **INSTALL.md** before continuing.

### Step 2 — Connect to the UF VPN if you’re off campus

Already on the [UF campus network](https://docs.rc.ufl.edu/data_transfer/samba_access/)? Skip to Step 3.

**One-time setup** — On [UF’s VPN page](https://it.ufl.edu/infrastructure/network-infrastructure/vpn/), choose **Download the VPN** and install **Cisco Secure Client** for Mac or Windows. On Windows, install it in Windows itself, outside Ubuntu.

#### Mac — Connect in Terminal

1. If Cisco Secure Client is open, press **Command + Q** to quit it completely. Closing the window with the red button can leave Cisco running.
2. Open a new Terminal window and run

   ```bash
   /opt/cisco/secureclient/bin/vpn connect vpn.ufl.edu
   ```

3. Enter your GatorLink username and password. Your password won’t appear as you type. Approve Duo promptly.
4. Wait for **Connected** before continuing to Step 3. To check the connection, run

   ```bash
   /opt/cisco/secureclient/bin/vpn state
   ```

**If you see “Connect capability is unavailable”** — Another Cisco window or Terminal session may still control the VPN. Quit Cisco from its menu bar icon, type `exit` in any other session showing `VPN>`, then retry the connect command. If you already see the usual `%` prompt, that session has exited. Leave the Cisco app closed while connecting.

If Duo times out, rerun the connect command and check your phone. If the CycleScope launcher stopped waiting for Orange, rerun Step 4 once the VPN connects.

#### Windows — Connect before opening Ubuntu

Open **Cisco Secure Client** from the Start menu. Select **GatorLink VPN** or enter `vpn.ufl.edu`, click **Connect**, enter your GatorLink credentials and approve Duo. Wait for **Connected** before continuing to Step 3.

**Keep the VPN connected while using Orange.** See [UF’s VPN connection guide](https://it.ufl.edu/infrastructure/network-infrastructure/vpn/cisco-secure-vpn-operations-guide/) for more help.

### Step 3 — Connect to UF Orange

- **Mac** — Continue to Step 4. If Finder opens, sign in to `smb://smb.rc.ufl.edu/orange/xiangyan`.
- **Windows** — Map `\\smb.rc.ufl.edu\orange` to drive **O:** in File Explorer. Open VS Code in Ubuntu and confirm the team folder is visible at `/mnt/o/xiangyan`.

<details>
<summary>Windows only — If drive O: is missing in Ubuntu</summary>

Run this in Ubuntu with a WSL administrator account.

```bash
sudo mkdir -p /mnt/o && sudo mount -t drvfs O: /mnt/o
```

</details>

### Step 4 — Start CycleScope

In VS Code, choose **Terminal → New Terminal**. From the **objectDetect** folder, run

```bash
bash cyclescope/start-team.sh
```

Enter your HiPerGator username the first time and complete any sign-in or Duo prompts. Keep the terminal open. When [localhost:5174](http://localhost:5174) opens, check for **Shared · Orange** before editing. If you see **Local workspace**, reconnect Orange and rerun the launcher.

**GPU processing** requires localhost even when the shared site is active. Use your own account to submit or cancel your jobs. If only HiPerGator disconnects on localhost, open a second terminal and run `bash cyclescope/connect_hipergator.sh`.

**If you see Conflict or Disconnected**, keep the tab open and click the save indicator to download any failed edit. Reconnect and check the latest recording before reapplying changes.
