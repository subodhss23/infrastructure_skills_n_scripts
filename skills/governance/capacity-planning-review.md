---
name: capacity-planning-review
description: Forecast demand and find the binding capacity constraint with uncertainty. Use for quarterly capacity reviews, before a launch or growth event, when saturation rises, or when a quota, node, storage, or network limit will be reached.
compatibility: Any service with usage metrics, quota data, and an owner. For Kubernetes quota headroom, use scripts/containers/capacity_quota_gate.py when applicable.
---

# Capacity Planning Review

Capacity plans are forecasts with assumptions, not a single guessed date.
Identify the resource that binds the service first, account for failure
domains and lead times, and attach a trigger and owner to every mitigation.
Do not invent a growth number when the data is missing; label confidence and
the evidence.

## Use when / do not use when

Use for periodic capacity planning, before a launch or known growth event,
when utilization/saturation rises, or when a quota, node, storage, or
network limit is approaching.

Do not use for a live performance incident (use `use-performance-triage`)
or to issue a quota increase without an owner. Do not forecast only from a
single spike; use the time series and known business inputs.

## Inputs and preconditions

- Service, SLO/throughput target, architecture, current replicas/nodes, and
  resource limits.
- Metrics for CPU, memory, disk, IOPS, network, connections, queue depth,
  storage growth, GPU/device usage, and quotas with their retention and
  resolution.
- Business demand inputs (users, requests, data volume), seasonality, launch
  dates, and confidence.
- Failure-domain topology, N+1 or other redundancy policy, scaling and
  provisioning lead times.
- Cost per unit and budget constraints; the service and finance owner.
- `scripts/containers/capacity_quota_gate.py` and a saved ResourceQuota export if
  Kubernetes quota is one of the constraints.

## Procedure

1. **Define the unit and demand signal.** Choose the resource unit that
   matters (requests/second per node, GB, IOPS, GPU-minutes, connections),
   the current baseline window, and the quality of its source. Remove
   known outages/backfills; state missing data. Segment by tenant, region,
   or workload if one hidden cohort drives the limit.

2. **Compute current headroom under the real policy.** Use peak and p99
   values, not only averages. Include safety margin and failure-domain loss
   (for example N+1 means surviving one node). For Kubernetes, run
   `python3 scripts/containers/capacity_quota_gate.py --quota-file <export> --request
   <request.json>` to test a specific request against quota headroom; the
   gate reports the most restrictive constraint. Do not treat quota headroom
   as physical capacity without checking nodes and storage.

3. **Model demand with explicit assumptions.** State base, growth rate,
   seasonality, launch uplift, and uncertainty. Use a simple formula or
   scenario table and show last-period forecast error if available. Give a
   range (low/expected/high) and assumptions; a single date without inputs
   is not a forecast.

4. **Find the binding constraint and time to limit.** For each candidate
   resource compute current usage, usable capacity (after redundancy and
   reserve), expected time to threshold, and lead time to add capacity.
   Identify the earliest binding limit and the failure domain in which it
   hits. Do not scale a non-binding component while the actual limit is
   elsewhere.

5. **Validate with an observation or test.** Compare forecast to measured
   saturation/queue/latency, or run an approved load test in a safe
   environment. Record the test method and confidence. For a launch, model
   the expected spike and the time to scale. Update the forecast after the
   observation; distinguish expected from observed.

6. **Compare mitigations and their cost.** For each option (right-size,
   horizontal scale, quota increase, shard/partition, caching, storage
   cleanup, network change, scheduled capacity) estimate effect on the
   binding constraint, lead time, cost, risk, and owner. Choose the lowest
   sufficient option; note reversibility. Trigger thresholds should fire
   before the limit, with a named on-call/owner.

7. **Record the plan and approvals.** Write current baseline, forecast
   range, binding constraint, date-to-threshold with assumptions, selected
   mitigations, budget/cost approval, and review cadence. Any capacity
   action that changes production needs its normal change approval.

8. **Verify after action and update.** Confirm the new capacity/quota is
   actually schedulable (not just purchased), observe saturation and latency,
   and compare with the forecast. Update dashboards and re-run the review at
   the agreed interval or at the trigger.

## Verification

The review is complete when the demand unit and data window are defined,
current usable headroom accounts for failure domains, the forecast has
stated assumptions/ranges, the binding constraint and time-to-limit are
calculated, mitigations have owners and lead times, and the chosen action is
verified as usable. Missing data is a confidence gap, not zero.

## Failure handling

- **Metrics are missing or short:** report a range or "not forecastable" and
  open a telemetry action. Do not produce false precision.
- **The constraint changes after a spike:** re-run with the new window and
  the incident context; separate real growth from a transient.
- **A planned quota/node increase is unavailable:** escalate the lead-time
  gap and propose load shedding, limits, or a date shift; do not silently
  exceed the limit.
- **A cost limit blocks the fix:** record the risk and ask the service
  owner for a decision; do not hide the date-to-limit.
- **Forecast misses badly:** record actual vs predicted, identify the
  assumption that failed, and update the method.

## Output

Provide:

1. Service, SLO, unit, baseline window, data sources, and confidence.
2. Current usage, usable headroom, failure-domain reservation, and quota
   evidence.
3. Forecast assumptions and low/expected/high demand, binding constraint,
   and date-to-limit.
4. Mitigation options with lead time, cost, owner; chosen plan and
   approvals.
5. Validation result, trigger thresholds, review date, and open data gaps.
