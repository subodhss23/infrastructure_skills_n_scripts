---
name: threat-model-new-service
description: Produce a STRIDE-style threat model before launching a new service or major architecture change. Use when designing a service, adding a trust boundary or external integration, or reviewing a launch for abuse cases, mitigations, tests, and residual risk.
compatibility: Any service architecture. Requires architecture/data-flow inputs, service and security owners, and an agreed launch or change decision.
---

# Threat Model for a New Service

A threat model is a design review, not a compliance document. Map the data
and trust boundaries, name credible abuse paths, and tie each mitigation to
an owner and a test. State what remains risky after the mitigation and who
accepts it.

## Use when / do not use when

Use before launching a new service, before adding a new external
integration, tenant boundary, privileged worker, or major data flow, and when
an existing design changes trust.

Do not use for a live intrusion (use compromise triage) or as a substitute
for a code review, penetration test, or vendor assessment. Do not invent
threats unsupported by the architecture.

## Inputs and preconditions

- Architecture diagram and data-flow description, including entry points,
  queues, batch jobs, admin paths, third-party APIs, and deployment shape.
- Assets and data classification, retention, and who can access them.
- Actors and their authentication/authorization; trust boundaries and
  network zones.
- Service owner, security reviewer, expected scale, availability and
  compliance requirements, and known constraints.
- Existing controls: auth, encryption, logging, limits, isolation, backups,
  review gates, and their verification state.

## Procedure

1. **Set scope and assumptions.** Name the service, version/design, data
   flows in scope, deployment, and what is excluded. List assumptions that
   affect security (for example, gateway authentication enforced centrally)
   and mark each unverified. An unverified assumption is a risk, not a
   control.

2. **Map assets, actors, and boundaries.** Draw or list every flow from
   user/browser, API, admin, worker, queue, database, external provider, and
   automation/agent to its destination. Name the asset and classification
   on each hop. Mark every boundary where identity, data, or trust level
   changes. Include management planes, CI/CD, secrets, and logging paths.

3. **Enumerate abuse cases with STRIDE at each boundary.** For Spoofing,
   Tampering, Repudiation, Information disclosure, Denial of service, and
   Elevation of privilege, write concrete scenarios that use the actual
   assets and interfaces. Focus on credible paths, for example a tenant
   reading another tenant's object via an ID, a webhook bypassing auth, an
   overprivileged queue consumer, or a stolen token. Record the attacker's
   starting position and required capability.

4. **Assess and prioritize honestly.** For each scenario record likelihood,
   impact, existing control, and evidence that it works. Do not label a
   scenario "low" without a reason. Separate design gaps from
   implementation bugs and accepted risks. Include abuse of admin,
   automation, and supply-chain paths, not only the obvious public API.

5. **Define mitigations with proof.** For each high or medium scenario name
   the control, its owner, a verification (test, policy, review, metric),
   and a due date. Prefer preventive and least-privilege controls (object-level
   authorization, isolation, short-lived identity, egress allowlist) over
   detection alone. Do not list "use best practices" without an observable
   check.

6. **Write abuse tests for the launch gate.** Assign at least one negative
   test to the highest risks: crossing tenants, impersonating another
   identity, replaying a token, forcing a quota/DoS path, or using an
   admin/agent boundary. State the expected rejection and who will run the
   test. Do not approve a launch with an untested high-risk mitigation.

7. **Review residual risk and decisions.** For every remaining gap record
   impact, compensating control, expiry, and accountable risk accepter. Any
   residual risk with no named owner is unresolved. Decide whether the
   service is ready for the planned launch, needs a design change, or needs
   a security review.

8. **Keep the model alive.** Link it from the service/design document and
   review on architecture, data flow, actor, dependency, or deployment
   changes. Re-run the relevant abuse tests after a change and record the
   date. A threat model that is not updated after a trust-boundary change
   is stale evidence.

## Verification

The model is complete when the data flows and trust boundaries cover all
entry points, each STRIDE category has credible abuse cases, every high/
medium scenario has an owner and testable mitigation or a time-boxed
accepted residual risk, and the launch decision with approver is recorded.
Missing data flows or untested high risks block sign-off.

## Failure handling

- **Architecture or data flow is missing:** stop and get it; do not threat
  model from a vague description.
- **A high-risk mitigation has no owner or test:** leave it as a blocker
  and escalate to the service/security owner.
- **A risk is accepted without authority:** record the gap and mark the
  design not approved; the service owner cannot self-accept security risk
  unless that authority is explicit.
- **A new integration appears late:** update the model and tests before the
  launch; do not append it after release without review.
- **A vulnerability is found in production during review:** use the security
  incident/vulnerability process, not just this design document.

## Output

Provide:

1. Service scope, assumptions, architecture/data flows, assets, actors, and
   trust boundaries.
2. Threat table: boundary, STRIDE category, abuse case, impact, existing
   control/evidence, mitigation, owner, test.
3. Launch-gate decision, open high/medium risks, residual-risk approvals
   with expiry, and security reviewer.
4. Next review trigger/date and links to the verification tests.
