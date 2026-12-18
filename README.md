# CycleScope

CycleScope helps reviewers count cyclists, estimate speeds, map facility use and inspect potential traffic conflicts in fixed-camera video. It combines RT-DETR detections, ByteTrack trajectories and X-CLIP classification with human review.

[Technical manual and research report, edition 3 (PDF)](technical/v3/CycleScope-v3.pdf) · [Team setup](CycleScope-Getting-Started.md) · [Revision history](technical/v3/CHANGES.md)

## Open CycleScope

Follow the [team setup guide](CycleScope-Getting-Started.md) to connect your own computer to UF Orange. Open the team checkout in VS Code and run

```bash
bash cyclescope/start-team.sh
```

Check for **Shared · Orange** at [localhost:5174](http://localhost:5174). The library works while other team computers are off. Reload an open recording to see someone else's saved changes. Use your own HiPerGator credentials for processing. Tailscale is optional for hosting the authenticated [review site](https://cyclescope-review.tail130b41.ts.net/).

## Research results

The [report](technical/v2/CycleScope-v2.pdf) opens with a one-page summary. Part I covers the application and network architecture. Part II explains the evaluation design and results. The appendices document uncertainty, missing identities, model training and recovery audits.

| Evaluation | Finding |
| --- | --- |
| Cyclist identification | Across 153 reviewed videos, agreement with assisted review was 51.8% precision, 89.1% recall and 65.5% F1. |
| [Speed estimation](technical/v2/tables/speed_summary.csv) | On 34 retrospective test riders, ResNet18 returned 22 speeds with 0.902 mph mean absolute error. Pose returned 15 with 0.570 mph error. Only one rider had predictions from all eight methods. |
| [Classification pilot](reports/anchor_pilot/classification.md) | A classifier using frozen X-CLIP features classified 125 of 131 selected tracks correctly when each location was evaluated separately on a model fitted to the other sites. |
| [Automatic box recovery](reports/anchor_pilot/README.md) | Bidirectional tracking proposed matches for 26 of 29 missing boxes. Identity accuracy and time saved still need evaluation. |
| [Road segmentation](reports/road_iou/README.md) | Automatic polygons averaged 50.4% intersection over union across 17 labeled camera–facility pairs. |
| [Independent homography](experiments/trajectory_review/README.md) | Strict trajectory fits returned 140 of 162 speeds. Shorter fits raised coverage to 151, including estimates flagged for review. Trajectories can include human corrections. |

Compare speed error against **the same riders' manual speeds**. At Rinehart, Track-Based averaged 0.27 mph above the workbook facility mean but 1.45 mph below the manual speeds of the seven riders it measured.

The classification and automatic recovery pilots remain separate from production. The saved review history cannot establish error reduction per minute of reviewer effort.

## Rebuild the report

From the repository root, compile the [LaTeX source](technical/v2/CycleScope-v2.tex) with Tectonic. The included tables are sufficient.

```bash
tectonic technical/v2/CycleScope-v2.tex
```

To regenerate the tables first, run `cyclescope/.venv/bin/python technical/v2/build_tables.py`. This optional step requires NumPy and the local research archives, including frozen predictions. It reads saved outputs without running inference or training models. See the [table generator](technical/v2/build_tables.py) and [research audit](reports/cyclescope_research/evidence.json).

## Repository map

- `cyclescope/` contains the React frontend, FastAPI backend, launchers and workspace configuration.
- `vision3/`, `pipeline/`, `tools/` and `slurm/` contain inference and research workflows.
- `experiments/` and `reports/` contain study code, evaluations and the [clearance packet index](reports/clearance_pilot/final_review_20261109/START_HERE.md).
- `Bike Lane Study Counts/`, `data/` and `manual/` contain reference data and annotations.

The [previous 44-page edition](technical/CycleScope.pdf) remains available. Earlier project documentation is preserved in Git revision `e77aab76bbc1329202a455bbadba35d4df65d3f5`.
