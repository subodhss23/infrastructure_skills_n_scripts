# Network

Read-only checks for TLS, DNS, and firewalld decisions.

| Script | Use it to |
| --- | --- |
| [`cert_chain_explainer.py`](cert_chain_explainer.py) | Inspect the served TLS chain, SANs, expiry, and verify result. |
| [`dns_path_check.py`](dns_path_check.py) | Compare recursive and authoritative DNS answers, TTLs, and DNSSEC. |
| [`firewall_explain.py`](firewall_explain.py) | Explain which firewalld zone entry allows a port. |

These tools only read; they never edit zones, resolvers, or certificates.
