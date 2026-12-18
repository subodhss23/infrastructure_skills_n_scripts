---
name: compromised-host-triage
description: Triage a suspected compromised Linux host while preserving evidence. Use for unexpected root activity, malicious processes, beaconing, host alerts, or a suspected credential theft. Covers isolation, evidence, scoping, rotation, and rebuild.
compatibility: RHEL 10 and most Linux hosts. Requires security incident authority, console or trusted remote access, forensic tooling where available, and legal/privacy guidance.
---

# Compromised Host Triage

A compromised host may be under an active adversary. Do not power it off,
clean it, or trust its userspace. Preserve volatile evidence where possible,
isolate it with security ownership, and rebuild from trusted media. This
skill is first response; the security incident owner directs the full
investigation.

## Use when / do not use when

Use when a host shows unexpected root logins, unknown processes/accounts,
beaconing, malicious files, a vulnerability alert with evidence of use, or a
security team asks for compromise triage.

Do not use for ordinary performance, package, or certificate incidents. Do
not use to "clean up" a compromised host in place; do not determine legal or
regulatory obligations yourself. Those belong to the security/legal owner.

## Inputs and preconditions

- Incident ID, security incident owner, on-call contact, and named evidence
  custodian.
- Host identity, owner, role, criticality, and whether it is a VM,
  container node, or hypervisor.
- Console or a trusted administrative path, and network/firewall owner
  empowered to isolate it.
- CPU/memory/disk forensic tooling, remote log store, EDR/security platform,
  and evidence storage with restricted access.
- Isolation policy (what traffic must remain for forensic management) and
  legal hold/retention instructions.

Do not log in with suspect credentials, run the host's own malware scanner
as proof of safety, or paste host data into public channels. Record the time
and operator for every action.

## Procedure

1. **Open the security incident and preserve the fragile state.** Notify the
   security incident owner and state that the host is suspected hostile.
   Record the initial alert, time, and source. Do not power off: memory and
   volatile state evaporate on shutdown. If approved and available, capture a
   memory image and a VM/cloud snapshot before deeper changes. Do not upload
   evidence to uncontrolled storage.

2. **Establish the fact baseline from trusted sources.** Use the EDR, audit,
   cloud, DNS, firewall, and email/identity logs rather than trusting the
   host's own narrative. Record host uptime, logged-in users, listeners,
   running processes, loaded modules, scheduled jobs, and network
   connections for a first volatile snapshot. Record commands and hashes; do
   not execute suspicious binaries to "see what they do".

3. **Isolate according to policy.** With the network/security owner, block
   inbound and outbound traffic except the approved forensic/management
   channel. Prefer changing the security group, perimeter firewall, or VM
   network when that is safer than touching the suspect host. Record the
   isolation rule and time. Do not destroy sessions, files, or logs before
   the evidence custodian confirms capture; if active harm is ongoing, stop
   it first and document what was lost.

4. **Collect and scope evidence.** Preserve memory, disk images, relevant
   logs (`journalctl`, auth, audit, application, EDR, cloud console), process
   list, open sockets, cron/timers, systemd units, shell history, and package
   state. Save to approved storage with checksums and a chain-of-custody
   record. Build a timeline from trusted sources: initial access, execution,
   persistence, lateral movement, data access, and exfiltration indicators.
   Do not alter timestamps or clear logs.

5. **Identify and revoke exposed access.** The security owner decides which
   credentials, keys, sessions, service accounts, and tokens the host could
   reach. Revoke and rotate through the issuer, not by editing the host
   alone. If a broader cloud or agent identity is involved, use the relevant
   compromise/credential response procedure. Preserve the "before" audit
   evidence before rotation.

6. **Look for persistence and scope beyond one host.** Check other hosts for
   the same indicators, identity use, or unusual network connections. Check
   cloud IAM, DNS, Kubernetes, CI, and shared storage for changes made from
   the host. Record which indicators were confirmed, suspected, or ruled out
   with evidence.

7. **Rebuild rather than clean.** After evidence decisions and owner
   approval, deploy from a trusted image or OS media at a supported patch
   level. Do not reuse compromised binaries, caches, credentials, or
   unverified backups. Apply least privilege, logging, and monitoring;
   change SSH host keys if trust in the old host is lost. Validate no
   persistence or old session remains.

8. **Verify and hand off to legal/security.** Confirm the rebuilt host has
   new credentials, no old accounts/keys, expected services only, and no
   outbound anomalies over the observation window. Provide the security owner
   with the evidence package, timeline, containment actions, and open
   questions. Do not close the incident or publicly disclose it without the
   owner's direction.

## Verification

Containment is not proven by a clean scan. It requires: the host is isolated
under a recorded rule; volatile and disk evidence is preserved with
checksums; scoping and credential revocation are recorded; persistence
checks cover accounts, keys, jobs, services, network, and cloud resources;
and a rebuilt host passes trusted checks with new credentials. The security
incident owner owns the final determination.

## Failure handling

- **The host must keep serving:** escalate; isolate the smallest viable
  network path with the security owner. Do not leave unrestricted access
  simply to preserve uptime.
- **Memory capture is unavailable:** record the gap; do not power off or
  restart to "reset" the host. Preserve disk and remote logs; use a trusted
  forensic provider if policy requires.
- **Isolation cuts off the only management path:** use console/OOB access;
  confirm isolation with the network owner before recapturing remote access.
- **Evidence shows a lateral path to other systems:** notify the incident
  owner immediately and scope those systems; do not keep the finding local.
- **Legal hold or privacy instruction arrives:** stop destructive cleanup
  and follow the custodian's direction.

## Output

Provide:

1. Incident, host identity, owner, security owner, time, and current state.
2. Isolation rule/time, volatile snapshot, disk/log evidence location, and
   checksums.
3. Timeline with source and confidence; confirmed vs suspected scope.
4. Credentials/sessions revoked, related hosts checked, persistence evidence.
5. Rebuild image/source, verification result, remaining risk, legal hold,
   and next security-owner action.
