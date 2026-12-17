# CycleScope recovery-only comparison

The site keeps each method's existing live crossings and fills only missing ones. Archived research estimates remain separate. Full enhancement reruns methods on expanded trajectories and can move existing hits. Recovery also excludes stalled boundary tails from motion fits. The unguarded column isolates the effect of this filter. No method borrows another method's recovered times. Reference tire marks enter scoring only.

Development covers 124 speed references and 250 individual crossings across 82 videos. These descriptive results include development data used in model development. Baxter covers 38 speeds across 16 videos using cached model evidence and current geometry. Baxter was inspected while diagnosing edge stalls, so treat it as diagnostic. Original-video results will be written separately to results/baxter_fresh_summary.csv.

Each main cell gives count and mean absolute error. Speed errors use mph and crossing errors use frames. The last column compares only cases with predictions from all three configurations for that method. Its order is count, original, full, recovery. These matched subsets vary by method. The [summary CSV](results/summary.csv) includes median, 95th percentile, percentages within 1, 2 and 3 units, and separate metrics on newly covered cases.

Confidence is a support heuristic. Observed means a measured position exists at the predicted frame. Interpolated includes fractional frames and gaps within support. Extrapolated includes forward and reverse extensions. Unverified means no trajectory support. Human assistance indicates corrected trajectory inputs and does not imply manual approval of a prediction. Original detector hits retain automatic status.

## Validation

Frozen evidence reproduced 2,992 development and 912 Baxter website values including missing outputs. Live Baxter API checks matched all 912. Fresh development inference matched all 992 speed outcomes within 0.00001 mph. Two of 2,000 crossing checks differed by 0.00001864 frames for Ridge on fb2a07a08f rider 43. The [fresh check](results/dev_fresh.csv) retains both tolerance failures. An isolated keyframe edit on 64c1071e31 rider 467 triggered fresh inference. Six speeds changed, Line Strip stayed the same, and Original Box remained unavailable. Manual marks were unchanged.

The guard detects at least six near-stationary boundary boxes spanning at least 0.4 seconds following movement, in either time direction. It protects keyed tails and leaves stored boxes intact. It flagged 18 development trajectories and five Baxter trajectories. On Baxter c842626de9 rider 5, excluding 64 stalled samples changed Direction Shift from 7.34 to 18.30 mph against 17.83 mph manual. A real stop at the edge can resemble a stall. Review flagged estimates.

## Reproduction

From the repository root use cyclescope/.venv/bin/python with experiments/recovery_only/recovery_study.py --baxter, then verify.py and report.py in the same folder. live_check.py dev requires the original development videos. http_check.py reads the running API. edit_check.py uses a temporary job copy. The pending local Baxter request runs on the next successful CycleScope SSH connection, verifies SHA-256 digests, and runs live_check locally. Progress goes to cyclescope/.share/baxter-replay.log. Remove cyclescope/.share/pending-baxter.json to cancel before login.

## Development

### Complete speeds in mph

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|124|3 / 0.684|99 / 1.009|99 / 1.009|99 / 0.968|3 / 0.684 / 0.684 / 0.684|
|Track Based|124|13 / 0.779|122 / 1.053|122 / 1.054|122 / 1.020|13 / 0.779 / 0.779 / 0.779|
|Direction Shift|124|33 / 0.671|123 / 0.941|123 / 0.973|123 / 0.960|33 / 0.671 / 0.615 / 0.671|
|Ridge|124|25 / 0.656|123 / 0.952|123 / 0.953|123 / 0.953|25 / 0.656 / 0.596 / 0.656|
|Logistic|124|87 / 0.859|123 / 1.060|123 / 1.027|123 / 1.020|87 / 0.859 / 0.905 / 0.859|
|Resnet18|124|91 / 0.799|122 / 0.957|122 / 0.929|122 / 0.922|91 / 0.799 / 0.836 / 0.799|
|Line Strip|124|41 / 0.720|122 / 0.991|122 / 0.991|122 / 0.991|41 / 0.720 / 0.720 / 0.720|
|Pose|124|53 / 0.506|123 / 0.755|123 / 0.724|123 / 0.724|53 / 0.506 / 0.582 / 0.506|


