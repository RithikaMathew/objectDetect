# Tire-contact timing in plain language

We used existing manual clicks to test whether CycleScope could locate a cyclist’s front tire crossing the two timing lines. The left stripe is always Line 1 and the right stripe is always Line 2. The order in which a cyclist crosses them is recorded separately.

We recovered usable crop windows for 253 of 323 clicks. One track has two clicks on the same stripe and is flagged for review. Every other click has a clear physical line assignment.

On the final holdout, the **classifier_a** method selected on development videos returned 58 of 70 crossings, with 2.41 frames of average absolute difference from the human click. Its speed calculation agreed within 0.87 mph on average across 22 rider pairs.

The review policy targeted 95% agreement within two frames. It would automate 0 of 70 final clicks. The development data did not qualify a threshold at that target.

The marks were made independently of model predictions. These results measure agreement with those marks. The study includes three existing camera sites and lacks independently measured physical speeds. See the [full report](RESULTS.md) for uncertainty intervals, model coverage, and review tradeoffs.
