---
name: host-decommission
description: Decommission a Linux host without stranding dependencies or losing required data. Use when retiring a server, replacing an instance, or removing an asset from the inventory; covers ownership, dependency removal, backups, shutdown, and wipe evidence.
compatibility: RHEL 10 and most Linux hosts; optional repository catalog helper. Requires console, inventory, and monitoring access.
---

# Host Decommission

Decommissioning is not finished when the power button works. A host is only
retired after its dependencies are gone, data disposition is recorded, and
the wipe or shutdown is verified. Never wipe a host that is still in use.

## Use when / do not use when

Use when retiring a physical or virtual server, replacing an instance, or
closing an asset after a rebuild.

Do not use for a temporary outage, maintenance reboot, or an incident
containment action. Do not use to dispose of evidence held for a security or
legal case; the incident/legal owner must authorize that separately.

## Inputs and preconditions

- Hostname, asset/CMDB ID, serial or instance ID, and reliable console access.
- Decommission ticket with accountable owner, business reason, and approval.
- Data disposition: retain, archive, destroy, or legal hold; retention period
  and backup destination.
- Service catalog entries, monitoring, DNS, load-balancer, backup, CI, and
  identity references for the host.
- The decommission window and a named person who can stop the process.
- A plan for the host's workloads and any shared storage or network service.

Run checks from the repository root when using the helpers. Confirm the host
identity with `hostnamectl` and at least one of `/etc/machine-id`,
`/sys/class/dmi/id/product_serial`, or the cloud instance ID before changing
anything. Match that identity to the ticket, not just the hostname.

## Procedure

1. **Confirm authority and identity.** Read the decommission ticket, owner,
   legal-hold status, and data-retention decision. Record the host's serial
   or instance ID and compare it with the asset record. Stop if the identity,
   owner, or approval is unclear; never decommission by hostname alone.

2. **Map what depends on it.** Inventory listeners, mounted storage,
   scheduled jobs, timers, and services. If the host appears in the TOML
   service catalog, run
   `python3 scripts/governance/change_impact_report.py <service-id> --catalog <dir>` for
   each hosted service and record upstream dependents, tier-1 services, and
   owners. Check monitoring, DNS, load-balancer pools, service discovery, CI
   runners, backup jobs, and known clients. Confirm every dependent has a
   migration or acceptance owner.

3. **Remove external traffic and alerting references.** Take the host out of
   load-balancer pools, remove or lower DNS records with the DNS owner,
   remove service-discovery and routing entries, and disable monitoring,
   backups, and scheduled jobs with owners' confirmation. Record each change
   and the time. Do not remove evidence or audit logs needed for retention.

4. **Drain workloads and revoke access.** Stop or migrate workloads through
   their owners. For Kubernetes, cordon and drain the node only with cluster
   owner approval, then verify no active assigned workload remains (ignoring
   only approved DaemonSet/system pods). Confirm no interactive users,
   managed services, or automation still depend on the host. Revoke host
   access only after the data-preservation step and per the owner's direction.

5. **Preserve or dispose of data.** Run the approved backup or export and
   verify its checksum or restore sample. Record backup location and
   retention. For a media wipe, choose a method supported by the storage and
   compliance requirement: crypto-erase, vendor secure erase, or approved
   physical destruction. Do not use a generic overwrite command as proof on
   copy-on-write, thin-provisioned, or SSD storage. A VM's provider disk
   deletion policy and snapshots are part of the same decision.

6. **Shut down gracefully and verify down.** Announce the window, stop
   remaining services, and run `sudo systemctl poweroff` (or the provider's
   stop action) and record the time. Confirm via console and out-of-band monitoring that the power state
   is off. Keep the host in a recoverable state until the decommission ticket
   is approved for final disposal.

7. **Wipe or release the storage only after the stop is verified.** Use the
   approved wipe/release action and record who executed it, the tool/method,
   and the result. Remove the asset record and monitoring entry only after
   the wipe or disposal evidence exists. For a cloud instance, snapshot and
   volume handling must follow the retention decision before deleting them.

8. **Close the loop and check for stragglers.** Search DNS, monitoring, CMDB,
   backup catalogs, network ACLs, and service discovery for the hostname and
   addresses. Record any remaining reference with an owner. A stale
   reference is not proof the host is still needed, but it is an open item.
   Archive the ticket with the evidence and next disposal review date.

## Verification

The host is decommissioned when the asset identity is confirmed, all
dependent services have an owner-approved disposition, external traffic and
monitoring references are removed, data is preserved or disposed as
authorized, the machine is confirmed powered off, and the approved wipe or
storage release is recorded. A final search must show no unexplained
references to the host.

## Failure handling

- **An active dependent remains:** stop. Keep the host powered on (or keep
  its data and network path recoverable) until the dependent's owner gives a
  migration date and approval.
- **The host holds data with no disposition:** stop shutdown/wipe and
  escalate to the data owner. Do not delete backups or snapshots as a
  cleanup shortcut.
- **Storage errors or inability to wipe:** do not claim the media is
  sanitized. Record the failure, keep it under controlled custody, and use
  the approved physical-destruction or vendor path.
- **A monitoring alert or user reports an impact:** restore the previous
  path only with owner approval, record what was removed, and reopen the
  dependency check.
- **The identity does not match the ticket:** stop. Escalate; wrong-host
  deletion is irreversible.

## Output

Provide:

1. Asset ID, hostname, owner, ticket, approval, and data disposition.
2. Dependent map and how each dependency was migrated or accepted.
3. DNS/LB/monitoring/backup changes with times and owners.
4. Data archive or backup location, checksum/restore evidence, wipe method,
   and executor.
5. Power-off confirmation, remaining references, open items, and the final
   asset record.