### Crossings in frames

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|250|69 / 4.056|205 / 4.745|205 / 4.745|205 / 4.783|69 / 4.056 / 4.056 / 4.056|
|Track Based|250|123 / 3.974|247 / 4.906|247 / 4.904|247 / 4.957|123 / 3.974 / 3.977 / 3.974|
|Direction Shift|250|150 / 1.521|248 / 2.588|248 / 2.647|248 / 2.608|150 / 1.521 / 1.423 / 1.521|
|Ridge|250|117 / 1.480|248 / 3.559|248 / 3.579|248 / 3.579|117 / 1.480 / 1.438 / 1.480|
|Logistic|250|210 / 2.313|248 / 3.008|248 / 2.999|248 / 2.947|210 / 2.313 / 2.323 / 2.313|
|Resnet18|250|214 / 2.295|247 / 2.959|247 / 3.023|247 / 2.971|214 / 2.295 / 2.221 / 2.295|
|Line Strip|250|137 / 2.746|246 / 2.918|246 / 2.918|246 / 2.918|137 / 2.746 / 2.746 / 2.746|
|Pose|250|160 / 1.606|248 / 2.695|248 / 2.618|248 / 2.618|160 / 1.606 / 1.724 / 1.606|

## Pleasant Hill Path

### Complete speeds in mph

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|11|0 / —|10 / 0.637|10 / 0.637|10 / 0.637|0 / — / — / —|
|Track Based|11|2 / 0.664|10 / 0.715|10 / 0.715|10 / 0.715|2 / 0.664 / 0.664 / 0.664|
|Direction Shift|11|4 / 0.800|10 / 0.592|10 / 0.593|10 / 0.593|4 / 0.800 / 0.799 / 0.800|
|Ridge|11|2 / 0.974|10 / 0.764|10 / 0.742|10 / 0.742|2 / 0.974 / 1.001 / 0.974|
|Logistic|11|8 / 0.837|10 / 0.742|10 / 0.730|10 / 0.730|8 / 0.837 / 0.851 / 0.837|
|Resnet18|11|7 / 0.521|10 / 0.486|10 / 0.484|10 / 0.484|7 / 0.521 / 0.529 / 0.521|
|Line Strip|11|5 / 0.146|10 / 0.440|10 / 0.440|10 / 0.440|5 / 0.146 / 0.146 / 0.146|
|Pose|11|2 / 0.746|10 / 0.322|10 / 0.317|10 / 0.317|2 / 0.746 / 0.746 / 0.746|


### Crossings in frames

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|23|3 / 4.357|21 / 5.933|21 / 5.933|21 / 5.933|3 / 4.357 / 4.357 / 4.357|
|Track Based|23|11 / 4.473|21 / 6.033|21 / 6.033|21 / 6.033|11 / 4.473 / 4.472 / 4.473|
|Direction Shift|23|14 / 2.322|21 / 2.640|21 / 2.696|21 / 2.696|14 / 2.322 / 2.239 / 2.322|
|Ridge|23|10 / 2.308|21 / 3.920|21 / 3.959|21 / 3.959|10 / 2.308 / 2.225 / 2.308|
|Logistic|23|18 / 3.876|21 / 4.419|21 / 4.454|21 / 4.454|18 / 3.876 / 3.834 / 3.876|
|Resnet18|23|17 / 3.134|21 / 2.971|21 / 2.942|21 / 2.942|17 / 3.134 / 3.169 / 3.134|
|Line Strip|23|14 / 3.860|21 / 4.276|21 / 4.276|21 / 4.276|14 / 3.860 / 3.860 / 3.860|
|Pose|23|10 / 3.582|21 / 3.743|21 / 3.721|21 / 3.721|10 / 3.582 / 3.629 / 3.582|

