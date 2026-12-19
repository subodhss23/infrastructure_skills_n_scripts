---
name: tls-certificate-triage
description: Triage an expired, mismatched, untrusted, or incomplete TLS certificate before changing a service. Use for handshake errors, certificate-expiry alerts, wrong-hostname errors, or clients that disagree about the served chain.
compatibility: Read access to the endpoint and its certificate/renewal configuration. Uses openssl and Python 3.12+ with scripts/network/cert_chain_explainer.py.
---

# TLS Certificate Triage

Do not disable verification or assume the browser message is exact. Determine
which certificate is served, to which name and chain it belongs, whether the
clock is right, and whether the renewal path actually produced a new file.

## Use when / do not use when

Use for `certificate has expired`, `not yet valid`, hostname/SAN mismatch,
missing chain, an untrusted issuer, a `cert-manager`/ACME renewal failure, or
one client group rejecting a certificate that another group accepts.

Do not use to design a new PKI. For packet loss or timeout before the TLS
handshake, use `network-path-triage`; for host clock drift, use
`clock-skew-triage`. This skill does not change a live certificate.

## Inputs and preconditions

- Hostname/IP, port, SNI server name, and the client error verbatim.
- A known-good client and the inside/outside vantage points to test.
- The served certificate (do not print private keys), its intended cert/key
  path, CA chain, issuer/ACME account, and owner.
- Renewal mechanism: cert-manager Certificate/Order/Challenge, ACME client
  timer logs, cloud certificate service, or manual process.
- Change window/approval and the service's reload procedure.

Use the repository helper from the repo root:

```bash
python3 scripts/network/cert_chain_explainer.py <host> --servername <name> --json
```

Add `--port` for a non-443 endpoint and `--cert`/`--key` only to compare local
files. The helper never prints the private key.

## Procedure

1. **Record the exact failure and observers.** Note the client, error code,
   SNI/fqdn, time, and whether all or some clients fail. `curl -vk` or browser
   details are evidence; never "fix" it with `-k`.

2. **Inspect the served leaf and chain read-only.** Run
   `cert_chain_explainer.py` above. Compare the leaf's subject/SAN, issuer,
   not-before/not-after, SHA-256 fingerprint, chain order, and verification
   result against the local intended certificate:
   `openssl x509 -in <leaf.pem> -noout -subject -issuer -dates -ext subjectAltName -fingerprint -sha256`.
   Note whether the name is the certificate CN or a SAN; CN alone is insufficient.

3. **Separate the failure classes.** Expired/not-yet-valid, hostname/SNI
   mismatch, incomplete intermediate chain, unknown root, and key mismatch
   need different fixes. Check the client and server clock before treating
   `not yet valid` as a bad certificate. If only one client set fails, inspect
   its custom trust store/system CA policy.

4. **Check whether renewal actually happened.** Inspect the cert-manager
   `Certificate`, `Order`, and `Challenge` status/events, or the ACME client's
   timer, logs, renewal config, and account e-mail. Confirm the new
   `notAfter` is later than the old one and the served fingerprint changed
   after reload. A successful renewal job for a file nobody serves is not a fix.
   Do not run `--force-renewal` or delete ACME challenges to bypass rate limits.

5. **Fix through the owning path.** Renew via the normal issuer/ACME/cloud
   path. For an emergency deployment, install the full chain in the correct
   order, preserve restricted key permissions, validate the service config
   (`nginx -t`/`httpd -t` or equivalent), then reload only the approved
   process. A reload is usually enough; do not restart the fleet or replace
   the key without the certificate owner.

6. **Verify from the real observation points.** Re-run the chain helper from
   inside and outside, through each LB/VIP and both IPv4/IPv6 if served. Check
   SNI for each name, expiry, chain, hostname, and a simple authenticated
   endpoint. Confirm the old certificate is no longer selected. Keep an
   expiry/alert check after the incident.

7. **Record evidence and follow-up.** Record old/new fingerprints, notBefore,
   notAfter, SANs, issuer, reload time, observers, and renewal root cause.
   Open a follow-up for automation, monitoring, or ownership gaps.

## Verification

The incident is cleared when every required SNI/name and client path validates
the new chain without `-k`, the new expiry/attributes match the expected
certificate, the service's real health check passes, and an expiry alert has
enough lead time. A 200 response over a broken TLS path is not verified.

## Failure handling

- **New local cert, old served cert:** check reload result, the actual config
  path, LB/ingress copies, and file permissions. Do not reload repeatedly
  without reading the error.
- **Key does not match certificate:** stop; use `openssl x509 -noout -pubkey`
  and `openssl pkey -pubout` without printing the key. Restore the matched pair
  from the issuer/owner.
- **ACME validation fails:** follow the DNS/HTTP challenge path and DNS
  ownership. Check `dns-failure-triage`; do not retry into a rate limit.
- **Clock-related not-before/not-after error:** use `clock-skew-triage` before
  replacing a valid cert. Correct time through the approved time source.
- **A private key may be exposed:** stop copying it; follow
  `credential-exposure-response` and reissue/rotate with the owner.

## Output

Provide:

1. Failing name/port/SNI, clients, time, exact error, and whether clients differ.
2. Served subject/SAN/issuer/notBefore/notAfter/fingerprint and chain result.
3. Renewal state/owner and whether reload, config path, LB copy, or clock caused it.
4. Fix, verification from each observer, new expiry/fingerprint, and follow-up.
