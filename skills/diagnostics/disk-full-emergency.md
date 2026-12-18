---
name: disk-full-emergency
description: Diagnose and safely relieve a full Linux filesystem or inode exhaustion. Use when df reports 100%, a write fails with ENOSPC, or a service cannot create files. Collects evidence first and requires explicit approval for any cleanup.
compatibility: Requires Linux and Python 3.12+; RHEL 10 is the reference platform. Full attribution may require sudo.
---

# Disk Full Emergency

## Use when

A host or filesystem is full, inode usage is exhausted, or a service cannot
create files. Use this for the first response on one target mount.

## Do not use when

- The filesystem is corrupt or the storage device reports I/O errors. Stop and
  involve the storage or virtualization team.
- You do not know which mount is affected. Start with `df -hT` and
  `df -i`, then return here with one target.
- The real problem is slow I/O rather than capacity. Use `use-performance-triage`.

## Inputs and safety

- Target mount or path, for example `/` or `/var`.
- The service owner and an approval reference for any cleanup.
- Run from the repository root so `scripts/diagnostics/disk_detective.py` is available.
- This skill is read-only until a specific cleanup is approved. Never use a
  recursive delete, wildcard delete, `rm -rf`, or log truncation.
- Do not delete files you cannot attribute to an owner. Do not remove the
  running kernel, the last known-good kernel, active journals, or application
  data. Do not disable SELinux to make cleanup work.

## Procedure

1. **Confirm the affected mount and the pressure type.**

   ```bash
   TARGET=/var   # replace with the affected mount
   findmnt -T "$TARGET" -o TARGET,SOURCE,FSTYPE,OPTIONS
   df -hT "$TARGET"
   df -i "$TARGET"
   ```

   Record whether block usage or inode usage is full. They need different
   remediation.

2. **Collect read-only evidence.**

   ```bash
   sudo python3 scripts/diagnostics/disk_detective.py "$TARGET"
   ```

   Add `--json` if the output will be attached to an incident. The script does
   not delete anything. If it is unavailable, use `du -xhd1`, `lsof +L1`, and
   `journalctl --disk-usage`, but say that the evidence is partial.

3. **Read the largest top-level entries and the deleted-but-open section.**
   If one directory dominates, rerun the script on that path for a smaller
   view. A deleted file that a process still holds open consumes space until
   the process closes it.

4. **Check inode pressure separately.** `df -i` can be 100% while `df -h` is
   low. If inode usage dominates, look for directories containing many small
   files and identify their owner before acting.

5. **Choose the least risky remediation and stop for approval.** Examples,
   in order of preference:

   - Rotate or compress logs through the service's existing logrotate policy.
   - Remove package cache with `dnf clean all` only if cache removal is allowed.
   - Check `podman system df`; prune unused images, containers, or volumes only
     after confirming they are not needed.
   - Ask the service owner to restart a process holding a deleted-open file.
   - Expand the volume or add capacity with the storage owner if reclaiming
     space is not safe.

   For journald, check retention policy first. `journalctl --vacuum-size=<size>`
   is a mutation that deletes old journal entries; run it only after the log
   owner approves the new retention size. Never truncate a live log with `>`.

6. **Apply one approved action at a time.** Record the exact command, who
   approved it, and the time. If the action affects a database, cluster, or
   shared volume, stop and use that system's owner procedure.

7. **Verify before declaring recovery.**

   ```bash
   df -hT "$TARGET"
   df -i "$TARGET"
   sudo python3 scripts/diagnostics/disk_detective.py "$TARGET"
   ```

   Confirm the critical service can write again and check its recent logs. A
   successful deletion is not success if the service is still failing.

## Failure handling

- If usage does not fall, stop and re-read the deleted-open section. Ask the
  owner about snapshots, open files, and quota limits.
- If a cleanup causes a service error, stop, restore the last known-good copy
  if one exists, and escalate to the service owner.
- If there is no safe way to free space, escalate to the storage owner for
  volume expansion. Do not improvise a filesystem resize.

## Output

Report the target, before values (blocks and inodes), top consumers, the
approved action, after values, service verification, remaining risk, and any
follow-up (retention change, monitoring threshold, or capacity request).

The companion read-only tool is `scripts/diagnostics/disk_detective.py`.