## Rinehart Path

### Complete speeds in mph

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|86|0 / —|67 / 1.165|67 / 1.165|67 / 1.105|0 / — / — / —|
|Track Based|86|3 / 0.917|85 / 1.144|85 / 1.146|85 / 1.097|3 / 0.917 / 0.917 / 0.917|
|Direction Shift|86|16 / 0.737|86 / 1.019|86 / 1.040|86 / 1.022|16 / 0.737 / 0.745 / 0.737|
|Ridge|86|12 / 0.812|86 / 0.995|86 / 0.988|86 / 0.988|12 / 0.812 / 0.786 / 0.812|
|Logistic|86|61 / 0.898|86 / 1.129|86 / 1.111|86 / 1.111|61 / 0.898 / 0.926 / 0.898|
|Resnet18|86|66 / 0.910|85 / 1.033|85 / 1.005|85 / 1.005|66 / 0.910 / 0.947 / 0.910|
|Line Strip|86|27 / 0.861|85 / 1.102|85 / 1.102|85 / 1.101|27 / 0.861 / 0.861 / 0.861|
|Pose|86|38 / 0.481|86 / 0.835|86 / 0.795|86 / 0.795|38 / 0.481 / 0.588 / 0.481|


### Crossings in frames

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|172|47 / 3.887|137 / 4.494|137 / 4.494|137 / 4.552|47 / 3.887 / 3.887 / 3.887|
|Track Based|172|81 / 3.623|171 / 4.560|171 / 4.557|171 / 4.634|81 / 3.623 / 3.629 / 3.623|
|Direction Shift|172|97 / 1.170|172 / 2.285|172 / 2.309|172 / 2.252|97 / 1.170 / 1.129 / 1.170|
|Ridge|172|74 / 1.229|172 / 3.400|172 / 3.383|172 / 3.383|74 / 1.229 / 1.268 / 1.229|
|Logistic|172|147 / 2.114|172 / 2.785|172 / 2.768|172 / 2.768|147 / 2.114 / 2.134 / 2.114|
|Resnet18|172|152 / 2.056|171 / 2.590|171 / 2.615|171 / 2.615|152 / 2.056 / 2.027 / 2.056|
|Line Strip|172|96 / 2.429|170 / 2.585|170 / 2.585|170 / 2.585|96 / 2.429 / 2.429 / 2.429|
|Pose|172|114 / 1.296|172 / 2.355|172 / 2.248|172 / 2.248|114 / 1.296 / 1.457 / 1.296|

## West Orange Path

### Complete speeds in mph

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|27|3 / 0.684|22 / 0.703|22 / 0.703|22 / 0.703|3 / 0.684 / 0.684 / 0.684|
|Track Based|27|8 / 0.756|27 / 0.891|27 / 0.891|27 / 0.891|8 / 0.756 / 0.756 / 0.756|
|Direction Shift|27|13 / 0.550|27 / 0.819|27 / 0.900|27 / 0.900|13 / 0.550 / 0.399 / 0.550|
|Ridge|27|11 / 0.428|27 / 0.883|27 / 0.918|27 / 0.918|11 / 0.428 / 0.314 / 0.428|
|Logistic|27|18 / 0.739|27 / 0.957|27 / 0.871|27 / 0.839|18 / 0.739 / 0.860 / 0.739|
|Resnet18|27|18 / 0.496|27 / 0.893|27 / 0.858|27 / 0.825|18 / 0.496 / 0.549 / 0.496|
|Line Strip|27|9 / 0.615|27 / 0.847|27 / 0.847|27 / 0.847|9 / 0.615 / 0.615 / 0.615|
|Pose|27|13 / 0.543|27 / 0.658|27 / 0.647|27 / 0.647|13 / 0.543 / 0.540 / 0.543|


