# HiPerGator: what is still needed

No new GPU job is needed to repair CycleScope, audit the returned inventory, display
existing workbook references, or review already processed tracks.

The fine-tuned RT-DETR `best.pt` is now present in this checkout at:
`vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt`.
CycleScope uses the existing v19 entrypoint with `--chunk-index 1` for normalized
upload filenames, the saved b4 reference rules, and compatible Supervision 0.25.
X-CLIP is a separate pretrained model, not contained in `best.pt`.

## Files to bring from HiPerGator when needed

1. **Original videos for the dates you want to process.** The Mac has an archive
   listing, not all 9,085 videos. Select/download only the source files you need.
2. **Saved numeric calibration for the same camera, resolution and recording.**
   Keep calibration JSON, reference size, measurement/method provenance and
   associated run log together. A different camera's homography cannot be reused.
   The existing learned camera scale is exploratory, not independently validated.
3. **Completed run logs and exports** if you have newer results: `_run_log.json`,
   tracks, observed person/vehicle trajectories and speed reports. They can support
   future imports without rerunning inference; this app currently processes uploads.
4. **X-CLIP cache only if local model downloads are unavailable.** If the cluster
   uses another `HF_HOME`, find the cache there rather than assuming a home path.
5. **Per-video or per-year duration export** if you want to split a combined
   multi-year archive row. Existing combined totals are already measured; do not
   estimate the split from file counts or repeat the full audit without a reason.

## Read-only checks on HiPerGator

From your Mac, enter your normal SSH authentication:

```sh
ssh rmathew1@hpg.rc.ufl.edu
```

On HiPerGator, these only locate existing files; they submit no jobs:

```sh
ls -lh /orange/xiangyan/rithika/vision/vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt
find /orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results \
  -type f -iname '*calibration*.json' -print
find "${HF_HOME:-$HOME/.cache/huggingface}/hub" \
  -maxdepth 1 -type d -name 'models--microsoft--xclip-base-patch32' -print
```

The quoted `HOME` variable above is read only; do not overwrite it.
The November 16 terminal listing confirmed these calibration files exist. For example,
copy the Colonial North manual-match calibration from your **Mac terminal**:

```sh
cd /Users/rithika/Desktop/objectDetect
mkdir -p cyclescope/data/calibrations/ADAPTIVE_SPEED_manualmatch_20261026_233356/s03_colonial_north
scp rmathew1@hpg.rc.ufl.edu:/orange/xiangyan/rithika/vision/vision3/best/test_colonial/exp_results/ADAPTIVE_SPEED_manualmatch_20261026_233356/s03_colonial_north/calibration/calibration.json \
  cyclescope/data/calibrations/ADAPTIVE_SPEED_manualmatch_20261026_233356/s03_colonial_north/calibration.json
```

This is a confirmed existing path, not a claim that this calibration is suitable
for every Colonial recording. Its contents, units, camera/resolution and method
must be checked against the selected video before use. Copying the file does not
automatically load it into CycleScope. Other locations and run variants listed in
the different site/run directories must remain separate; do not overwrite them as one `calibration.json`.

If X-CLIP was cached under the usual home cache, copy it with symlinks preserved:

```sh
mkdir -p "$HOME/.cache/huggingface/hub"
rsync -av rmathew1@hpg.rc.ufl.edu:.cache/huggingface/hub/models--microsoft--xclip-base-patch32/ \
  "$HOME/.cache/huggingface/hub/models--microsoft--xclip-base-patch32/"
```

If there are no local source videos or no valid same-camera metric calibration,
those are genuine missing inputs. Counts/speeds for unprocessed recordings remain
unavailable; no statistics are generated to fill gaps.

## Mac runtime fixes

Use `bash cyclescope/start.sh` from the repository root. It reuses a running
CycleScope API/frontend rather than launching duplicates on ports 8000/5173.
If an unrelated application owns either port, it reports that conflict without
stopping it. A failed video can be retried from its error page after the fix.

