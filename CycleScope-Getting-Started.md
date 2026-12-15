# CycleScope team setup

## Step 1 — Download and join Tailscale (once)

1. [Download Tailscale](https://tailscale.com/download) and install it on your Mac or Windows computer.
2. [Accept your personal invitation](https://login.tailscale.com/admin/invite/mZeLrmbmfMDR2qCxtwPn11) and sign in with your own account.
3. Open Tailscale, select the team network and connect. You can do this even when Rithika’s Mac is off.

The invitation works once. If it’s already been used, ask Rithika for a new one.

## Step 2 — Open the GitHub project in VS Code (once)

1. Install [VS Code](https://code.visualstudio.com/download) and [Git](https://git-scm.com/downloads). On Mac, install [Homebrew](https://brew.sh/). On Windows, use [Ubuntu in WSL](https://code.visualstudio.com/docs/remote/wsl) and open VS Code in WSL.
2. In VS Code, press **Cmd+Shift+P** on Mac or **Ctrl+Shift+P** on Windows. Choose **Git: Clone** and paste `https://github.com/RithikaMathew/objectDetect.git`.
3. Sign in to GitHub if prompted. Choose a folder, click **Open**, then click the branch name at the bottom left and select **speed** (or **origin/speed**).

## Step 3 — Start CycleScope (every time)

Open the **objectDetect** folder in VS Code. Choose **Terminal → New Terminal** and run this command.

```bash
bash cyclescope/start-team.sh
```

Enter **only your HiPerGator username** the first time. CycleScope saves it and uses the team’s job settings automatically. The launcher checks Tailscale, connects to HiPerGator and opens [CycleScope](http://localhost:5173). Approve sign-in and Duo prompts. Keep the terminal open. Press **Ctrl+C** to stop.

**If Rithika’s Mac is off**, you can still run your own copy. Her shared library stays offline until she reconnects or another host shares a current copy. Videos and edits do not sync automatically.