### Crossings in frames

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|55|19 / 4.425|47 / 4.944|47 / 4.944|47 / 4.944|19 / 4.425 / 4.425 / 4.425|
|Track Based|55|31 / 4.712|55 / 5.551|55 / 5.551|55 / 5.551|31 / 4.712 / 4.712 / 4.712|
|Direction Shift|55|39 / 2.106|55 / 3.514|55 / 3.687|55 / 3.687|39 / 2.106 / 1.862 / 2.106|
|Ridge|55|33 / 1.792|55 / 3.920|55 / 4.048|55 / 4.048|33 / 1.792 / 1.578 / 1.792|
|Logistic|55|45 / 2.337|55 / 3.166|55 / 3.168|55 / 2.934|45 / 2.337 / 2.335 / 2.337|
|Resnet18|55|45 / 2.786|55 / 4.101|55 / 4.319|55 / 4.086|45 / 2.786 / 2.520 / 2.786|
|Line Strip|55|27 / 3.296|55 / 3.428|55 / 3.428|55 / 3.428|27 / 3.296 / 3.296 / 3.296|
|Pose|55|36 / 2.037|55 / 3.356|55 / 3.354|55 / 3.354|36 / 2.037 / 2.040 / 2.037|

## Baxter

### Complete speeds in mph

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|38|5 / 0.655|24 / 3.583|24 / 3.583|25 / 2.355|5 / 0.655 / 0.655 / 0.655|
|Track Based|38|6 / 0.570|37 / 3.084|37 / 3.041|38 / 2.070|6 / 0.570 / 0.570 / 0.570|
|Direction Shift|38|10 / 0.800|38 / 0.999|38 / 0.839|38 / 0.575|10 / 0.800 / 1.093 / 0.800|
|Ridge|38|6 / 1.258|9 / 1.040|9 / 1.040|9 / 1.040|6 / 1.258 / 1.258 / 1.258|
|Logistic|38|33 / 2.511|37 / 2.666|37 / 2.666|37 / 2.363|33 / 2.511 / 2.511 / 2.511|
|Resnet18|38|33 / 2.345|38 / 2.467|38 / 2.467|38 / 2.171|33 / 2.345 / 2.345 / 2.345|
|Line Strip|38|4 / 1.998|15 / 1.513|15 / 1.513|16 / 1.437|4 / 1.998 / 1.998 / 1.998|
|Pose|38|19 / 1.187|34 / 1.817|34 / 1.817|34 / 1.463|19 / 1.187 / 1.187 / 1.187|


### Crossings in frames

|Method|Total|Original|Full|Unguarded recovery|Website recovery|Matched cases and MAEs|
|---|---:|---:|---:|---:|---:|---:|
|Original Box|76|15 / 3.438|49 / 14.669|49 / 14.669|50 / 4.711|15 / 3.438 / 3.438 / 3.438|
|Track Based|76|43 / 1.673|75 / 11.129|75 / 11.125|76 / 3.429|43 / 1.673 / 1.681 / 1.673|
|Direction Shift|76|47 / 1.798|76 / 3.107|76 / 2.799|76 / 1.834|47 / 1.798 / 2.297 / 1.798|
|Ridge|76|15 / 1.997|18 / 2.158|18 / 2.158|18 / 2.158|15 / 1.997 / 1.997 / 1.997|
|Logistic|76|71 / 2.842|75 / 6.531|75 / 6.531|75 / 3.022|71 / 2.842 / 2.842 / 2.842|
|Resnet18|76|71 / 2.635|76 / 6.234|76 / 6.234|76 / 2.786|71 / 2.635 / 2.635 / 2.635|
|Line Strip|76|20 / 1.675|31 / 2.667|31 / 2.667|32 / 2.899|20 / 1.675 / 1.675 / 1.675|
|Pose|76|53 / 2.123|68 / 6.359|68 / 6.359|68 / 2.553|53 / 2.123 / 2.123 / 2.123|
