This is much better, and the new per-rider numbers agree with the site tables: all eight overall MAEs match when recombined. But part of the page reduction comes from deleted content, which the change summary doesn't mention.

Fix first: missing material

Compared with your original .tex, I can't find these anywhere in the 44 pages:

Holdout confidence intervals, RMSE, within-2-frame rates, common-prediction tables and inference times
The missing-rider identity audit and end-to-end vs. matched-only denominators
The 0.50 threshold sweep
The frozen Direction Shift acceptance result (7/34)
The detector label export table and the annotation protocol
The before/after recovery tables. Appendix E.2 still discusses them, but they're gone.

Some cuts may be fine, but each should be deliberate. I'd restore the uncertainty estimates, matched-only denominators, annotation protocol and E.2 tables.

A finding worth bringing forward

At Rinehart, the workbook comparison makes Track-Based look close (+0.27 mph), but against the same riders' manual speeds it is −1.45 mph. Direction Shift similarly goes from +0.22 to −1.14. This shows why per-rider evaluation matters, and it deserves two sentences in Section 10 and one in the summary.

Smaller fixes

Page 5 has a doubled lead-in: "For Current Speed, using… For a frame-rate clock…"
"v19" appears in Section 11 before Appendix B explains it.
Section 10.1 is titled "Why the geometry methods reverse order" but concludes the cause isn't isolated. Try "Geometry-method ordering differs between evaluations".
The data description now sits in Appendix B.1. Move a short version into Part II.
Check the pose input size: Section 12.3 says 64 px, while Appendix C says prediction uses 128 px.

You could send this back to whatever made the edits:

Compare the revised document with the original and list every removed section, table and result. Restore holdout intervals, matched-only denominators, the annotation protocol and the Appendix E.2 tables. Fix the items above and save as a new versioned file.