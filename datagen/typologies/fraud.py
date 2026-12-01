"""Fraud typologies, each with easy / medium / hard variants.

Harder variants add what real launderers do to hide: more accounts, longer
time spans, split payments, plausible-looking notes, and normal-looking
activity mixed in.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from .. import config, names
from ..utils import channel_for, inr
from ..world import World
from .common import business_note, light_history, new_suspect, summary_cash, vague


# ----------------------------------------------------------- 1. structuring
def structuring(w: World, difficulty: str) -> None:
    """Many cash deposits just under the reporting threshold, then moved out in bulk."""
    r = w.rng
    T = config.CASH_THRESHOLD
    roles: dict[str, str] = {}
    occupation = lambda: r.choice(["self_employed", "homemaker", "student"])

    # --- 0. How many deposits, over how many days, how close to the threshold?
    n_dep, days, lo = {
        "easy":   (r.randint(8, 12),  r.randint(3, 6),  int(T * 0.9)),
        "medium": (r.randint(10, 14), r.randint(5, 8),  int(T * 0.8)),
        "hard":   (r.randint(12, 18), r.randint(8, 12), int(T * 0.6)),
    }[difficulty]
    t0 = w.scenario_start(needs_days=days + 9)  # leave room to move the money out

    # --- 1. Who deposits the cash?
    if difficulty == "easy":      # one account, deposits all just under the threshold
        dep = [new_suspect(w, t0, 25, 80, occupation=occupation())]
    elif difficulty == "medium":  # one person, two accounts in different cities
        a = new_suspect(w, t0, 25, 80, occupation=occupation())
        cust = w.customer_of(a)
        other_city = r.choice([c for c in names.CITIES if c != cust.city])
        b = w.add_account(cust, "SAVINGS", w.opened_before(t0, 20, 60),
                          branch_city=other_city).account_id
        light_history(w, b, t0 - timedelta(days=15), t0 - timedelta(days=1))
        dep = [a, b]
    else:                         # three different people ("smurfs"), wider amounts, longer
        dep = [new_suspect(w, t0, 25, 80, occupation=occupation()) for _ in range(3)]
    for a in dep:
        roles[a] = "structuring_account"

    # --- 2. Where does the money end up?
    ben = new_suspect(w, t0, 30, 120, business="trading")
    roles[ben] = "beneficiary"
    inter = new_suspect(w, t0, 20, 90) if difficulty == "hard" else None
    if inter:
        roles[inter] = "intermediate"

    # --- 3. The deposits, at several branches, each just under the threshold
    branches = r.sample(names.CITIES, r.randint(2, 4))
    owners = (dep * n_dep)[:n_dep]   # spread deposits evenly across depositor accounts
    r.shuffle(owners)
    key, totals, focal_deps = [], defaultdict(float), []
    for owner in owners:
        ts = w.dt((t0 + timedelta(days=r.randint(0, days - 1))).date(), 10, 16)  # bank hours
        amt = r.randrange(lo, T - 50, 10)
        tid = w.txn(ts, "CASH", owner, amt, "CASH_DEPOSIT", "Cash deposit", city=r.choice(branches))
        key.append(tid)
        totals[owner] += amt
        if owner == dep[0]:
            focal_deps.append((ts, amt, tid))
        if difficulty == "hard" and r.random() < 0.4:  # normal-looking purchases in between
            w.pay(ts + timedelta(hours=r.randint(1, 5)), owner, r.choice(w.merchants),
                  r.randint(200, 3000), "UPI", "purchase")
    focal_deps.sort()

    # --- 4. Move almost everything out in bulk
    out_ts = t0 + timedelta(days=days)
    target = inter or ben
    for a in dep:
        out_ts += timedelta(hours=r.randint(4, 36), minutes=r.randint(0, 59))
        total = totals[a] * r.uniform(0.90, 0.98)
        chunks = [total * 0.55, total * 0.45] if difficulty == "hard" else [total]
        for c in chunks:
            note = business_note(w) if difficulty == "hard" else vague(w)
            key.append(w.pay(out_ts, a, target, round(c), channel_for(c, r), note))
            out_ts += timedelta(hours=r.randint(1, 8), minutes=r.randint(0, 59))
    if inter:
        moved = sum(totals.values()) * 0.93
        key.append(w.pay(out_ts + timedelta(hours=r.randint(2, 20), minutes=r.randint(0, 59)),
                         inter, ben, round(moved),
                         channel_for(moved, r), business_note(w)))

    # --- 5. The beneficiary withdraws cash
    for _ in range(r.randint(1, 3)):
        w.txn(out_ts + timedelta(days=r.randint(1, 3), hours=r.randint(0, 6)), ben, "CASH",
              r.randrange(100_000, 400_000, 1000), "CASH_WITHDRAWAL", "Cash withdrawal at branch",
              city=w.accounts[ben].branch_city)

    # --- 6. Raise the alert and record the answer
    last_ts, _, last_tid = focal_deps[-1]
    w.finish_scenario(
        label="fraud", typology="structuring", difficulty=difficulty, focal=dep[0],
        trigger_txn=last_tid, trigger_ts=last_ts, rule="CASH_DEPOSITS_NEAR_THRESHOLD",
        summary=summary_cash([(t, a) for t, a, _ in focal_deps]),
        involved=list(roles), roles=roles, key_txns=key,
        expected_tools=["get_transactions", "trace_fund_flow", "get_account_profile"],
        narrative=(f"{len(dep)} recently opened account(s) received {n_dep} cash deposits just under "
                   f"{inr(T)} across {len(branches)} cities, then moved almost everything to "
                   f"{'an intermediate and then ' if inter else ''}one beneficiary who withdrew cash."),
    )


FRAUD_INJECTORS = {
    "structuring": structuring,
}