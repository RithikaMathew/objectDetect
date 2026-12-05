# CycleScope: Publication Planning Notes

Date of discussion: 3 December 2026
Based on: `CycleScope.tex` (technical manual dated 2 Dec 2026) and `README.md`.

---

## 1. The question

Professor asked how CycleScope can become a research paper, and whether it can be called "AI in the loop". The concern: the system relies on a lot of human intervention, so "AI in the loop" seems to undersell it.

### Naming
- The label matters less than the measured effort. Reviewers will ask: how much did the human have to fix, and what did that buy?
- Most honest description: **"AI-assisted, human-verified measurement"**.
- "Human-in-the-loop" fits when the human corrects and has the final say. "AI-in-the-loop" usually implies the AI is auxiliary.
- Turn heavy human intervention into the **measured result** (effort vs. accuracy), not something to hide.

---

## 2. Current project facts

### Pipeline (from the manual)
- RT-DETR-L fine-tuned frame detector, ByteTrack tracking, pretrained X-CLIP (`microsoft/xclip-base-patch32`, not fine-tuned) with four text prompts, then rule-based class fusion (no learned blend).
- Human review: add missed objects, change boxes or classes, delete, merge. Original model output and human edits are stored separately, with hashes.
- Speed: two yellow lines in image space plus a workbook-supplied physical distance, giving average speed through the gate.
- Count comparison against manual counts and a speed sheet in Excel.

### Study setup (from you)
- Manual counts by Mike Wilson, covering exactly the same videos and windows as the pipeline.
- Videos reviewed: **13, 52 and 88** at three sites (153 total).
- Detector train/validation frames came from different videos, but the same detector/camera source.
- One reviewer only (you). A review takes roughly 5 to 8 minutes per video, depending on objects detected. At 153 videos that is about 13 to 20 hours of review.
- Excel manual speed sheet is from the same sites and time windows. You have the group average, not per-cyclist speeds.
- TTC/PET: set aside for now (not verified).
- Scope is **cyclist-only**, so per-class AP is not the headline metric.
- Professor wants insights and some kind of agentic AI system. No target venue or deadline.

### Key numbers in the manual
- Deployed checkpoint validation: precision 0.665, recall 0.681, mAP50 0.621, mAP50-95 0.532 (all classes, validation, not held-out test).
- Historical Colonial comparison on 21 labeled cases: detector-side label agreed on 16, weighted X-CLIP on 14 (development figures only).
- West Orange assisted agreement: 65 TP, 64 FP, 7 FN. That is about **0.50 precision, 0.90 recall, 0.65 F1**. The AI finds nearly everyone, and humans mostly delete false cyclists. (Assisted agreement, not independent detector accuracy.)
- West Orange speed: N = 71 usable reviewed speeds; Excel counted 75 cyclists; separate speed sheet had 25 measurements.

---

## 3. Weaknesses reviewers will notice

1. No held-out detector test set and no per-class AP in the checkpoint record.
2. Train/eval on different videos but the same camera source (in-distribution). Fix: leave-one-site-out testing, or state it as within-camera.
3. Only 3 sites and one reviewer: no inter-rater agreement.
4. Manual counts are a reference, not perfect truth. Say "agreement with manual count"; ideally have a second count on a subset.
5. Review time is estimated; start logging actual time per video.
6. X-CLIP is zero-shot with four prompts; fusion rules (0.8 / 2.0 body-heights/s, 15% veto, etc.) are hand-tuned.
7. Speed has no per-rider ground truth. Group-level comparison is valid, but report median, spread or histogram, sample sizes for both sides, and a confidence interval on the difference. State that riders and periods may differ.

---

## 4. Where the novelty can be (plain language)

The components (RT-DETR, ByteTrack, X-CLIP) are off-the-shelf. The novelty is in the combination and the evaluation:

1. **Keeping AI output and human fixes separate**, so you can say exactly how often the AI was wrong.
2. **Measuring the cost of being right**: minutes of review per video hour versus count error.
3. **Validation against real study data** (manual counts and speed records at real sites).
4. **Speed from ordinary cameras** with two lines and a known distance, with timing bounds.
5. **A system that improves from review** (learned fusion trained on corrections). This best earns the "human-in-the-loop" name.

