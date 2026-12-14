# CycleScope for Professor Yan

## First time

**Mac** — Open Terminal. Install [Homebrew](https://brew.sh/) if needed. If Git prompts you to install Apple’s command line tools, finish installation and rerun the commands.

**Windows** — Open [Ubuntu 24.04 in WSL](https://learn.microsoft.com/en-us/windows/wsl/install). If Git is missing, run `sudo apt update && sudo apt install -y git`.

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
