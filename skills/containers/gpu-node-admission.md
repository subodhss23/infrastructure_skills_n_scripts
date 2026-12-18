---
name: gpu-node-admission
description: Gate a new or repaired GPU node before it receives production workloads. Use after driver, CUDA, firmware, or NIC changes, after a GPU reset, or when ECC/XID errors require admission evidence before uncordoning.
compatibility: Linux GPU nodes, typically Kubernetes with NVIDIA drivers, DCGM, NCCL, and fabric networking. RHEL 10 is the reference host platform.
---

# GPU Node Admission

A GPU that enumerates is not necessarily usable. Keep a new, repaired, or
error-recovered node cordoned until driver/firmware compatibility, health,
topology, fabric, and a burn-in workload all pass. Record the evidence so the
next operator does not have to re-discover it during an incident.

## Use when / do not use when

Use before a new GPU node is admitted to production, after driver/CUDA/
firmware/NIC changes, after a GPU reset or XID event, or after a hardware
repair.

Do not use to tune GPU application performance or to diagnose a normal
application OOM. Do not keep a node schedulable while admission tests are
incomplete.

## Inputs and preconditions

- Node identity, owner, hardware model, GPU count, firmware, driver/CUDA/
  container-runtime versions, and the approved compatibility matrix.
- Cluster context and permission to cordon/uncordon/drain the node.
- Monitoring, DCGM exporter, kernel logs, and maintenance approval.
- Where relevant: MIG mode/profile, NVLink/PCIe topology, InfiniBand or RoCE
  fabric details, and the multi-node adjacency.
- An approved diagnostic/burn-in workload that respects production data
  and network rules. Check its capabilities before running.

Keep the node cordoned at the start. Record `kubectl get node <node> -o json`
or the equivalent scheduler state and the time.

## Procedure

1. **Keep admission closed.** Cordon the node if not already cordoned and
   confirm it is unschedulable. Do not let a workload start on it while tests
   run. Record node identity (serial, instance, machine ID), hardware, and
   the owner responsible for the admission decision.

2. **Check the version matrix and firmware.** Compare the installed Linux
   kernel, NVIDIA driver, CUDA runtime/toolkit, container runtime, DCGM,
   firmware, and NIC firmware with the vendor/platform supported matrix.
   Record the exact packages and source repository. An unsupported
   combination is a block even if `nvidia-smi` works.

3. **Enumerate and inspect every GPU.** Run `nvidia-smi -L` and
   `nvidia-smi --query-gpu=index,name,uuid,serial,pci.bus_id,memory.total --format=csv`
   (or the generation-appropriate query). Inspect `nvidia-smi -q` for ECC
   mode, retired pages, temperature/power limits, and XID-related errors.
   Record ECC uncorrectable counts, pending page retirements, and any XID.
   Do not clear counters or reset errors before admission evidence is saved.

4. **Check topology and mode.** Run `nvidia-smi topo -m` (or `nvidia-smi topo
   -mp`) to record CPU/GPU/NIC affinity. Record NVLink presence and any
   degraded link; check MIG configuration and whether it matches the
   documented node class (`nvidia-smi mig -lgi`, or the installed tool's
   equivalent). Confirm the device plugin and any MIG profile assignments
   match the intended workload.

5. **Run the approved health diagnostics.** Run the vendor/platform
   diagnostic and burn-in suite (for example DCGM diagnostics where the
   deployment uses it) on every GPU. Include ECC stress, compute, memory,
   and any required NVLink or network test. For multi-node clusters, run the
   approved collective/network test (for example NCCL tests) and record the
   result, not just "passed". A partial GPU-coverage run is a gap.

6. **Verify fabric and infrastructure.** Check the NIC link speed, ECC or
   symbol errors, InfiniBand/RoCE state, and the expected network topology
   with the network owner. Confirm the node's kernel logs show no new XID,
   PCIe, AER, thermal, power, or link flap during the diagnostics. Check
   that the device plugin, DCGM exporter, and any node DaemonSets become
   ready with correct device counts and no unexpected restarts.

7. **Decide gate status.** Admit only if every required test passes, there
   is no unexplained XID or uncorrected ECC condition, the version matrix
   matches, device counts match, and the network results meet the approved
   threshold. Record approved exceptions with owner, reason, expiry, and
   compensating action. Any ECC error, failed burn-in, or missing GPU is a
   block; do not hide it by lowering a threshold.

8. **Uncordon and prove a real workload.** After approval, uncordon the node
   and confirm it becomes Ready and schedulable. Schedule a small approved
   workload, verify GPU allocation, completion, and logs, then check for new
   kernel errors. Keep monitoring and the evidence record. If a test fails
   after uncordon, immediately cordon again and escalate.

## Verification

The node is admitted only when it was cordoned throughout testing, every GPU
was covered by the diagnostic, the driver/firmware matrix matches, no
unresolved XID/ECC condition exists, topology and network tests pass, the
device plugin/DCGM exporter is healthy, and a post-uncordon test workload
completed with no new errors. Record the exact commands, versions, counts,
and exceptions.

## Failure handling

- **Any ECC uncorrectable error, XID, missing GPU, or failed diagnostic:**
  keep the node cordoned. Preserve logs, avoid resetting counters, and
  escalate to the hardware/vendor owner for repair or RMA.
- **Version or firmware mismatch:** block admission and schedule a supported
  change; do not install a driver to make one quick test pass.
- **NCCL or fabric test fails:** treat the node as unready; work with the
  network owner and do not narrow the test to hide the failure.
- **A node already has workloads:** cordon, coordinate drain with the
  cluster owner, and never kill workloads just to finish admission.
- **A test is unavailable:** record the gap and do not claim the gate passed.
  Get an owner-approved substitute and retain the evidence.

## Output

Provide:

1. Node, owner, hardware, GPU serials, kernel, driver, firmware, CUDA,
   runtime, DCGM, NIC, and topology.
2. Cordon state, every diagnostic command/result, per-GPU coverage, and
   XID/ECC counts.
3. Network/NCCL/MIG findings and the device-plugin/DCGM state.
4. Gate decision, exceptions with expiry, uncordon time, and post-admission
   workload result.
5. Remaining risk, repair/RMA ticket, and next review date.
