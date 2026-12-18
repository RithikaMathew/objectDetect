Please proceed with making CycleScope fully collaborative and independent of my MacBook.

First, allow the current Orange migration to finish and verify that all 454 reviews have been transferred successfully without losing any existing annotations.

Then:

- Remove mandatory Tailscale installation from the team setup. Keep Tailscale optional for public website hosting.
- Simplify the team setup so teammates can launch CycleScope through VS Code using start-team.sh.
- Centralize road segments, yellow timing lines, camera calibration, homography drafts, research annotation sessions and other remaining local research settings in Orange.
- Address the blocked shared editing endpoints so authorized teammates can use the existing CycleScope features independently.
- Ensure the public Tailscale website uses the same Orange library instead of the old local storage.
- Add clear Saved, Saving, Disconnected and Conflict indicators.
- Prevent silent data loss, accidental overwrites and fallback to outdated local storage.
- Preserve unsaved edits during connection interruptions.
- Ensure authorized teammates can independently submit HiPerGator processing jobs and safely import results without overwriting manual annotations.

Please preserve all existing annotations, research results, configurations and historical revisions. Do not remove any existing functionality.

Finally, test the complete workflow using two independent team accounts, including a scenario where my MacBook is completely shut down.

My goal is for everyone to have the same CycleScope functionality and shared research data, regardless of whose laptop is running, without requiring Tailscale for independent local use.