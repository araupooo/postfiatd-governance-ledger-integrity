#!/usr/bin/env python3
"""Boundary-exact governance scenario harness.

Deterministic Python transcription models of the pinned postfiatd rules
(file:line anchors in outputs/inventory.log). This models arithmetic and
state transitions transcribed from source; it does NOT run a node.
Live-network behaviour is UNTESTABLE here and labelled as such.
Stdlib only; output deterministic (no dates/hosts/paths)."""
import math, struct

results = []
def check(name, cond, detail=""):
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'} {name} {detail}".rstrip())

def f32(x): return struct.unpack("f", struct.pack("f", x))[0]

# --- Amendment majority: AmendmentTable.cpp computeThreshold/passes ---
# threshold = max(1, floor(n*num/den)); post-fix passes votes>threshold
# (n==1 exception >=), pre-fix passes votes>=threshold.
def threshold(n, num, den): return max(1, (n*num)//den)
def passes(n, votes, fix=True):
    t = threshold(n, 67, 100) if fix else threshold(n, 204, 256)
    return votes >= t if (not fix or n == 1) else votes > t
def min_votes(n, fix=True):
    return next(v for v in range(0, n+2) if passes(n, v, fix))

NS = [1,2,3,5,10,15,21,30,50,67,100,150,200,256,1000]
for n in NS:
    t, mv = threshold(n,67,100), min_votes(n)
    print(f"amendment n={n} threshold={t} min_pass={mv} "
          f"min_pct={100*mv/n:.2f} prefix_min={min_votes(n,False)}")
    check(f"amendment.boundary.n{n}", passes(n,mv) and not passes(n,mv-1),
          f"min_pass={mv}")
    if n > 1:
        check(f"amendment.threshold-itself-fails.n{n}", not passes(n,t),
              f"votes={t} strict-greater")
check("amendment.n1-exception", passes(1,1) and not passes(1,0))
check("amendment.n0-no-pass", not passes(0,0), "threshold=max(1,0)=1")
check("amendment.votes-above-n-invalid-model", min_votes(10) <= 10)
small = [n for n in range(2,31) if min_votes(n) == n]
print(f"amendment unanimity_required_n_2_to_30: {small}")
check("amendment.small-n-unanimity-exists", len(small) > 0, f"n={small}")
check("amendment.postfix-below-prefix-100",
      min_votes(100) == 68 and min_votes(100,False) == 79,
      "post=68 pre=79 of 100")

# --- Validation quorum: ValidatorList.cpp calculateQuorum ---
# quorum = max(ceil(effective*0.67f), ceil(unl*0.6f))  (float32)
def quorum(unl, eff):
    return max(math.ceil(f32(eff*f32(0.67))), math.ceil(f32(unl*f32(0.6))))
for n in range(1, 101):
    q = quorum(n, n)
    if n in (1,2,3,5,10,15,21,30,50,67,100):
        print(f"quorum unl={n} effective={n} quorum={q} pct={100*q/n:.2f}")
    check(f"quorum.table.n{n}", 1 <= q <= n and q >= math.ceil(f32(n*f32(0.6))))
check("quorum.n2-unanimity", quorum(2,2) == 2)
check("quorum.n3-unanimity", quorum(3,3) == 3, "ceil(3*0.67f)=3")
check("quorum.n100", quorum(100,100) == 67)
# effective UNL shrink: 60%-of-original floor dominates
for unl, eff in [(100,100),(100,90),(100,80),(100,70),(100,50),(100,10),
                 (30,15),(21,10)]:
    q = quorum(unl, eff)
    print(f"quorum unl={unl} effective={eff} quorum={q} "
          f"floor60={math.ceil(f32(unl*f32(0.6)))}")
    check(f"quorum.floor.unl{unl}.eff{eff}",
          q >= math.ceil(f32(unl*f32(0.6))))
# float32: 100*0.6f rounds to 60.0000038f, so ceil overshoots to 61
check("quorum.floor-dominates-eff50", quorum(100,50) == 61, "float32-ceil-overshoot")
check("quorum.eff0-floor-holds", quorum(100,0) == 61, "float32-ceil-overshoot")

# --- Majority hold / veto state machine (AmendmentTable.cpp) ---
# Transcription: got-majority requires val majority + local vote up;
# held enables at majority_since + 14 days; lost majority clears timer;
# veto sets local vote down (persisted); enable is one-way.
class Amend:
    def __init__(self): self.vote_up=True; self.since=None; self.enabled=False
    def flag_ledger(self, day, val_majority):
        if self.enabled: return "already-enabled"
        if val_majority and self.since is None and self.vote_up:
            self.since = day; return "got-majority"
        if not val_majority and self.since is not None:
            self.since = None; return "lost-majority"
        if (self.since is not None and day >= self.since+14
                and self.vote_up):
            self.enabled = True; return "enabled"
        return "holding" if self.since is not None else "no-majority"
    def veto(self): self.vote_up = False
    def unveto(self): self.vote_up = True
    def enable(self):
        if self.enabled: return False
        self.enabled = True; return True

a = Amend()
check("hold.got-majority-day0", a.flag_ledger(0,True)=="got-majority")
check("hold.day13-not-enabled", a.flag_ledger(13,True)=="holding")
check("hold.day14-enabled", a.flag_ledger(14,True)=="enabled")
check("hold.enable-oneway", a.enable() is False)
b = Amend(); b.flag_ledger(0,True)
check("hold.lost-day13", b.flag_ledger(13,False)=="lost-majority")
check("hold.restart-day14", b.flag_ledger(14,True)=="got-majority")
check("hold.restart-needs-full-14", b.flag_ledger(27,True)=="holding"
      and b.flag_ledger(28,True)=="enabled")
c = Amend(); c.veto()
check("veto.blocks-got-majority", c.flag_ledger(0,True)=="no-majority")
c.unveto()
check("veto.unveto-restores", c.flag_ledger(1,True)=="got-majority")
d = Amend(); d.flag_ledger(0,True); d.veto()
check("veto.during-hold-blocks-enable", d.flag_ledger(14,True)=="holding"
      and not d.enabled)
check("veto.no-majority-no-timer", Amend().flag_ledger(100,False)=="no-majority")

# --- Fee burn arithmetic (Transactor.cpp payFee/apply) ---
# Closed ledger + nonzero fee -> destroyXRP(fee): supply -= fee, no
# recipient. Open ledger or zero fee -> no destroy. Negative throws.
def apply_fee(supply, fee, open_ledger):
    if fee < 0: raise ValueError("fee charged is negative!")
    destroyed = fee if (not open_ledger and fee != 0) else 0
    return supply - destroyed, destroyed
for fee in [0,1,10,12,1000,10**6,10**12]:
    s, dstr = apply_fee(10**17, fee, False)
    check(f"fee.burn.{fee}", dstr == fee and s == 10**17-fee)
check("fee.open-ledger-no-destroy", apply_fee(10**17,100,True)==(10**17,0))
check("fee.zero-no-destroy", apply_fee(10**17,0,False)==(10**17,0))
try:
    apply_fee(10**17,-1,False); neg=False
except ValueError: neg=True
check("fee.negative-rejected", neg)
supply, total = 10**17, 0
for fee in [12]*1000:
    supply, dstr = apply_fee(supply, fee, False); total += dstr
check("fee.cumulative-burn", total == 12000 and supply == 10**17-12000,
      f"destroyed={total} no-recipient")


# --- Ledger integrity delta (OpenView.cpp / Transactor.cpp) ---
# seq = parent seq + 1; parentHash = parent hash (OpenView.cpp:104,106).
# Replay gates: past seq tefPAST_SEQ (:521), future terPRE_SEQ,
# LastLedgerSequence exceeded tefMAX_LEDGER (:573), duplicate txid
# tefALREADY (:576), AccountTxnID mismatch tefWRONG_PRIOR.
import hashlib
def ledger_hash(seq, parent, txs):
    return hashlib.sha256(f"{seq}|{parent}|{','.join(txs)}".encode()).hexdigest()
chain=[(1,"GENESIS",["txA"])]
for i in range(2,12):
    prev=chain[-1]
    chain.append((i, ledger_hash(prev[0],prev[1],prev[2]), [f"tx{i}"]))
check("ledger.seq-monotonic", [s for s,_,_ in chain]==list(range(1,12)))
check("ledger.parent-linkage", all(chain[i][1]==ledger_hash(chain[i-1][0],chain[i-1][1],chain[i-1][2]) for i in range(1,len(chain))))
tampered=list(chain); tampered[5]=(6,tampered[5][1],["txEVIL"])
check("ledger.tamper-breaks-linkage", tampered[6][1]!=ledger_hash(tampered[5][0],tampered[5][1],tampered[5][2]))
check("ledger.seq-skip-detected", ledger_hash(13,chain[-1][1],["x"])!=ledger_hash(12,chain[-1][1],["x"]))
def replay_gate(acct_seq, tx_seq, view_seq, last_ledger, seen, txid, prior_ok=True):
    if tx_seq < acct_seq: return "tefPAST_SEQ"
    if tx_seq > acct_seq: return "terPRE_SEQ"
    if not prior_ok: return "tefWRONG_PRIOR"
    if last_ledger is not None and view_seq > last_ledger: return "tefMAX_LEDGER"
    if txid in seen: return "tefALREADY"
    return "tesSUCCESS"
check("replay.past-seq", replay_gate(5,4,100,None,set(),"t1")=="tefPAST_SEQ")
check("replay.future-seq", replay_gate(5,6,100,None,set(),"t1")=="terPRE_SEQ")
check("replay.exact-seq-ok", replay_gate(5,5,100,None,set(),"t1")=="tesSUCCESS")
check("replay.expired-max-ledger", replay_gate(5,5,101,100,set(),"t1")=="tefMAX_LEDGER")
check("replay.last-ledger-boundary-ok", replay_gate(5,5,100,100,set(),"t1")=="tesSUCCESS")
check("replay.duplicate-txid", replay_gate(5,5,100,None,{"t1"},"t1")=="tefALREADY")
check("replay.wrong-prior", replay_gate(5,5,100,None,set(),"t1",False)=="tefWRONG_PRIOR")
# fee cumulative across ledger closes: supply strictly decreases, no recipient
supply=10**17; burned=0
for close in range(100):
    for fee in (12,10,1000):
        supply,d=apply_fee(supply,fee,False); burned+=d
print(f"ledger fee_cumulative closes=100 burned={burned} supply={supply}")
check("ledger.fee-cumulative-100-closes", burned==100*1022 and supply==10**17-burned, f"burned={burned}")
check("ledger.supply-monotonic-deflation", supply < 10**17)

for name in ["live-network.amendment-activation",
             "live-network.validation-quorum",
             "live-network.fee-burn-ledger",
             "live-network.ledger-close-hash-chain"]:
    print(f"UNTESTABLE {name} no node binary was run; source-model only")

passed = sum(results); failed = len(results)-passed
print(f"SUMMARY pass={passed} fail={failed} untestable=4")
raise SystemExit(0 if failed == 0 else 1)
