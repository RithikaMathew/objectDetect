# CycleScope shared review on HiPerGator Orange

**Setup is pending until the team library has been copied and verified.** A mounted [UF Orange share](https://docs.rc.ufl.edu/data_transfer/samba_access/) is required on each computer. Connect to campus networking or the UF VPN first. Use the same CycleScope release and timing configuration on all computers.

## Coordinator, once

1. In Finder choose **Go → Connect to Server** and open `smb://smb.rc.ufl.edu/orange/xiangyan`. For a group still on the previous UF storage system use `smb://exasmb.rc.ufl.edu/orange/xiangyan`. Verify the group’s access controls, remaining quota and permissions for other team members. Use an approved team location with enough space for the copied data and revision history.
2. Pause reviewers and stop the public sharing terminal and local editors. Back up the library. In the repository root, run the following command once. Adjust the mounted path if necessary.

```bash
cyclescope/.venv/bin/python cyclescope/scripts/orange.py seed /Volumes/orange/xiangyan
```

The seed copies ready job states, local videos and playback timing files to `cyclescope-review-v1`, checks hashes and writes a readiness marker. It leaves the source untouched. Interrupted copies can resume if source files are unchanged. If a file changed, preserve the unfinished copy and resolve it before retrying. A leftover lock after a crash requires checking that no other client is writing.

## Each additional teammate, once

Mount the same group share. After installing CycleScope dependencies, run this in the repository root. On Windows use the path to the mapped Orange share mounted in WSL.

```bash
cyclescope/.venv/bin/python cyclescope/scripts/orange.py join /Volumes/orange/xiangyan
```

## Every review session

Connect the Orange drive and run `bash cyclescope/start-team.sh`. Look for **Shared library · HiPerGator Orange** on [localhost:5174](http://localhost:5174). Each teammate runs their own website. Leave the old local library and public link closed for edits. If a teammate edits the same job, reload and reapply your change after a conflict. Confirm changes on a second computer before directing the team to the shared library.

The shared workspace covers ready job state including boxes, contacts, speed decisions and saved analysis. Videos without a local original need an accessible remote copy and matching hash. Downloads use the signed-in member’s SSH session and a local cache. The library cannot reconstruct missing media. Queues, uploads, historical results, separate research studies and global configuration are outside this migration. The seed is a one-time import. Later local jobs and edits do not automatically enter Orange.

Versions of replaced state files live in `history/<job-id>/` as compressed JSON. Keep independent backups. The history shares the same storage and consumes quota.