Runtime packages are pinned in `cyclescope/requirements.txt`. OpenCV is installed
once, not as overlapping GUI/headless distributions. PyAV is not required by this
OpenCV-frame pipeline; its optional video libraries can collide with OpenCV on macOS.
No bundled `.dylib` files should be renamed or deleted manually.

## Current local calibration

Downloaded successfully to `data/calibrations/colonial_north/calibration.json`.
Its `source.json` records the exact remote path and local checksum. The file has
an H matrix and support hull, with 28 car tracks / 458 boxes. It explicitly says
`learned_scale_not_independently_speed_validated` and sidewalk transfer unverified.
It has no image dimensions or measured landmark pairs; it is not automatically
loaded by the app and does not resolve the physical-clearance limitation.

## RT-DETR checkpoint transfer (only for a fresh checkout)

The checkpoint and X-CLIP cache are already available on this Mac. To restore the
checkpoint on another checkout, run from its repository root on the Mac:

```sh
mkdir -p vision3/runs/detect/finetune_runs/rtdetr_v3/weights
scp rmathew1@hpg.rc.ufl.edu:/orange/xiangyan/rithika/vision/vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt \
  vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt
```

RT-DETR weights and the pretrained `microsoft/xclip-base-patch32` cache are separate.
Model files, caches and local uploaded jobs are intentionally excluded from Git.

## GPU processing from the Mac website

This connection is now implemented. From the repository root on the Mac:

```sh
bash cyclescope/connect_hipergator.sh
bash cyclescope/start.sh
```

Complete UF login/Duo in the first command. It creates a dedicated reusable SSH
connection (`~/.ssh/cyclescope-%C`), without editing your SSH config or saving your
password. If the API was already running before this update, restart its terminal.
In **Analyze → Process videos using**, choose **HiPerGator GPU (Slurm)**, click
**Check GPU connection**, select a short clip, then process it.

The API transfers the selected MP4 only, an exact snapshot of the pipeline and its
reference profile, and a request file to a unique directory under
`/orange/xiangyan/rithika/vision/cyclescope_jobs`. Slurm requests one GPU, four CPUs,
32 GB, two hours, partition `hpg-turin`, account/QOS `xiangyan`, based on the existing
clearance launchers. Queue availability is not guaranteed. Change local settings
by copying `cyclescope/hipergator.example.json` to
`cyclescope/hipergator.local.json` (ignored by Git). `CYCLESCOPE_HPG_CONFIG` can
select another file. The default Python is the existing cluster `yolo_env/bin/python`.
No remote environment packages are automatically changed.

Inference runs only inside the allocation and fails explicitly if CUDA is absent.
The exact original scientific routines and detector settings are retained. The
API displays the Slurm ID/phase, polls every 30 seconds, and downloads tracks plus
CSV/JSON/log evidence to the local job folder. No frame-by-frame progress estimate
is invented. You can cancel a submitted GPU job in its processing page.

Remote identity and submission receipts survive API restarts and disconnected SSH
responses. Retry a connection failure to recover the same job; retry a terminal
Slurm failure starts a fresh remote attempt. Keep the Mac API running for automatic
result download. If UF authentication expires, rerun the connection command.
A remote job keeps running if your Mac disconnects. Jobs/outputs are retained on
HiPerGator for diagnosis; deleting a local review does not delete remote files.
Do not change settings or resubmit elsewhere to recover a connection failure.

A successful connection check verifies Slurm commands and Python/weight paths, not
CUDA or every Python package. Those are checked when the GPU worker runs. If a
package fails, inspect the job's `hipergator-slurm.log`; use a separate compatible
environment rather than altering the shared research environment blindly.

## Fallback: run the entire website on an allocated HiPerGator node

