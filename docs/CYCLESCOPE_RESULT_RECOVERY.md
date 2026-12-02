# Recover completed HiPerGator results

A failed website entry does not necessarily mean GPU detection failed. On
November 29, Slurm confirmed all 140 West Orange/Rinehart jobs were COMPLETED,
but expired SSH sessions prevented some imports, and one repeated extraction
stopped on an existing provenance file.

## Result-only retry

For a submitted job whose local import failed, the review page now provides
**Retry result collection**. It calls:

```
POST /api/jobs/{id}/resume-result-import
```

The API confirms that the existing Slurm receipt is COMPLETED, saves a recovery
audit/snapshot, and queues collection without removing the receipt, resubmitting
the GPU job, resetting annotations or clearing decisions. It refuses recovery
when human corrections/merge histories are present. Already-ready clips are left
alone. Active queued/processing imports do not need another retry.

The regular **reprocess** endpoint is different and may start new GPU work; do
not use it to recover a completed job after a local file-exists error.

## Immutable evidence imports

Retried evidence extraction uses a temporary file and SHA-256 comparison. If the
same destination already contains identical bytes, it reuses them. New evidence
is installed without overwriting an existing file. If existing bytes differ,
import stops with a conflict error and preserves the original; no evidence is
silently replaced or marked valid. Each original pipeline snapshot stays append
only. File and directory names from the evidence archive still undergo path checks.

Original tracks, speeds and interaction formulas are unchanged. Ready means the
results have been collected and analyzed, not that the human review is complete.
Videos remain on demand; collecting results does not automatically download all
140 MP4 files to the Mac.

Recovery receipts/audit evidence for this batch are under
`reports/result_recovery/20261129/`. Existing jobs intentionally stopped by the
owner in older batches are excluded; they must not be restarted with this recovery.
