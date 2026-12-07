# What limits tire-contact timing?

**Development, exploratory.** On development data, the learning-curve decisions were classifier_a plateau, pose_b plateau, hybrid plateau, line_strip plateau.

The combined speed score at the 90% target and ±2 mph tolerance accepted 64 of 95 riders with two automatic crossings (58 correct). This is an exploratory setting for prioritizing review. The uncertainty interval does not establish 90% reliability.

Near image edges, 28 of 49 marks lacked the original box crop. Adding fitted trajectories recovered proposals but left larger timing errors. The combined confidence score improved some ranking metrics, while the gap to the oracle leaves room to improve confidence. A single same-line edit does not separate reviewer variation from model error.

The cheapest next step is a development-only comparison of the existing direction shift and larger or temporally stacked crops, stratified by edge distance. Keep clipped and fitted-only cases in manual review. For a group mean, a probability sample of riders gives a defensible residual correction on the paired population.

The holdout stays sealed. See the [technical report](../ROUND3.md#gate-b2--learning-curves-and-speed-first-analyses) for sample sizes and intervals.
