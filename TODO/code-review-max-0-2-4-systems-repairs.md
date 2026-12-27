# Repair 0.2.4 smoke stderr pipe and gate UTF-8 decoding

```
Status:   open
Progress: 0 of 2 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-26 (code-review max (2026-12-26))
```

## Objective

Repair 0.2.4 smoke script stderr deadlock risk and missing explicit UTF-8
subprocess decoding in gate scripts surfaced by code-review max.

## Tasks

- [ ] T1 | Read StandardError asynchronously in smoke_middle Invoke-SplitStreams
- [ ] T2 | Pass explicit UTF-8 encoding to gate subprocess calls
