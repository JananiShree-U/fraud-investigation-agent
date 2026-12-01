"""Helpers shared by the fraud and benign scenario injectors.

Alert summaries are built by the SAME functions for fraud and benign cases,
so the alert text never gives away the answer.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .. import config
from ..utils import fmt_duration, inr
from ..world import World

VAGUE_NOTES = ["payment", "trf", "transfer", "settlement", "", "amt", "pmt", "funds"]
BUSINESS_NOTES = ["goods supply inv {n}", "consulting fee inv {n}", "advance for order {n}",
                  "material purchase {n}", "service charges {n}", "freight bill {n}"]


def vague(w: World) -> str:
    return w.rng.choice(VAGUE_NOTES)


def business_note(w: World) -> str:
    """Plausible-looking notes that hard cases use to look legitimate."""
    return w.rng.choice(BUSINESS_NOTES).format(n=w.rng.randint(1000, 9999))


def light_history(w: World, acct: str, start: datetime, end: datetime) -> None:
    """A thin layer of ordinary activity, so new accounts are not obviously empty shells."""
    r = w.rng
    if end <= start:
        return
    # Only people whose accounts were already open can send money.
    senders = [a for a in w.background_individuals if w.accounts[a].open_date <= start.date()]
    for _ in range(r.randint(2, 6)):
        w.pay(w.between(start, end), r.choice(senders), acct,
              r.randint(5, 80) * 100, "UPI", r.choice(["", "thanks", "return", "share"]))
    for _ in range(r.randint(3, 10)):
        w.pay(w.between(start, end), acct, r.choice(w.merchants),
              round(r.lognormvariate(6.0, 0.8)), "UPI", "purchase")


def new_suspect(w: World, ref: datetime, lo_days: int = 20, hi_days: int = 90, *,
                occupation: str | None = None, business: str | None = None,
                city: str | None = None) -> str:
    """A recently opened account controlled by a fraud network, with light history."""
    r = w.rng
    opened = w.opened_before(ref, lo_days, hi_days)
    if business:
        name = (f"{r.choice(['Shree', 'Global', 'Prime', 'Star', 'Ace', 'Royal'])} "
                f"{r.choice(['Traders', 'Enterprises', 'Solutions', 'Impex', 'Ventures'])}")
        _, acct = w.new_business(opened=opened, category=business, name=name, city=city)
    else:
        occupation = occupation or r.choice(["student", "self_employed", "unemployed", "salaried"])
        income = w.income_for(occupation) if occupation != "salaried" else r.randint(12, 25) * 1000
        kyc = r.choices(["low", "medium", "high"], [0.5, 0.35, 0.15])[0]
        _, acct = w.new_person(opened=opened, city=city, occupation=occupation, income=income,
                               kyc_risk=kyc)
    opened_dt = datetime.combine(opened, datetime.min.time(), config.IST) + timedelta(days=1)
    light_history(w, acct.account_id, max(config.WORLD_START, opened_dt), ref - timedelta(days=1))
    w.core_reserved.add(acct.account_id)
    return acct.account_id


# ------------------------------------------------- alert summary templates
def summary_cash(deposits: list[tuple[datetime, float]]) -> str:
    amts = [a for _, a in deposits]
    days = (max(t for t, _ in deposits) - min(t for t, _ in deposits)).days + 1
    return (f"{len(amts)} cash deposits between {inr(min(amts))} and {inr(max(amts))} "
            f"(each below {inr(config.CASH_THRESHOLD)}) within {days} days, "
            f"total {inr(sum(amts))}.")


def summary_round_trip(sent: float, returned: float, elapsed: timedelta) -> str:
    return (f"Account received back {inr(returned)} within {fmt_duration(elapsed)} of sending "
            f"{inr(sent)} out; funds may have round-tripped.")


def summary_fan(n_in: int, n_senders: int, total_in: float, hours: float, total_out: float) -> str:
    return (f"{n_in} incoming credits from {n_senders} different accounts totalling "
            f"{inr(total_in)} within {hours:.0f} hours, followed by outgoing transfers of "
            f"{inr(total_out)}.")