The frontend can be built on the Mac and served by the API as a single-port app.
Moving only the frontend does not accelerate inference; this fallback runs the
API and local processing on the GPU node too. This is a temporary allocated
session, not permanent public hosting. The app stops when its Slurm allocation ends.

On your Mac, from the repository root:

```sh
(cd cyclescope/frontend && npm run build)
cyclescope/.venv/bin/python cyclescope/scripts/hosting_bundle.py
scp /tmp/cyclescope-hosting.zip rmathew1@hpg.rc.ufl.edu:/orange/xiangyan/rithika/cyclescope-hosting.zip
ssh rmathew1@hpg.rc.ufl.edu
```

Then on HiPerGator (separate app folder; preserves the original research checkout):

```sh
mkdir -p /orange/xiangyan/rithika/cyclescope_app
cd /orange/xiangyan/rithika/cyclescope_app
/orange/xiangyan/rithika/vision/yolo_env/bin/python -m zipfile -e /orange/xiangyan/rithika/cyclescope-hosting.zip .
/orange/xiangyan/rithika/vision/yolo_env/bin/python -m venv --system-site-packages cyclescope/.venv-hpg
cyclescope/.venv-hpg/bin/python -m pip install -r cyclescope/requirements.txt
sbatch cyclescope/host_hipergator.slurm
```

The private environment inherits existing cluster Torch; CUDA is checked inside the
job. If inherited Torch is incompatible with the assigned GPU, use the compatible
cluster environment for that GPU rather than assuming a CPU wheel will work.
Use `squeue -u rmathew1` to see when the allocation starts. Read
`cyclescope-web-JOBID.log` using the numeric ID printed by `sbatch`; it prints the
actual compute-node name and complete tunnel command. In another Mac terminal,
run that printed `ssh -N -L 18000:NODE:8000 rmathew1@hpg.rc.ufl.edu` command, then
open **http://localhost:18000**. Port 18000 avoids your local frontend/API ports.
Choose **This computer (local)** in this hosted app: the computer is now the
allocated GPU node. Do not select nested HiPerGator submission from inside it.
Stop with `scancel JOBID` when finished. Saved reviews persist in the app folder.

UF references: [SSH multiplexing](https://docs.rc.ufl.edu/access/ssh_multiplexing/),
[GPU access](https://docs.rc.ufl.edu/scheduler/gpu_access/), and
[Slurm scheduling](https://docs.rc.ufl.edu/quickstart/scheduling/).

### Monitoring and retained files

Keep the Mac API running to monitor remote jobs. Restarting it resumes saved remote
submissions. An expired SSH connection can be renewed with the connection helper.
Local deletion does not delete `/orange/xiangyan/rithika/vision/cyclescope_jobs/`
folders; those retain the clip, exact code snapshot and logs for reproducibility.
Failed jobs expose the tail of their Slurm log. If remote Python dependencies are
incompatible, use a separate GPU-compatible environment and point the local
`hipergator.local.json` `python` field to its absolute Python executable; do not
modify a shared working research environment just to satisfy this app.

### Verification boundary

The Mac tests cover selected-clip dispatch, SSH/Slurm command generation, submission
receipts, reconnect/restart behavior, GPU-only enforcement, result import and UI
selection/status/cancellation. An extracted hosting archive was booted locally and
served the frontend, all 180 dashboard entries and guide sources on one port.
After UF login on November 17, real Slurm job **51705165** completed on an
**NVIDIA L4**. All 36 frames were processed and four tracks downloaded successfully.
`GPU_SMOKE_TEST.json` records the result. Pipeline-reported timing was 51.2 s versus
the prior CPU 411.1 s, but full remote wall time was 515.9 s; cold shared-filesystem
imports/startup contributed substantial overhead. The cluster and Mac dependencies
differ, and this is not a controlled pure-device or long-video throughput benchmark.
No physical measurement accuracy is established. The result is available in the
local Video library as **GPU connection test — 36 frames**.
