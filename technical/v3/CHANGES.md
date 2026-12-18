# CycleScope edition 3

The [revision index](revision-index.csv) groups all 84 headings, 42 tables, 346 table rows and remaining source passages from the 54-page manual with the editorial decisions for their line ranges. Filter by section or table number to trace a result. A missing verbatim match can also mean a move into generated tables or a rewrite. The earlier comparison below documents those distinctions.

Edition 3 keeps the restorations from Edition 2. Both Rinehart comparisons now appear in the summary and Section 10 gives the returned samples’ manual means. Each gap uses unrounded data. Section 12 and Appendix C distinguish the Pose crop, inference resize and separate ResNet18 crop. Appendix G separates identity matching from the all-method intersection. The results remain unchanged.

Build with `tectonic CycleScope-v3.tex` in this folder. Keep the inventory and rider-level data internal.

## CycleScope edition 2 — removal inventory and restoration decisions

The 44-page revision removed evidence as well as shortening explanations. This inventory compares the preceding 54-page manual (1,350 source lines) with the split 44-page edition. The versioned PDF retains the latter’s structure. It adds the missing evidence mainly in the appendices. Neither baseline was edited.

[Detailed comparison](source_inventory.csv) indexes both the 54-page original and the earlier 1,409-line Git source. It includes the original text of every section heading, paragraph, result and table row, in source order, with line numbers and exact-text matches in each subsequent edition. A changed line can represent rewording, reformatting, a move into generated data, or removal. Use the decisions below to distinguish them. The inventory is for internal review.

## Changes between the 54-page and 44-page manuals

| Original lines | Material lost, condensed or moved | Edition 2 decision |
|---|---|---|
| 1–78 | Scope paragraph and implementation details, including the local and cluster launch path. The network diagram survived. | Summary replaces the old scope. Launch provenance stays in Appendix B. |
| 79–150 | Detector checkpoint details, training settings, validation table and operating thresholds moved away from the main pipeline. Some source identifiers and optional switches were shortened. | Keep technical details in B. Explain the pipeline version in Section 11. The archived Colonial four-clip comparison remains in the inventory only. |
| 151–215 | Workbook extraction path, red marker explanation and the older calibrated trajectory script’s eligibility rules were cut from the review instructions. | Current review instructions stay in Part I. The rendering audit is in F and the independent projection analysis in Part II. The legacy script is distinct from that study. |
| 216–285 | Interaction source function lists were removed. The three-candidate pilot and agreement equations were moved. | Keep the interaction result in its sample context and agreement with the research results. Function names are in the inventory. |
| 286–338 | Storage, retrieval, cleanup, deduplication history and code map moved to appendices. | Keep B and D. No operational history is needed in the speed discussion. |
| 339–396 | Population table and archive inventory were moved. The introduction and split diagram were reordered. | Add a short data description to Part II and keep the full population table in B. |
| 397–422 | Detector export table, file-token caveats and reference construction were removed. | Restore in B, including 540 label files, 1,650 boxes, 64 cyclist boxes and five small cyclist boxes. Distinguish existing assisted review from the proposed independent protocol. |
| 423–610 | Four graphical confusion matrices became one equivalent table. Some fold and feature provenance moved. Facility sample counts and table separators were condensed. | Preserve the four confusion matrices in row form, fold counts, automatic recovery, facility and projection studies. Facility denominators are 7 road, 4 grass, 1 sidewalk, 4 path and 1 bike lane. |
| 611–652 | Earlier Colonial run comparisons, 283/285 supported gate speeds, three stable pair comparisons, facility membership and observed dwell summaries were cut. | Retain the current 153-video identification audit in the report. Preserve the earlier operating definitions and results in the inventory. They differ from the later manual and current speed populations. |
| 653–714 | The separate crossing methods part and live deployment section disappeared, including cache invalidation, registry, shared crops, exports and development asset notes. Archived ensemble notes were reduced. | Keep two main parts. Current method descriptions stay in Part II. The dated deployment details remain in the inventory. |
| 715–835 | Training audit moved to C. Fold, logistic, CNN and Pose validation tables survived. | Clarify the 64-pixel crop versus 128-pixel model input in both locations. |
| 836–855 | Earlier out-of-fold crop and pose comparison and development within-tolerance columns were removed. | Keep the primary development table in C. Both omitted tolerance columns remain in development_snapshot.csv. Earlier comparison remains in the inventory. |
| 856–890 | Two development common-prediction tables were dropped. The all-method intersection has 33 marks and 2 pairs. The five learned methods share 54 marks and 7 pairs. | Preserve every method row in the inventory only. These intersections differ from the retrospective holdout. |
| 891–918 | Historical four-method holdout tables on all 70 marks and 34 pairs and on 29 common marks and 4 pairs were removed. | Keep historical rows in the inventory. Do not mix the four-method runs with the later frozen eight-method study. |
| 919–938 | Frozen Direction Shift outcome and four crossing-only records were removed. | Restore 41/70 timings, 10/34 returned speeds and 7/34 accepted in G. Keep the four individual single-mark records in the inventory. Section 10 explains the two extra test marks. |
| 939–1014 | Run receipts and four crossing tables lost confidence intervals, RMSE, bias and within-two-frame rates. | Restore all four tables in G and add paired speed uncertainty. Hardware and playback checks remain in the inventory. |
| 1015–1079 | Four workbook comparison tables were replaced by two shorter site tables. Workbook counts, absolute and percentage gaps and the pooled prediction means were removed. | Use paired errors for inference. A retains the two sites with predictions. The complete original workbook rows remain in the inventory and evaluation CSV. Pleasant Hill returned no speeds. |
| 1080–1114 | Common eight-method crossing and speed tables disappeared. | Restore overall and site timing comparisons in G. The only common speed belongs to West Orange. Show its manual and predicted speeds together. Empty site rows and workbook percentages remain in the inventory. |
| 1115–1181 | Inference-time table, Pleasant Hill example, site composition, gate checks, eight missing identities, linked-only coverage and supplemental detection cost were removed. | Restore all in G. Distinguish identity-linked denominators from the common prediction subset. |
| 1182–1198 | Four-row threshold excerpt and loss interpretation were deleted. | Restore the complete 19-point development sweep and clarify the two different optima. |
| 1199–1279 | Rendering and the second-crossing queue moved. | Retain in F and E. |
| 1280–1333 | Both before/after tables were removed while their interpretation remained. The separate 7/34 acceptance result and distribution notes were cut. | Restore both historical tables in E.2 with a warning about later mixed exports. Restore acceptance in G. Integrate distribution guidance in Sections 5, 10 and A. |
| 1334–1350 | Build instructions changed and the bibliography moved. | Version-specific build instructions in B. |

## Earlier Git source

The earlier Git source also contained a separate-host professor tutorial, abstract, repeated pipeline overview, proposed adaptive review and tire-contact methods, proposed ablations, separate conclusion, audit commands, pending approval and historical run status, inline Python display and timing listings, and two Python entry-point tables. These were superseded before or during the 54-page revision. The inventory includes their original text and all numerical rows. They stay outside the versioned PDF to avoid mixing proposals, implementation details and completed studies.

## Rebuild and scope

Compile CycleScope-v2.tex from the edition 2 folder with Tectonic. The shipped table fragments are sufficient. Regenerating the tables requires the project archives and NumPy. The recovery tables are transcriptions of the earlier report. The timing intervals are archived. Paired speed intervals are newly calculated from existing predictions. No new holdout inference, training or annotation edits were performed.
