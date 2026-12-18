---
name: dns-failure-triage
description: Triage a DNS failure from the local resolver path through recursive and authoritative servers. Use for NXDOMAIN, SERVFAIL, timeouts, inconsistent answers, or recent DNS changes; covers search domains, UDP/TCP, DNSSEC, TTL, and read-only evidence before any resolver or zone change.
compatibility: Linux clients with getent, dig, and optionally systemd-resolved/resolvectl. RHEL 10 is the reference platform; the repository dns_path_check helper needs dig.
---

# DNS Failure Triage

DNS failures have several different owners: the client resolver, search
domains, a recursive resolver, DNSSEC validation, the authoritative zone, or
a cache/TTL transition. Follow the name from the local host outward. Do not
edit a resolver or zone until the failing layer is identified.

## Use when / do not use when

Use when a name returns NXDOMAIN/SERVFAIL, times out, returns the wrong
address, works on one host but not another, or stops resolving after a DNS
change.

Do not use for an application authorization error, a TLS certificate problem
with a correct address (use certificate-chain inspection), or broad DNS scanning.
Do not change zone data, resolvers, or network policy from this procedure.

## Inputs and preconditions

- Exact name (FQDN), record type (`A`/`AAAA`/`CNAME`/other), client host and
  source network, time of failure, and expected answer.
- Local resolver configuration and whether systemd-resolved or another stub
  is active.
- Access to the affected client and read-only query access to the configured
  resolvers. The DNS zone owner and change/ticket for recent changes.
- `dig` (bind-utils) and standard tools; optional
  `scripts/network/dns_path_check.py`. The helper compares recursive and
  authoritative answers and reports TTLs and the AD flag.
- If DNSSEC is in use, the validator name/policy and expected trust chain.

Record every query time, source host, server address, and exact response.
Do not treat a resolver's result as the authoritative truth.

## Procedure

1. **Pin down the symptom.** Record the client, source subnet, `date`, FQDN
   with a trailing dot, record type, and exact error (`NXDOMAIN`, `SERVFAIL`,
   timeout, wrong data). Compare with `/etc/hosts` expectations and the
   application's actual name. Try the same query twice to see whether it is
   intermittent.

2. **Check the local resolution path.** Inspect `cat /etc/resolv.conf`,
   `/etc/nsswitch.conf`, and, where present, `resolvectl status`. Note search
   domains and NDOTS; a short name can be tried in multiple domains. Test the
   system path with `getent ahosts <name>` and the underlying DNS answer with
   `dig <name> <type>`. `dig` may bypass NSS; a `getent` failure with a
   correct `dig` points to the local NSS/search path, not the zone.

3. **Query the configured resolver explicitly.** Use
   `dig @<resolver> <name> <type> +time=3 +tries=1` for UDP and repeat with
   `+tcp`. Check the status, flags (`aa`, `ad`, `tc`), authority section, and
   answer TTL. If UDP times out but TCP works, record that and do not assume
   the zone is absent. Try the other configured resolver only to compare,
   not to find an answer you prefer.

4. **Compare the resolution path.** Run
   `python3 scripts/network/dns_path_check.py <name> --type A` (or AAAA/CNAME) from
   the repository root. If auto-discovery fails, supply an authoritative
   server with `--authoritative <ip>` from the NS/zone owner. Use `--json`
   for evidence. The tool reports recursive versus authoritative values,
   TTLs, DNSSEC AD evidence, and a mismatch. Record `SERVFAIL` or no answer,
   not just the final address.

5. **Trace the answer and its owner.** Where the network permits, inspect
   `dig +trace <name>` or query the parent/authoritative NS directly with
   `+norecurse`. Check the CNAME chain, all A/AAAA records, multiple NS
   answers, and delegation. Use `dig +dnssec` to inspect RRSIG; check DS/
   DNSKEY when validation is in question. Do not disable DNSSEC validation
   to make the answer succeed.

6. **Account for caching and time.** Read the TTL and any negative-cache SOA
   minimum. Test from a second resolver/location if permitted. A recent
   change may not be visible everywhere until TTLs expire; flushing a
   production resolver is a change, not a diagnostic. Record the exact
   resolver and time for every differing answer.

7. **Classify the failing layer and owner.** Choose local NSS/search or
   hosts file; resolver connectivity/filtering; DNSSEC validation; wrong or
   missing authoritative data; delegation/NS problem; or TTL/cache
   propagation. Name the single next owner and the evidence they need. Do
   not change multiple layers at once.

8. **Stop before mutation and hand off.** If a resolver or zone change is
   required, write the proposed change, owner, and rollback for approval.
   After an approved change, verify from the same client with `getent` and
   `dig`, from another intended resolver, and directly against the
   authoritative server. Record the result and check for new DNSSEC/caching
   issues.

## Verification

Local triage is complete when the same client resolves the FQDN through the
system path, the intended resolver and authoritative server return the
expected records, DNSSEC AD/validation is as expected, both address families
and the CNAME chain are visible, and no unexplained resolver differs. A
successful cache hit alone does not prove the zone is correct.

## Failure handling

- **`dig` is missing:** do not install software during triage. Use `getent`,
  `resolvectl query`, or the local resolver's native tool, and record the gap.
- **No authoritative server is reachable:** record the NS and query
  result, then escalate to the DNS owner. Do not edit a zone from an
  unverified guess.
- **DNSSEC validation fails:** preserve the response/DS/DNSKEY evidence and
  escalate to the DNS/security owner. Never disable validation or add
  `cd` as a fix.
- **Only one resolver differs:** identify its cache/forwarder owner and
  record TTL timing; do not assume it is the broken one.
- **A change was just made:** compare against the change record, evidence
  time, and TTL; do not repeatedly flush until the answer matches.

## Output

Provide:

1. Name/type, client/source, time, exact symptom/rcode, and expected answer.
2. `/etc/resolv.conf`/resolver/search-domain findings and `getent` result.
3. Recursive vs authoritative answers, TTL, flags, DNSSEC, CNAME/NS evidence.
4. Failing layer, owner, and next action; what was not tested.
5. Any approved change, its rollback, and post-change verification.
