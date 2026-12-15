# CycleScope for Professor Yan

Use your own HPG account (`xiangyan`) on your Mac. The launcher is already configured for that username.

## If installation stopped at SSH on your Mac

You can skip Homebrew and the download. Press **Command + Space**, type **Terminal**, and press **Return**. Run the [HPG login test](#test-your-hpg-login) below directly in Terminal so you can respond to SSH and Duo prompts. After you exit HPG, [restart CycleScope](#every-time-after-that) in that same window.

## Open the VS Code terminal

1. Open [Visual Studio Code](https://code.visualstudio.com/download).
2. In the top menu, select **Terminal → New Terminal**. A panel opens at the bottom.
3. Follow the instructions for your computer below. Run each command in that panel by pressing **Return** or **Enter**.

### Mac · Install Homebrew once

1. Type `brew --version` and press **Return**. If you see a version number, skip to **Test your HPG login**.
2. If you see “command not found,” copy this [official Homebrew command](https://brew.sh/), paste it with **Command + V**, and press **Return**.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

3. Enter your **Mac password** if asked. Nothing appears while you type. Press **Return** to continue and allow Apple’s Command Line Tools to install if prompted.
4. When installation finishes, find **Next steps** in the terminal panel. Copy and run the commands shown there to add Homebrew to your PATH.
5. Run `brew --version` again. Once you see a version number, continue to **Test your HPG login**.

### Windows

Install [Ubuntu 24.04 in WSL](https://learn.microsoft.com/en-us/windows/wsl/install) if needed. In the VS Code terminal, enter `wsl -d Ubuntu-24.04` to switch to Ubuntu. If Git is missing, run `sudo apt update && sudo apt install -y git`.

## Test your HPG login

Before installing CycleScope or retrying a failed login, run this command yourself in the VS Code terminal or Mac Terminal. On Windows, use Ubuntu.

```bash
ssh xiangyan@hpg.rc.ufl.edu
```

1. If SSH asks whether to trust the host, verify the fingerprint with [UF Research Computing](https://support.rc.ufl.edu/) before typing `yes`. If SSH warns that the host key has changed, stop and contact support.
2. Enter your GatorLink password and approve your Duo request if prompted. The terminal hides your password as you type.
3. Once the HPG shell opens, type `exit` and press **Return** to get back to your computer. CycleScope opens its own connection, so you may need to approve Duo again.

**Already downloaded CycleScope?** After a successful login test, skip to [Every time after that](#every-time-after-that).

### If SSH fails

- **Host key verification failed** means SSH couldn’t verify the server’s identity. Run the test interactively and follow step 1. If verification still fails, contact UF support.
- **Permission denied (publickey,keyboard-interactive)** means SSH couldn’t authenticate the login. This message alone doesn’t mean you need a new SSH key or an account change. If the direct test fails again after checking your username and completing any prompts, [ask UF support to check your HPG access](https://support.rc.ufl.edu/).
- **Direct login works but the launcher fails.** Retry the launcher in the same local terminal after exiting HPG. If it still fails, send Rithika the error text and mention that direct SSH worked. Keep passwords, Duo codes and private keys private.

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

On Mac, use Terminal or the VS Code terminal. On Windows, open a VS Code terminal and enter `wsl -d Ubuntu-24.04` first. Then run this command.

```bash
bash ~/objectDetect/cyclescope/start-xiangyan.sh
```

Approve Duo if prompted and open [CycleScope](http://localhost:5173). Press **Ctrl+C** in the terminal to stop.

Your local library starts empty. Use Rithika’s shared link to review her existing videos.
