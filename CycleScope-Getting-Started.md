# CycleScope for Professor Yan

## First time

### Mac · Install Homebrew once

1. Press **Command + Space**, type **Terminal**, and press **Return**.
2. Type `brew --version` and press **Return**. If you see a version number, skip to **Download CycleScope**.
3. If you see “command not found,” copy this [official Homebrew command](https://brew.sh/), paste it with **Command + V**, and press **Return**.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

4. Enter your **Mac password** if asked. Nothing appears while you type. Press **Return** to continue and allow Apple’s Command Line Tools to install if prompted.
5. When installation finishes, find **Next steps** in Terminal. Copy and run the commands shown there to add Homebrew to your PATH.
6. Run `brew --version` again. Once you see a version number, continue to **Download CycleScope**.

### Windows

Open [Ubuntu 24.04 in WSL](https://learn.microsoft.com/en-us/windows/wsl/install). If Git is missing, run `sudo apt update && sudo apt install -y git`.

### Download CycleScope

Copy and paste this block into Terminal or Ubuntu.

```bash
cd ~
git clone --branch speed --single-branch https://github.com/RithikaMathew/objectDetect.git &&
bash ~/objectDetect/cyclescope/start-xiangyan.sh
```

Allow several minutes for installation. Sign in to UF as **xiangyan** and approve Duo.

Leave the window open. Go to [CycleScope](http://localhost:5173) → **Analyze** → **Check connection**. Look for **HiPerGator: Connected**.

## Every time after that

```bash
bash ~/objectDetect/cyclescope/start-xiangyan.sh
```

Approve Duo if prompted and open [CycleScope](http://localhost:5173). Press **Ctrl+C** in the terminal to stop.

Your local library starts empty. Use Rithika’s shared link to review her existing videos.
