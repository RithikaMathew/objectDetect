I've implemented HiPerGator shared-storage support in CycleScope. **The actual migration is still pending because HiPerGator is refusing SSH connections and your Orange drive isn't mounted.**

### What I've implemented

- Centralized storage under `/orange/xiangyan/cyclescope-review-v1`.
- Shared bounding boxes, manual annotations and saved analysis.
- Automatic backups of previous annotation versions.
- Protection against teammates overwriting each other's edits.
- Individual video caching.
- The same single Bash launcher for teammates.

The local storage tests and website build passed.

### What I need you to do now

1. Connect to the **UF VPN**.
2. Open Finder and press **Cmd + K**.
3. Enter:

```text
smb://smb.rc.ufl.edu/orange/xiangyan
```

4. Click **Connect** and sign in with your UF credentials.

If that fails, try UF's [alternative Orange server](https://docs.rc.ufl.edu/data_transfer/samba_access/).

```text
smb://exasmb.rc.ufl.edu/orange/xiangyan
```

**Once you're connected, tell me.** I can then verify permissions and storage capacity before migrating your library.
