# CycleScope

CycleScope reviews traffic-camera video with RT-DETR, ByteTrack, X-CLIP, and human corrections. The [technical manual](technical/CycleScope.tex) covers the exact model rules, speed and interaction calculations, data provenance, deployment, the saved-data research audit, and the proposed evaluation protocol.

The [evidence JSON](reports/cyclescope_research/evidence.json) contains the underlying research audit results.

For Professor Yan, follow the [VS Code setup guide](CycleScope-Getting-Started.md) to connect with your own HiPerGator account.

## Open or host the review

Reviewers can open the [shared review site](https://cyclescope-review.tail130b41.ts.net/) while the host is online. From the project folder on the Mac that hosts the current workspace, run these in separate terminals, starting the local app first.

    bash cyclescope/start.sh
    bash cyclescope/share.sh

The local app is at http://localhost:5173. An authorized operator can run these commands on the host. Running them on another computer starts a separate workspace unless the code, required data, dependencies, and hosting configuration have been migrated. The existing link stays tied to the configured host.

For a fresh checkout, install Python, Node.js, FFmpeg and FFprobe, then run:

    python3 -m venv cyclescope/.venv
    cyclescope/.venv/bin/python -m pip install -r cyclescope/requirements.txt
    npm ci --prefix cyclescope/frontend

Review existing results without loading model weights. For inference, provide the RT-DETR checkpoint and X-CLIP assets or use an authorized HiPerGator setup. See the technical manual for both paths.

## Files and history

- **cyclescope/** contains the app, runtime configuration, and local job states.
- **vision3/**, **pipeline/**, **tools/**, and **slurm/** contain inference and research workflows.
- **Bike Lane Study Counts/**, **data/**, **manual/**, and **reports/** contain source evidence, annotations, and historical results.
- The [clearance packet index](reports/clearance_pilot/final_review_20261109/START_HERE.md) is retained for its packaging workflow.

The superseded documentation is recoverable from Git revision **e77aab76bbc1329202a455bbadba35d4df65d3f5**. To read the prior research briefing or build the current manual, run:

    git show e77aab76bbc1329202a455bbadba35d4df65d3f5:docs/RESEARCH_BRIEFING.md
    tectonic technical/CycleScope.tex
