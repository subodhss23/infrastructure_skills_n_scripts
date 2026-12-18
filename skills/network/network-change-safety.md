---
name: network-change-safety
description: Preflight firewall, routing, load-balancer, DNS, or ACL changes without cutting off access. Use before any network change or when a remote change could lose connectivity; covers current-state capture, scope, staging, two-sided verification, and rollback.
compatibility: Linux and network devices; RHEL 10 is the reference host platform. Requires out-of-band access and owner approval for remote changes.
---

# Network Change Safety

Network changes can remove your own access before you can fix them. Capture
the path that works today, keep an out-of-band or independent access path,
change the narrowest layer, verify from both sides, and know how to roll back
before you touch the running path.

## Use when / do not use when

Use for firewall, route, NAT, load-balancer, DNS, ACL, VPN, or proxy changes
that can alter reachability or authentication.

Do not use for an application deployment that merely uses the network. Do
not perform a remote cutover without out-of-band access and an accountable
network owner.

## Inputs and preconditions

- Requested source/destination/protocol/port, desired result, and the
  affected users/services.
- Current configuration and state: firewall zones/rules, routes, policy
  routing, LB pools/health checks, DNS records/TTL, ACLs, NAT.
- Named network and service owners, maintenance window, and approval.
- Console/out-of-band path or an independent SSH path from each changed
  network layer.
- A versioned config backup and a tested rollback method. Note that DNS
  caches and TTLs delay rollback.
- The repository read-only helpers `scripts/network/firewall_explain.py`,
  `scripts/network/dns_path_check.py`, and `scripts/network/cert_chain_explainer.py` when
  relevant.

## Procedure

1. **Describe the traffic path.** Write the exact five-tuple or name
   resolution path: source, destination, protocol/port, interface/zone, and
   the policy or resolver in each hop. Include IPv4 and IPv6, NAT, proxies,
   and load balancers. State what should remain blocked. If you cannot name
   the path, stop and gather evidence.

2. **Capture current state before editing.** Save timestamps and config for
   each relevant device: firewall zones and rules, route table, LB listener
   and backend health, DNS records/TTL, ACLs. On a firewalld host, use
   `sudo firewall-cmd --info-zone=<zone>` and
   `python3 scripts/network/firewall_explain.py --port <port> --zone <zone>` for the
   current decision. For DNS use `python3 scripts/network/dns_path_check.py <name>`.
   These are read-only; record unresolved answers too.

3. **Map blast radius and keep an independent way in.** List every client,
   dependency, and admin path that depends on the rule/route. Confirm the
   console/out-of-band login works from outside the changed network before
   starting. If your only access is the connection you are changing, do not
   proceed. Identify a rollback operator who can restore access if you lose
   connectivity.

4. **Stage the change at the smallest layer.** Change one device or layer,
   one rule at a time. Use the platform's dry-run/check mode first if it
   exists. For example, validate configuration before reload. Do not use
   `--permanent` alone: a permanent firewall rule without the runtime change
   can look successful now and surprise you after the next reload; apply and
   verify both as your platform requires. Do not delete the old rule until
   the new path passes.

5. **Get approval and announce the window.** Include exact rolling rule,
   devices, expected effect, verification command from both sides, and
   rollback. Change control approval must come from the network owner. Do
   not bypass an approval process because "the rule is small".

6. **Apply and verify from both sides.** Test from the allowed client and
   from a denied source, on both IP families where applicable. Check return
   traffic, not just the outbound SYN. Verify DNS from the configured
   resolver and an authoritative view when relevant; account for negative
   caching. Check LB health and real service response, not only a ping.
   Record the command, source, time, and output.

7. **Roll back on a failed check.** Revert only the changed rule/config to
   the captured prior state, reload, then test the original working path.
   For DNS, allow for TTL and caches and tell the owner the effective
   rollback time. Verify both the restored path and that the failed path is
   not open beyond the approved rule.

8. **Close with cleanup and monitoring.** Remove temporary allow rules,
   alarms, and test permissions after the window. Watch logs/alerts for the
   agreed period. Record the final rule state, residual risks (for example
   a lingering TTL), and any deferred work.

## Verification

The change is complete when an allowed client succeeds from the intended
source to the intended destination, a denied client still fails, both
response directions work, IPv6/IPv4 results are as intended, the actual
service/health check passes, and the configuration on the device matches
the approved final state. If an observer cannot verify the reverse path or
the rollback path, the change is not verified.

## Failure handling

- **Remote access is lost:** do not keep editing over the broken path. Use
  the documented console/OOB access, restore the saved rule, and confirm
  access before continuing.
- **The allowed client still fails while the rule looks correct:** check
  routing, return path, NAT, LB health, resolver cache, and the other address
  family. Roll back if the cause is not understood; do not add a broader
  allow.
- **A denied path becomes open:** treat it as a security issue; restore the
  previous policy immediately with owner approval and record the exposure.
- **DNS changed but caches disagree:** report the per-resolver TTL and
  decision; do not assume one resolver represents the world.
- **A health check fails after the window:** roll back per the plan, record
  the failed check, and do not silence monitoring to hide it.

## Output

Provide:

1. Requested path and policy, affected users, owner, window, and approver.
2. Before-state for every changed layer and the exact diff.
3. Out-of-band/console proof; rolling change sequence and times.
4. Two-sided verification, IP family results, DNS TTL/resolver evidence,
   and service/LB health.
5. Rollback decision and result, final config, residual risks, and monitoring
   window.
