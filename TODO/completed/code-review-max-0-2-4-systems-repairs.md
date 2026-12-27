# Repair 0.2.4 smoke stderr pipe and gate UTF-8 decoding

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-26 (code-review max (2026-12-26))
```

## Objective

Repair 0.2.4 smoke script stderr deadlock risk and missing explicit UTF-8
subprocess decoding in gate scripts surfaced by code-review max.

## Tasks

- [x] T1 | smoke_middle Invoke-SplitStreams reads StandardError async | 04c0d937 | Read
      StandardError asynchronously in smoke_middle Invoke-SplitStreams
- [x] T2 | Explicit UTF-8 encoding added to gate subprocess calls | 04c0d937 | Pass
      explicit UTF-8 encoding to gate subprocess calls
