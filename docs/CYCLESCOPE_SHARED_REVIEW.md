# Open the same CycleScope website with your professor

## Start here

Your Mac hosts the shared website. Your professor opens a browser link and saves
corrections to the SAME job files you use. There is no separate review package,
copy of the videos, new database, or annotation import/export step.

Current link: **https://cyclescope-review.tail130b41.ts.net/**

**No username or password is required**, as requested by the owner. Your professor
opens the link directly and can save corrections to the same workspace. Editing
and deleting are also available without login. Refresh to see the other person's
latest saved changes; avoid editing the same object simultaneously.

## Start sharing again later

First start your usual local website in one terminal:

```sh
bash cyclescope/start.sh
```

In another terminal, start the shared link:

```sh
bash cyclescope/share.sh
```

Leave that terminal open. It prints the HTTPS link. The sharing
launcher keeps macOS idle sleep disabled while running. Keep the Mac plugged in,
connected to the internet and its lid open; idle-sleep prevention does not make
it work while shut down or guarantee operation with the lid closed.

Stop sharing with Ctrl+C in that terminal, or from another terminal:

```sh
bash cyclescope/share.sh stop
```

Stopping sharing does not stop your normal website or GPU jobs. The private
Tailscale daemon may remain signed in so the next start does not need another
login. The sharing link is not an always-on service: after a restart/shutdown,
run the commands above again. On the initial setup the sharing session was
started by the assistant; the `stop` command also stops that session.

## How it works

Tailscale Funnel provides HTTPS to the shared entrance on local port
8765. That entrance serves the built frontend and streams API/video requests to
your existing API on port8000. There is still only ONE API process reading and
writing research states. The entrance does not start GPU workers or write a
second copy of annotations. It supports the same edit methods and video Range
requests; upstream authorization headers are not forwarded.

`cyclescope/.share/` holds private login/device state and is excluded from Git.
It is protected by owner-only directory permissions. Do not send that folder or
its device keys to anyone. Share only the URL only the website URL. `reviewer.json` currently has `login_required: false`.
Restoring login requires changing that to true and restarting sharing.

Video files stay on the Mac/HiPerGator as before. Uncached videos still need the
Mac's server-side UF/Duo session; use **Keep offline** on clips before your
professor reviews them to avoid that dependency. From this website, Keep offline
pins a video on YOUR Mac, not on your professor's computer. Professor corrections
are saved even when sharing later stops; back up the data directory normally.

This is a shared review session, not guaranteed 24/7 hosting. Funnel has provider
bandwidth limits; your Mac's upload speed also limits playback. No paid plan was
purchased. Provider plan eligibility/limits should be checked for expanded usage.
First setup used the Homebrew open-source Tailscale CLI with a private userspace
daemon, preserving the machine's DNS settings. It needed the owner's Tailscale
login and one-time Funnel enablement. Future machines need `brew install tailscale`
plus the existing CycleScope environment (`httpx` is included in requirements).

References:
- [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel)
- [Userspace mode](https://tailscale.com/docs/concepts/userspace-networking)

See [always-on hosting instructions](CYCLESCOPE_HOSTING.md) only if you later want
access while the Mac is off.
