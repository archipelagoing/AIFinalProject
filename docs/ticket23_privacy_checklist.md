# Privacy Adversarial Checklist — CMP-1128-D1-02

- [x] Malicious non-UTF8 import rejected
- [x] Oversized (>5 MB) import rejected
- [x] Control-character filename rejected
- [x] Path-traversal filename rejected
- [x] Export produces local-only JSON sections
- [x] Deletion clears all app-level tables
- [x] No sensitive filename or payload tokens leaked to logs
- [x] `scripts/audit_privacy.py` passes

Signed: Dev 1 (ipranavkm)