Caveat: I did not do an exhaustive search for prior cyclist-counting work using these methods. A proper literature search is needed before claiming novelty.

---

## 5. Research directions

### Idea 0: Effort vs. accuracy of AI-assisted counting (cheapest, do first)
- Compare count error vs. Mike's counts for: raw AI, partially reviewed, fully reviewed.
- Report edits per video-hour (from your edit audit: additions, removals, merges, relabels), review time, and a review-budget curve.
- Two-reviewer agreement (Cohen's kappa) on a subset.

### Idea A: Statistically valid counts from partial review
- Prediction-powered inference (PPI): combine a small reviewed sample with many AI predictions to get valid, tighter confidence intervals.
- Per video, AI error = AI count minus true count. Estimate the mean error from a reviewed sample, correct the AI total for unreviewed videos, and report a confidence interval.
- Better AI means a narrower interval for the same effort.
- Active statistical inference: put review effort where the AI is most uncertain.
- **Experiment you can run now**: pretend you reviewed only 20, 40 or 60 of the 153 videos and plot error and interval width vs. videos reviewed. Compare random, by-site, and uncertainty-based selection.

### Idea B: Guarantee on missed cyclists (conformal risk control)
- Choose a score threshold so the expected fraction of real cyclists missed is at most a target (for example 5%).
- Humans review only the tracks above the threshold. This directly targets the false-positive problem.

### Idea C: Speed error analysis
- Speed = distance / time difference measured in whole frames, so relative error is largest for fast riders.
- Derive error propagation from timing and distance error; show that averaging speeds is biased (reciprocal of time).
- Use an equivalence test against the Excel sheet instead of "no difference found".

### Idea D: Better baselines
- Compare against other current detectors, other trackers, and a fine-tuned video classifier or zero-shot vision-language model in place of X-CLIP. Add e-bike/scooter categories only if labels support it.

### Idea E (earlier, set aside): Error propagation to TTC/PET
- Compare TTC/PET computed from raw tracks vs. reviewed tracks. Parked until the interaction metrics are verified.

---

## 6. Agentic AI options (professor's request)

Pick something where the agent makes decisions that save measurable effort.

1. **Triage agent (recommended).** Scores each track or video for how likely it is wrong (detector votes, X-CLIP probabilities, speed, track length), sorts what you review, and explains why. Measure review minutes saved for the same count accuracy. Pair with Ideas A and B.
2. **Reviewing agent with a vision-language model.** For ambiguous tracks, looks at a few crops or a short clip and proposes cyclist / not cyclist with a reason. Measure agreement with you and with X-CLIP, and how often you override it.
3. **Study-level workflow agent.** Picks videos, queues GPU jobs, flags failures, compares counts with Mike's, writes reports. Useful engineering, weaker as research.

---

## 7. How researchers find a mathematical angle

1. Find the pain in your own workflow (here: 13 to 20 hours of review).
2. Turn it into a question with a number in it ("how few videos can I review and still trust the count, with a stated error bar?").
3. Find an existing mathematical tool for that kind of question, and show it works on real data with the adaptations your setting needs. Most applied papers use existing theory rather than a new theorem. If theory is wanted, adaptive allocation of review effort is where to go deeper.

---

That clarification matters, because it shows where AI could replace the human and where it can't yet. The marking task is well defined (the frame where the front tire touches each line), you already have labeled examples of it, and the error is measurable in frames.

**Why the current system gets it wrong**

From your manual, the pipeline estimates a crossing from the bottom-center of the detection box. That point is a rough stand-in for the front tire. It jitters from frame to frame, shifts when the box shape changes, and breaks completely when ByteTrack swaps or splits an ID. So the weak link is where the tire touches the line, not whether a cyclist was detected.

**How AI could help, from most to least realistic**

1. **Learn from your own clicks.** Every time you mark a front-tire contact, you create a labeled example: this frame, this pixel. A small model could be trained on those to predict the tire contact point, or even to predict the crossing frame directly from a short strip of frames around the line. You have clicks on many of the 153 videos, so you may already have a usable training set. The finding to report is how often the AI lands within one frame of your mark.

2. **Better tracking and smoothing.** A newer tracker with appearance matching, or point tracking from the box, would reduce ID switches. You can also fit a smooth path through the contact points instead of linearly interpolating between two frames, and solve for the crossing time. That makes the crossing time less jumpy and gives you an uncertainty value for each crossing.

3. **Confidence triage.** Your manual already has warning signs for bad crossings: wide timing brackets, repeated crossings, merged tracks, coasted frames. Turn those into a score so the system only asks you to check the doubtful crossings and accepts the rest.

4. **A vision-language model as a reviewer.** An agent could zoom into the crop around the line and pick the touch frame. I'd treat this as a baseline to test, not the main plan, because these models are usually imprecise about exact frames and pixels. I'd expect a small trained model (idea 1) to beat it, but that comparison is itself a result.

An agent that decides when to trust the automatic estimate, when to zoom in, and when to ask you is a natural fit here. It could be your agentic system, and the measurement is concrete.

**The experiment this gives you**

For each line crossing, compare the AI's estimate to your marked frame. Report the error in frames (mean and median), the share within ±1 frame, and what that does to speed (error in mph and in the group average). Then show how many crossings you could skip checking while keeping the speed error small. That replaces "I do a lot of manual work" with "this much of it can be automated, and here is the cost."

One caution: your manual says manual marks override automatic ones. Make sure you keep the original automatic estimate alongside each mark, since that pair is exactly what this experiment needs.

I'd also test the calibrated-homography route as a comparison. It measures speed from the whole trajectory instead of two crossing frames, so a single bad frame matters less.

One question that decides the plan: for most cyclists, is the automatic crossing already close and you only nudge it, or do you mark both points from scratch? If it's mostly nudging, triage is the main contribution. If it's mostly from scratch, the tire-contact model is.

## 8. Suggested next steps

1. Review more sites if possible so there are more than three.
2. Get a second reviewer on a subset of videos, and log actual review time per video.
3. Compute count error: raw pipeline vs. Mike, then reviewed vs. Mike. This is the first result.
4. Run the subsampling simulation (Idea A) on the 153 videos. Needed per video: site, AI count, reviewed count, Mike's count, review time, and track-level confidence features.
5. Run leave-one-site-out evaluation.
6. Build the triage score, then test Idea B on top of it.
7. Do a literature search to confirm the novelty claim before writing.
8. Ask your professor which audience they want (transportation safety journal, ITS conference, or an interactive-ML/HCI venue).

Open questions still pending from earlier: none required, but the most useful to settle are whether the Excel speed sheet matches rider populations and how many videos per site are within the same camera view.

---

## 9. References found during the discussion

- Liu, Saunier, Bilodeau (2025). *How good are deep learning methods for automated road safety analysis using video data? An experimental study.* https://arxiv.org/abs/2503.09807
- *Video analysis for surrogate measures of safety: Is deep learning good enough?* https://trid.trb.org/View/2681780
- *Dynamic data-driven speed measurement and safety evaluation at signalised intersections* (YOLOv11 + Deep SORT). https://trid.trb.org/View/2704081
- Vondrick and Ramanan (2011). *Video Annotation and Tracking with Active Learning.* https://neurips.cc/virtual/2011/poster/2854
- *Efficient video annotation with visual interpolation and frame selection guidance.* https://arxiv.org/abs/2012.12554
- *FOCAL: A Cost-Aware Video Dataset for Active Learning.* https://arxiv.org/abs/2311.10591
- Einbinder, Ringel, Romano. *Semi-Supervised Risk Control via Prediction-Powered Inference.* https://arxiv.org/abs/2412.11174
- *Active Multiple-Prediction-Powered Inference (AM-PPI).* https://arxiv.org/abs/2605.08429
- Ye and Lyu. *Allocating Human Oversight in AI-Enabled Analytics.* https://arxiv.org/abs/2604.12497
- *Cost-Sensitive Conformal Prediction and Human-in-the-Loop Abstention.* https://arxiv.org/abs/2607.27143
- Foundational (not retrieved in this session, verify before citing): Angelopoulos et al., prediction-powered inference (2023); conformal risk control (Angelopoulos et al.).

