---
name: supply-chain-incident-response
description: Respond to a compromised dependency, package, container image, or build artifact. Use when an advisory or evidence names an affected digest, when a malicious package is suspected, or when deployment artifacts must be frozen, inventoried, rebuilt, and re-verified.
compatibility: Linux and container build/deploy tooling, with optional Kubernetes, cosign, skopeo, podman, crictl, and RPM. Python 3.12+ is needed for the repository repo-trust helper.
---

# Supply Chain Incident Response

Treat an artifact identity — digest, package version, or signed release — as
the unit of evidence. A tag can be moved and a version string can be reused.
Stop promotions first, identify the exact affected artifacts, preserve logs,
then rebuild and verify before resuming.

## Use when / do not use when

Use when a dependency, package, container image, build pipeline, signing key,
or release is reported malicious or compromised; when an SBOM or advisory
names an affected digest; or when an unexpected artifact was promoted to the
registry.

Do not use for a routine vulnerability scan with no action required, or for
an ordinary application bug. If a host is currently compromised, notify the
host incident owner as well; this procedure covers the supply-chain scope.

## Inputs and preconditions

- Advisory or evidence URL, reporter, discovery time, affected package/image
  and version/digest, and the vendor's affected range.
- Registries, artifact stores, build systems, SBOMs, signatures, and
  deployment inventory in scope.
- Incident owner, release manager, build-system owner, and approval to
  freeze promotion.
- Trusted logs from CI, registry, deployment, and runtime. Do not trust an
  untrusted artifact's own metadata.
- Tool availability for `kubectl`, `skopeo`, `podman`, `crictl`, `cosign`,
  `rpm`, `dnf`, and the repository helpers. Check before relying on them.

This is read-only until containment or rebuild steps are approved. Preserve
logs and artifact metadata before deleting or replacing anything.

## Procedure

1. **Verify the advisory and classify the event.** Read the vendor advisory or
   maintainer notice directly. Distinguish a known vulnerability (patch when
   scheduled) from malicious code, a stolen signing key, or a compromised
   build credential (urgent containment). Record the affected versions,
   digests, dates, fixed version, and source. Do not act on an unverified
   social post alone.

2. **Identify the exact affected artifacts and exposure window.** Map the
   advisory to image digests and package versions used by your registries and
   deployments, not only image tags. For example, inspect
   `status.containerStatuses[].imageID` from `kubectl get pods -A -o json`;
   use `podman images --digests`, `crictl images --digests`, and
   `skopeo inspect` where available. Query packages with `rpm -qa` and the
   build logs. Record which deployments, builders, caches, or CI runners used
   the artifact, and from when until now. If the window is unknown, say so
   and treat the exposure as wider.

3. **Freeze promotion and preserve evidence.** Stop the release pipeline from
   promoting the affected tags or digests. Do not retag the suspect image to
   "quarantine" and do not delete the registry manifest or build logs until
   the incident owner says evidence is preserved. If the build system or
   signing key is suspected, disable the pipeline or key with its owner and
   keep the audit trail.

4. **Contain execution and credentials.** If malicious code may have run,
   isolate the affected workloads or builders at the narrowest effective
   network boundary and notify the host/security incident owner. Revoke and
   rotate build credentials, registry credentials, signing keys, and any
   secrets the compromised artifact or runner could access. Treat any
   credential present during the exposure window as exposed; use
   `credential-exposure-response` for those credentials.

5. **Check what else could be affected.** Review other artifacts built by the
   same runner, dependency versions from the same source, transitive
   packages, and mirrors. For RPM repository configuration run
   `python3 scripts/security/package_repo_trust_audit.py --help` and the repository
   audit when relevant; a failing repository signature check is a blocker.
   Look for malicious build steps, changed SBOM fields, unexpected
   signatures, or artifacts signed by an unexpected identity.

6. **Rebuild from a known-good input.** Use a clean builder or clean cache,
   a supported base image pinned by digest, and the fixed dependency version.
   Do not reuse the suspect runner, binary cache, or signing session without
   owner approval. Pin and verify the artifact by digest. If the ecosystem
   supports it, verify provenance and signature with `cosign verify` and
   `cosign verify-attestation` (check the installed version's flags), or the
   vendor's documented equivalent.

7. **Verify before resuming.** Confirm the new digest differs from the
   affected one, the SBOM matches the actual artifact, the signature and
   signer identity are expected, scans meet policy, and the original tests
   pass. Deploy to a small canary first and check runtime logs and alerts.
   Update the deployment manifest/policy by digest, never by a movable tag.
   Resume promotion only after the release manager records approval.

8. **Prevent recurrence and close.** Pin dependencies and images, enforce
   immutable tags or digests, require provenance/signature policy, protect
   and rotate signing keys, reduce build credentials, and add the affected
   version to an alert or blocklist with an expiry. Record the replacement
   artifact and all exceptions. Do not quietly remove the incident once the
   new build is green.

## Verification

Resume is allowed only when the incident's exact affected digests and
artifacts are listed; no affected artifact remains reachable from a
production deployment or promotion path; the rebuilt artifact has a new
digest, a matching SBOM, a valid signature from the expected identity, and
passing tests; exposed credentials are revoked; and the canary is healthy.
If the signature, provenance, or exposure window cannot be verified, do not
resume the artifact.

## Failure handling

- **Cannot enumerate all affected digests:** stop promotion and treat
  unknown consumers as exposed. Escalate to the registry/release owner.
- **No signature or SBOM for the rebuilt artifact:** do not deploy it;
  establish the trust path or get a documented risk acceptance before resuming.
- **A signing key or builder is compromised:** stop all signing with it,
  revoke and rotate it, and re-sign from a clean chain. Do not reuse the
  previous provenance.
- **A rebuild fails or the canary is unhealthy:** keep promotion frozen and
  restore the last known-good artifact only if it is outside the affected
  range. Record that decision.
- **The vendor says the case is a false positive:** record the authoritative
  evidence and release decision; do not delete the audit trail.

## Output

Provide:

1. Advisory/evidence, incident owner, affected names/versions/digests, and
   exposure window.
2. Registry, CI, build, runtime, and deployment inventory with evidence.
3. Freeze, containment, credential revocation, evidence preservation.
4. Rebuild inputs, resulting digest, SBOM/signature verification, and
   canary results.
5. Open risks, unresolved exposure, prevention actions with owners, and
   release approval.
