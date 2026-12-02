# Video storage and professor access

## Current implementation (November 27, 2026)

Original archive and GPU job videos remain on HiPerGator. For remote-source jobs,
completion retrieves results/evidence and actual media timestamps, rather than the
video. First playback downloads the exact inference input and checks its SHA-256.
Subsequent playback supports HTTP Range requests from the local copy. This first
open can take time; this is download-on-demand, not progressive remote streaming.
No lower-resolution proxy is substituted: bounding boxes, clicks and frame timing
retain their original coordinates. Calculations and annotations are unchanged.
If remote timestamp extraction yields no usable timestamps, the worker downloads
the clip to preserve the existing timestamp-dependent analysis path.

`CYCLESCOPE_VIDEO_CACHE_GB=8` sets the default soft cache limit. Eviction removes
only newly managed, hash-verified video copies unused for at least one hour.
Pinned, recently accessed, original uploaded and pre-existing videos are protected;
therefore usage can exceed the limit. Results, annotations, snapshots, evidence,
merge histories and speed corrections are never evicted. No existing videos were
removed or adopted into the disposable cache. Mac uploads are still retained.

Video Library → **Keep offline** downloads/pins a clip. Release removes its pin,
not its annotations. Offline review still requires the local API and frontend to
run, and the review page/data to load while available. This is not a browser PWA;
professor reviews on a remote server are not available offline on your Mac.

HiPerGator-only footage needs a working server-side SSH/Duo session for an uncached
clip. A professor does not receive SSH credentials, but expired authentication will
prevent that download. Do not use an unattended password or copy private SSH keys
into this repository. Already cached videos continue working independently of SSH.

## Recommended public architecture

Use an **always-on application host with HTTPS**, a persistent data volume, and
protected video storage. Keep HiPerGator for GPU processing and the original
archive. A laptop-hosted tunnel stops serving when the laptop is off, and a Slurm
web allocation ends at its wall-time limit. Neither is a durable public deployment.

For dependable professor access, stage the selected review clips onto the
application host ahead of the review and pin them. This avoids live Duo dependence.
A later object-storage integration can serve private signed video URLs; it is NOT
implemented here. Hosting a static frontend alone does not provide the API,
annotations or videos. Do not expose HiPerGator login-node services to the Internet.

Cloudflare Access can protect a self-hosted app, but its Tunnel routing documentation
says serving video/large files through Free/Pro/Business plans requires a specific
paid service. Do not assume a free tunnel provides unrestricted video hosting.
Use direct HTTPS from an approved university/other server, or a separately approved
video service. Verify host capacity and costs before selecting a provider.
References:
- https://developers.cloudflare.com/cloudflare-one/setup/secure-private-apps/private-web-app/
- https://developers.cloudflare.com/tunnel/concepts/routing/

## Prepared server startup (not yet deployed)

1. Obtain an always-on server and hostname; point DNS at it. Install Python, Node,
   FFmpeg and Caddy. Clone this repo, create `cyclescope/.venv`, install
   `cyclescope/requirements.txt`, and build with `npm ci --prefix cyclescope/frontend`
   then `npm run build --prefix cyclescope/frontend`.
2. Copy `cyclescope/data/jobs` AND supporting study data/reports/configuration to
   persistent storage using a consistent backup taken while edits/workers are
   paused. Original data files excluded from Git do not appear after a clone.
   Use one authoritative shared workspace; do not let Mac and server independently
   overwrite each other's annotations. Keep a backup before switching writers.
3. Set `DATA_DIR` to the persistent job directory if relocated. The repository and
   supporting evidence must keep their expected relative structure. Pin/cache the
   clips your professor will review. Archive/GPU connectivity is configured only
   on the server; never share local SSH material through Git.
4. In a private server shell, run:

   ```sh
   read -rs -p 'Reviewer password (16+ characters): ' CYCLESCOPE_ACCESS_PASSWORD
   export CYCLESCOPE_ACCESS_PASSWORD
   export CYCLESCOPE_ACCESS_USER=reviewer
   bash cyclescope/deploy/start-public.sh
   ```

   This is Bash syntax. The launcher binds to loopback and refuses public mode
   without a password of at least 16 characters. Use a private service environment
   for persistent operation rather than leaving a terminal session as the service.
5. Start the HTTPS reverse proxy in another server terminal:

   ```sh
   export CYCLESCOPE_DOMAIN=your.actual.hostname
   caddy run --config cyclescope/deploy/Caddyfile --adapter caddyfile
   ```

   The server administrator must configure permissions to bind ports 80/443. Only expose HTTPS/HTTP through the server firewall,
   not port 8000. Caddy obtains TLS for a properly configured public hostname.
   Do not send the Basic-auth password over plain HTTP.
6. Share the HTTPS URL and reviewer login privately. This login currently grants
   shared editing access, including delete; it is not a per-person role or audit
   identity. Do not share it publicly. All API routes, media, exports and the
   frontend are protected by the same login.

Run only ONE API process: file-based state currently uses process-local locks.
A database/per-user roles and robust concurrent edit control remain necessary
before expanding beyond a small shared review workspace. Keep routine backups.
No cloud account, DNS, public URL, database or server was provisioned by this change.
