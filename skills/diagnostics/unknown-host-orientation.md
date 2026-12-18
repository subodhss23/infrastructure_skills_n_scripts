---
name: unknown-host-orientation
description: Orient on an unfamiliar Linux host in the first 15 minutes using read-only evidence. Use after first login, on a borrowed host, or before an investigation; covers OS, boot, users, listeners, services, timers, mounts, capacity, and recent changes, then a handoff note.
compatibility: Linux, with RHEL 10 as the reference; standard utilities and optional repository diagnostics. Requires read authority only; stop before any mutation.
---

# Unfamiliar Host Orientation

The first job on an unknown host is to learn what it is and what it is
doing, not to "fix" it. Stay read-only, time-box the first pass, note
uncertainties, and produce a handoff note another engineer can act on.
Discovery does not authorize changes, reboots, cleanup, or a deeper scan.

## Use when / do not use when

Use on first login, a host you inherited, a temporary investigation, or
before answering a question such as "what is this machine?".

Do not use for an active compromise (use `compromised-host-triage`), a
latency incident (use `use-performance-triage`), or as authorization for
penetration testing. If you see signs of compromise, stop collecting broad
data and call the security owner.

## Inputs and preconditions

- Hostname/IP, how you reached it, account, purpose, owner (if known), and
  the time and timezone of the login.
- Read-only expectation or access; record if you only have partial
  permissions. Do not use `sudo` merely to make an inventory complete.
- Whether it is production and who authorized the session.
- The repository diagnostics `scripts/diagnostics/what_listens.py`,
  `scripts/diagnostics/disk_detective.py`, and `scripts/diagnostics/systemd_unit_explainer.py`
  are optional read-only helpers when their prerequisites exist.

## Procedure

1. **Write the session header.** Record hostname, login time, current user,
   source address, purpose, and who authorized access. Confirm you are on
   the intended host (`hostname -f`, `cat /etc/machine-id`) before treating
   the output as evidence. Note if hostname and identity disagree.

2. **Inventory OS, hardware, and boot.** Run `cat /etc/os-release`,
   `uname -a`, `uptime`, `timedatectl`, `systemd-detect-virt`, `lscpu` (or
   `nproc`), `free -h`, `lsblk -f`, and `findmnt --verify`. Read the boot
   command line (`cat /proc/cmdline`) and whether Secure Boot is on where
   available. Record the last boot time and any kdump/panic indicator.

3. **Inventory users and access.** Check UID-0 accounts from `/etc/passwd`,
   `who`/`loginctl list-sessions`, logged-in users, and recent login history.
   Look at `/etc/sudoers`, `/etc/sudoers.d`, `sudo -l` if allowed, group
   membership, and SSH `authorized_keys` metadata. Fingerprint keys; do not
   print key material/secrets. You do not need to modify access to describe
   it.

4. **Inventory listeners and network.** Use
   `python3 scripts/diagnostics/what_listens.py` if `/proc` is available; otherwise
   `ss -lntup` and `ss -tnp` (with the needed permissions). Record
   `ip -br addr`, `ip route`, `cat /etc/resolv.conf` (or the resolver
   manager's status), and firewall state if readable. Note which listeners
   are externally bound and which network zone applies, without scanning
   other hosts.

5. **Inventory services, timers, and workloads.** List running and failed
   units (`systemctl list-units --type=service --state=running`,
   `systemctl --failed`), enabled unit files, cron/systemd timers, and
   container workloads (`podman ps`, `kubectl get pods` only if you are on
   a Kubernetes node with access). For a specific unit use
   `python3 scripts/diagnostics/systemd_unit_explainer.py <unit>` to see the effective
   source. Check `/etc/systemd/system` drop-ins rather than editing them.

6. **Inventory storage and capacity.** Inspect mounts, filesystem usage and
   inode use (`df -h`, `df -i`), large directories by safe `du` where
   permitted, and any backup/storage agents. If capacity is already
   critical, do not spend the first 15 minutes cleaning it; record the
   evidence and escalate. Use `scripts/diagnostics/disk_detective.py` only if a full
   filesystem is the immediate question.

7. **Look at provenance and recent change.** Read package repository list
   and recently installed packages (`dnf repolist`, `rpm -qa --last` where
   available), boot time history, last logins, recent journal errors, and
   any change ticket or Git deployment markers visible locally. Note
   unmanaged packages, binaries, or config sources you cannot attribute;
   do not delete them or run unknown scripts.

8. **Stop and write the handoff.** Do not install tools, restart services,
   change permissions, or clean files. List facts, inferences, unknowns,
   and the top three questions/checks for the host owner. Include the
   commands you could not run due to permissions or missing tools. End
   with "read-only; no changes made" and name what was not covered.

## Verification

The orientation is complete when the handoff note identifies the host,
OS/kernel/boot state, purpose/owner if known, users and access surface,
network/listeners, services/timers, mounts/capacity, and recent changes;
each claim has a command/source; and no mutation was made. An unverified
statement is labeled as such. Missing access or tools are recorded, not
filled in by guess.

## Failure handling

- **Host identity disagrees or you are unsure of scope:** stop and confirm
  with the owner. Do not explore another machine.
- **You see signs of compromise:** stop broad collection, preserve what you
  have, and contact the security incident owner; do not clean up.
- **A command needs missing privileges or a package:** record the gap. Do
  not install or escalate unless explicitly authorized.
- **A service is failing or disk is full:** do not fix it during orientation;
  hand off the specific evidence to the responsible skill/owner.
- **Command output contains secrets:** do not copy it into notes; redact and
  record only the finding that a secret is present.

## Output

Provide a one-page handoff:

1. Host identity, session context, owner/purpose, and boot/kernel summary.
2. Read-only inventory: users/access, listeners/network, services/timers,
   mounts/capacity, package provenance.
3. Recent changes and anomalies; facts versus hypotheses.
4. Unknowns, missing privileges/tools, and the top next checks with owners.
5. Explicit confirmation that no changes were made.
