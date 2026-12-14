# CycleScope for Professor Yan

## Open the VS Code terminal

1. Open [Visual Studio Code](https://code.visualstudio.com/download).
2. In the top menu, select **Terminal → New Terminal**. A panel opens at the bottom.
3. Follow the instructions for your computer below. Run each command in that panel by pressing **Return** or **Enter**.

### Mac · Install Homebrew once

1. Type `brew --version` and press **Return**. If you see a version number, skip to **Download CycleScope**.
2. If you see “command not found,” copy this [official Homebrew command](https://brew.sh/), paste it with **Command + V**, and press **Return**.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

3. Enter your **Mac password** if asked. Nothing appears while you type. Press **Return** to continue and allow Apple’s Command Line Tools to install if prompted.
4. When installation finishes, find **Next steps** in the terminal panel. Copy and run the commands shown there to add Homebrew to your PATH.
5. Run `brew --version` again. Once you see a version number, continue to **Download CycleScope**.

### Windows

Install [Ubuntu 24.04 in WSL](https://learn.microsoft.com/en-us/windows/wsl/install) if needed. In the VS Code terminal, enter `wsl -d Ubuntu-24.04` to switch to Ubuntu. If Git is missing, run `sudo apt update && sudo apt install -y git`.

## Download CycleScope once

Paste this block into the VS Code terminal. On Windows, make sure you’re in Ubuntu first.

```bash
cd ~
git clone --branch speed --single-branch https://github.com/RithikaMathew/objectDetect.git &&
bash ~/objectDetect/cyclescope/start-xiangyan.sh
```

Allow several minutes for installation. Sign in to UF as **xiangyan** and approve Duo.

Leave VS Code running. Go to [CycleScope](http://localhost:5173) → **Analyze** → **Check connection**. Look for **HiPerGator: Connected**.

## Every time after that

In VS Code, select **Terminal → New Terminal**. On Windows, enter `wsl -d Ubuntu-24.04` first. Then run this command.

```bash
bash ~/objectDetect/cyclescope/start-xiangyan.sh
```

Approve Duo if prompted and open [CycleScope](http://localhost:5173). Press **Ctrl+C** in the terminal to stop.

Your local library starts empty. Use Rithika’s shared link to review her existing videos.
