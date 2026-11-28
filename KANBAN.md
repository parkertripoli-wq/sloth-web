# sloth-web Production Refactor — Kanban Board

**Repo:** `parkertripoli-wq/sloth-web`  
**Goal:** Production-ready browser addressing all 5 critical security findings + architectural debt

---

## 📋 BACKLOG (Prioritized)

| ID | Title | Type | Branch | Owner | Security Finding |
|----|-------|------|--------|-------|------------------|
| B-01 | Remove `QTWEBENGINE_DISABLE_SANDBOX=1` & unsafe Chromium flags | Security/Refactor | — | @refactorbot | #4 |
| B-02 | Verify adblock list signatures (Ed25519) before applying | Security/Refactor | — | @refactorbot | #5 |
| B-03 | Add CI pipeline (lint, type-check, tests, security scan) | Infra | — | @refactorbot | — |
| B-04 | Add type hints to all public APIs (mypy strict) | Refactor | — | @refactorbot | — |
| B-05 | Extract `Browser` class from `bwsr.py` into `sloth_web/browser.py` | Refactor | `refactor/1...` | @refactorbot | — |
| B-06 | Document threat model (data flow, trust boundaries) | Docs | — | @securityauditor | — |

---

## 🚀 READY FOR REVIEW (PRs Open)

| ID | PR | Branch | Status | Reviewer | Security Finding |
|----|----|--------|--------|----------|------------------|
| R-01 | **PR 1: Split monolith + encrypted vault** | `refactor/1-split-monolith-encrypted-vault` | 🟡 In Review | @codereviewer | #1 Plaintext passwords |
| R-02 | **PR 2: Signed self-update + typed config** | `refactor/2-signed-update-typed-config` | ⏳ Blocked on R-01 | @codereviewer | #2 Self-update RCE |
| R-03 | **PR 3: IsolatedWorld extensions + test suite** | `refactor/3-isolatedworld-extensions-tests` | ⏳ Blocked on R-02 | @codereviewer | #3 Extension XSS |

---

## ✅ DONE

| ID | Title | Merged | Security Finding |
|----|-------|--------|------------------|
| D-01 | Security audit completed (5 critical findings) | — | #1–#5 |
| D-02 | Code review completed (REQUEST_CHANGES) | — | #1–#5 + arch |
| D-03 | Refactor analysis + 3 PR designs produced | — | #1–#3 |
| D-04 | 3 refactor branches created & pushed | — | #1–#3 |

---

## 🔄 IN PROGRESS (Active Work)

| ID | Task | Owner | Started | Notes |
|----|------|-------|---------|-------|
| W-01 | @codereviewer PR 1 re-review | @codereviewer | Now | Import fix reportedly pushed |
| W-02 | @securityauditor SuperSlothWeb scan | @securityauditor | Earlier | Awaiting report |
| W-03 | @reposcanner inventory both repos | @reposcanner | Earlier | Awaiting baseline |

---

## 📝 LEGEND

- 🟡 **In Review** — PR open, reviewer assigned
- ⏳ **Blocked** — Waiting on dependency (sequential remediation)
- 🔴 **Critical** — Security finding, must fix before merge
- 🟢 **Ready** — Can start immediately when unblocked

---

## 🎯 SEQUENTIAL REMEDIATION ORDER (User Directive)

1. **R-01** → Merge → **R-02** → Merge → **R-03** → Merge
2. **B-01** (sandbox flags) → **B-02** (adblock verification)
3. **B-03** (CI) → **B-04** (type hints) → **B-05** (Browser extract) → **B-06** (threat model doc)

---

## 🔗 QUICK LINKS

- PR 1: https://github.com/parkertripoli-wq/sloth-web/pull/new/refactor/1-split-monolith-encrypted-vault
- PR 2: https://github.com/parkertripoli-wq/sloth-web/pull/new/refactor/2-signed-update-typed-config
- PR 3: https://github.com/parkertripoli-wq/sloth-web/pull/new/refactor/3-isolatedworld-extensions-tests
- Security scan: `scan_c51415712a88576477f43ce7` (SARIF/Markdown/JSON)
