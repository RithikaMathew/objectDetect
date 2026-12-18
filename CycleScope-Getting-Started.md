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

## Option 2 — Localhost

You can review videos on your own computer even when Rithika’s Mac is off. You’ll need your own HiPerGator account and read/write access to the **xiangyan** Orange folder. No Tailscale installation is required.

### Step 1 — Set up VS Code once

Install [VS Code](https://code.visualstudio.com/download) and [Git](https://git-scm.com/downloads). On Mac, install [Homebrew](https://brew.sh/). On Windows, use [Ubuntu in WSL](https://code.visualstudio.com/docs/remote/wsl).

In VS Code, press **Cmd+Shift+P** on Mac or **Ctrl+Shift+P** on Windows. Choose **Git: Clone**, paste `https://github.com/RithikaMathew/objectDetect.git` and open the **objectDetect** folder. Select the **homography** branch. If your checkout doesn’t include the Orange collaboration update, apply the team package using its **INSTALL.md** before continuing.

### Step 2 — Connect to the UF VPN if you’re off campus

Already on the [UF campus network](https://docs.rc.ufl.edu/data_transfer/samba_access/)? Skip to Step 3.

**One-time setup** — On [UF’s VPN page](https://it.ufl.edu/infrastructure/network-infrastructure/vpn/), choose **Download the VPN** and install **Cisco Secure Client** for Mac or Windows. On Windows, install it in Windows itself, outside Ubuntu.

**Each time you work off campus**

1. Open **Cisco Secure Client** from Applications on Mac or the Start menu on Windows.
2. Under **AnyConnect VPN**, select **GatorLink VPN** or enter `vpn.ufl.edu`. Click **Connect**.
3. Enter your GatorLink username and password. Approve the Duo request promptly.
4. Wait until Cisco shows **Connected**. Keep the VPN connected while working so CycleScope can save edits to Orange.

If Duo times out, click **Connect** again and check your phone. See [UF’s VPN connection guide](https://it.ufl.edu/infrastructure/network-infrastructure/vpn/cisco-secure-vpn-operations-guide/) for more help.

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
