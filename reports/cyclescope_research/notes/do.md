Proceed with improving coverage by standardizing input availability across all eight methodologies and implementing independent crossing recovery.

I want each methodology to have sufficient access to the original video frames, cyclist information, and timing-line geometry before concluding that a crossing cannot be detected.

Please investigate:
- Recovering missing detector observations through shared preprocessing.
- Expanding each methodology's search window independently.
- Improving cyclist isolation and crop availability.
- Recording the exact rejection reasons for classifiers and YOLO11n-Pose.

Do not use manual crossing annotations or another methodology's predicted crossing to recover individual automatic predictions.

Validate any changes using development data only. Keep Baxter separate from optimization and preserve the frozen holdout results and existing model versions.

Report before-and-after crossing accuracy, crossing coverage, speed coverage, facility-level speed agreement against Excel, and inference time. Paired manual speed errors can be included as supplementary metrics where independent references are available.

Also, do not replace the original methodologies until we establish that the proposed improvements increase coverage without significantly sacrificing accuracy.