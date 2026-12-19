---
name: network-path-triage
description: Triage a packet-loss, latency, connection-refused, or asymmetric-path complaint across host routing, firewall, load balancer, and network hops. Use for read-only evidence before a network change; does not edit rules or routes.
compatibility: Linux endpoints and network devices with read-only access. Optional tools incl. ss, ip, mtr/traceroute, tcpdump, firewall-cmd. RHEL 10 is the reference platform.
---

# Network Path Triage

Follow the actual flow from source to destination and back. "Ping fails" and
"the port is open" are not answers; identify the layer, direction, and hop
that differ. This skill is read-only; use `network-change-safety` before
changing a rule or route.

## Use when / do not use when

Use for intermittent timeouts, latency/jitter, connection reset, asymmetric
paths, or a flow that works from one source but not another.

Do not use for a DNS name mismatch first — run `dns-failure-triage` if
resolution is wrong — or for active unauthorized scanning. Do not change
firewalls/routes/LB state from this procedure.

## Inputs and preconditions

- Source address/interface, destination address/name, protocol/port,
  affected vs unaffected clients, and the failure time/window.
- Host route/interface/firewall state, load-balancer listener/backend,
  cloud security groups/NACLs, NAT, and expected service port.
- Read access to both ends and, where policy allows, network device
  counters; console/OOB access if available.
- Approval for any packet capture. Never capture unrelated traffic or write
  pcap files containing credentials to a shared location.
- `scripts/network/firewall_explain.py` and `scripts/network/dns_path_check.py`
  where applicable.

## Procedure

1. **Describe the flow.** Record source, destination, protocol/port, direction
   (client→server and return), source interface, intended NAT/LB path, and
   whether all clients or only a subset fail. Resolve the name with
   `getent hosts`; if answers vary, run `python3
   scripts/network/dns_path_check.py <name> --type A --json`.

2. **Check local addressing and route selection.** On both endpoints run
   `ip -br addr`, `ip route get <destination>`, and, on Linux, `ss -tan` for
   socket/state evidence. Confirm the selected source address and interface,
   MTU, and return route. Use `ip rule` if policy routing exists. Record
   counters before/after a test.

3. **Test from the right source and check both directions.** Use an approved
   client, not the server itself. Check `ss -ltnp`/`ss -lnt` on the destination
   for the actual listener. Use `timeout 5 bash -c '</dev/tcp/<host>/<port>'`
   only where shell TCP probing is permitted; prefer `nc`/`curl` with a max
   time. A SYN timeout, RST, and HTTP error mean different layers. Test IPv4
   and IPv6 separately.

4. **Locate loss per hop.** Where permitted run `mtr -b -c 20 <destination>`
   or `traceroute`/`tracepath`. Treat intermediate ICMP loss cautiously;
   loss that appears at a hop and continues through all following hops is
   meaningful. Record whether jitter/loss is one-way, only for a source
   subnet, or affects both IPv4/IPv6. Use packet capture only with approval
   and a narrow host/port/time filter.

5. **Check firewall and policy layers.** On a firewalld host use `sudo
   firewall-cmd --info-zone=<zone>` and
   `python3 scripts/network/firewall_explain.py --port <port> --zone <zone>`.
   For cloud, compare the exact source CIDR, protocol/port, direction,
   security-group, NACL, and route table from a read-only export. Do not
   assume an allow is effective because it exists in one layer. Check
   conntrack/NAT and the load balancer's listener, target health, and
   backend path.

6. **Look for asymmetry and stateful middleboxes.** Compare the return route
   on the server and the request path; note multi-homed hosts, overlapping
   CIDRs, proxy protocol, TLS termination, and NAT. Check conntrack/state
   table and MTU/PMTU if large packets fail while small ones pass. State what
   you observed versus what remains a hypothesis.

7. **Compare time and source.** If only intermittent, correlate with peak
   traffic, a specific client/IP, recent route/firewall change, and LB
   failover. Capture the same probe before and after without changing
   traffic. State the failing layer and exact owner.

8. **Stop before mutation.** If a firewall, route, ACL, DNS, or LB change is
   required, write the proposed path, owner, and rollback and use
   `network-change-safety`. Do not open a broad `any` rule, reset the LB, or
   flush conntrack to "see if it helps" without approval.

## Verification

Triage is complete when the intended client reaches the intended destination
and return path succeeds, a denied source still fails as expected, loss/status
is recorded from both sides and both address families, firewall/LB layers
agree on the flow, and the responsible owner/layer is stated. Ping alone is
not health verification.

## Failure handling

- **No route or listener at the destination:** confirm service bind address
  and listener with `ss`; do not assume the app is listening on all
  interfaces. Fix service or route with the owner.
- **Firewall explains a deny:** report the exact zone/rule and owner; make
  any change via `network-change-safety`.
- **Packet capture is denied/unavailable:** record the gap; use counters,
  route and LB evidence instead. Do not bypass policy.
- **Loss is on a provider hop:** escalate with timestamps, source/dest,
  protocol, MTR and change window to the network/provider owner; do not
  modify endpoints blindly.
- **A change is attempted and access is lost:** revert with the change owner,
  use the console/OOB path, and verify the original flow first.

## Output

Provide:

1. Source/destination/protocol/port, time window, affected client set, and
   resolver result.
2. Route/source address, listener and socket state, both directions/IP families.
3. Per-hop loss/latency evidence, firewall/ACL/LB/NAT findings, and MTU/asymmetry.
4. Failing layer, owner, next action; approved-change rollback if needed.
