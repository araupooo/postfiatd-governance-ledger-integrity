# postfiatd governance + ledger-integrity audit evidence pack

Commit-pinned audit of amendment activation/veto paths, validator quorum
thresholds, fee/treasury controls, and ledger-integrity controls
(hash-chain linkage, sequence/replay gates, cumulative fee burn) in
postfiatd, with a boundary-exact deterministic scenario harness.

## Pinned upstream

- Upstream: https://github.com/postfiatorg/postfiatd.git
- Pinned commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
- Scope: `src/` + `include/` C++ sources at that commit only. Other
  commits/branches are UNSUPPORTED (claim C-16). No node binary was run;
  live-network behaviour is UNTESTABLE (C-17..C-20). The harness is a
  deterministic Python transcription model of the cited source rules.

## Toolchain

Python 3.12 standard library only. CI: ubuntu-24.04, actions/checkout@v4.

## Reproduce

```sh
python3 scripts/verify_digests.py
python3 scripts/inventory.py <postfiatd-checkout-at-pinned-commit> > /tmp/inventory.log
diff outputs/inventory.log /tmp/inventory.log
python3 scripts/harness.py > /tmp/harness.log
diff outputs/harness.log /tmp/harness.log
```

Both outputs are deterministic: no dates, hostnames, absolute paths, or
file counts, so CI diffs them byte-identically.

## Headline results (fresh runs, unedited in `outputs/`)

- Harness: `SUMMARY pass=182 fail=0 untestable=4` (`outputs/harness.log`).
- Amendment majority (post-fix): threshold `max(1, floor(n*67/100))`,
  passes only with votes **strictly greater** than threshold; minimum
  passing votes at n=100 is 68, at n=3 and n=2 unanimity is required.
- Validation quorum: `max(ceil(effective*0.67f), ceil(unl*0.6f))`;
  n=100 -> 67, n=3 -> 3, n=2 -> 2; the 60% floor at unl=100 evaluates
  to 61 under float32 ceil, not 60.
- Majority hold is 2 weeks (`defaultAmendmentMajorityTime`); losing
  majority restarts the timer; local veto blocks the got-majority
  transition; enable is one-way.
- Fees are burned (`destroyXRP`), never routed to a treasury:
  `term_hits treasury: 0` in the pinned tree (`outputs/inventory.log`).
- Inventory anchors: 23/23 found at the cited file:line positions.
- Ledger delta: seq = parent+1 and parentHash linkage
  (OpenView.cpp:104,106); replay gates tefPAST_SEQ/tefMAX_LEDGER/
  tefALREADY/tefWRONG_PRIOR (Transactor.cpp:521,569,573,576);
  100-close cumulative fee burn 102200, no recipient.

## Delta vs prior governance pack

Baseline: postfiatd-governance-audit-boundaries (169 PASS, anchors
17/17, claims C-01..C-19, findings F-01..F-07). This release adds:
ledger hash-chain/sequence model, replay-gate matrix, 100-close
cumulative fee burn (13 new harness checks, 182 PASS total), 6 new
inventory anchors (23/23), claims C-20..C-23, findings F-08..F-09,
and a fourth UNTESTABLE label (live ledger-close hash chain).
Governance boundary results are re-run fresh and unchanged.

## Layout

- `interface-inventory.md` — file:line inventory of governance controls
- `capability-matrix.md` — supported / unsupported / untested matrix
- `findings.md` — severity-ranked findings F-01..F-09, mapped to claims
- `claim-evidence-index.md` — claims C-01..C-23 with evidence labels
- `scripts/` — `inventory.py`, `harness.py`, `verify_digests.py`
- `outputs/` — unedited `inventory.log`, `harness.log`
- `fresh-clone-transcript.md` — clean-copy reproduction transcript
- `SHA256SUMS`, `manifest.json` — integrity manifest. **Primary digest
  = SHA-256 of the `SHA256SUMS` file itself** (full 64-char hex),
  recorded in `manifest.json` and printed by `scripts/verify_digests.py`.

## Published links

- Repository: https://github.com/araupooo/postfiatd-governance-ledger-integrity
- Raw harness output: https://raw.githubusercontent.com/araupooo/postfiatd-governance-ledger-integrity/main/outputs/harness.log
- Raw inventory: https://raw.githubusercontent.com/araupooo/postfiatd-governance-ledger-integrity/main/outputs/inventory.log
- Raw claim-evidence index: https://raw.githubusercontent.com/araupooo/postfiatd-governance-ledger-integrity/main/claim-evidence-index.md
- Raw fresh-clone transcript: https://raw.githubusercontent.com/araupooo/postfiatd-governance-ledger-integrity/main/fresh-clone-transcript.md
- Raw SHA-256 manifest: https://raw.githubusercontent.com/araupooo/postfiatd-governance-ledger-integrity/main/SHA256SUMS
- Clean-runner CI: https://github.com/araupooo/postfiatd-governance-ledger-integrity/actions
