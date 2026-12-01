"""Background population and 90 days of normal banking activity.

This is the noise the agent must see through. It deliberately includes things
that look suspicious on their own but are innocent: families sharing a device
or Wi-Fi, businesses paying many staff, cash deposits near the threshold,
friends paying each other in loops, and brand-new accounts.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from . import config, names
from .utils import MONTHS, at, days_between, month_starts
from .world import World

# How each kind of small business earns money.
CATEGORY_PROFILES = {
    "kirana":     dict(upi=(3, 8), upi_amt=(40, 1500),  cash_every=(1, 2), cash=(6_000, 30_000)),
    "pharmacy":   dict(upi=(2, 6), upi_amt=(80, 2500),  cash_every=(1, 3), cash=(5_000, 28_000)),
    "restaurant": dict(upi=(4, 9), upi_amt=(150, 3000), cash_every=(1, 2), cash=(8_000, 35_000)),
    "hardware":   dict(upi=(1, 4), upi_amt=(200, 8000), cash_every=(2, 4), cash=(10_000, 40_000)),
    "bakery":     dict(upi=(3, 7), upi_amt=(30, 800),   cash_every=(1, 3), cash=(3_000, 15_000)),
    "salon":      dict(upi=(2, 5), upi_amt=(100, 2000), cash_every=(2, 4), cash=(2_000, 12_000)),
}

P2P_NOTES = ["dinner", "thanks", "movie", "petrol", "gift", "lunch share", "cab", "",
             "return", "groceries", "birthday", "tickets", "chai"]


# =============================================================== population
def build_background(w: World, scale: float = 1.0) -> None:
    """Create everyone, then simulate 90 days of their banking."""
    r = w.rng
    old = lambda: w.opened_years_before_world(1, 12)

    for name in names.EMPLOYERS[:max(5, int(config.N_EMPLOYERS * scale))]:
        _, acct = w.new_business(opened=w.opened_years_before_world(3, 20),
                                 category="corporate", name=name, segment="employer")
        w.employers.append(acct.account_id)

    for name, cat in names.MERCHANTS:
        _, acct = w.new_business(opened=old(), category=cat, name=name, segment="merchant")
        w.merchants.append(acct.account_id)
        if cat == "utility":
            w.billers.append(acct.account_id)

    for _ in range(max(4, int(config.N_SUPPLIERS * scale))):
        nm = f"{r.choice(names.SHOP_PREFIXES)} {r.choice(names.SUPPLIER_SUFFIXES)}"
        _, acct = w.new_business(opened=old(), category="wholesale_supplier", name=nm,
                                 segment="supplier")
        w.suppliers.append(acct.account_id)

    _make_individuals(w, int(config.N_INDIVIDUALS * scale))

    for _ in range(max(6, int(config.N_SMALL_BUSINESSES * scale))):
        _, acct = w.new_business(opened=old(), category=r.choice(list(CATEGORY_PROFILES)))
        w.businesses.append(acct.account_id)
        setup_business_profile(w, acct.account_id)

    # Now simulate everyone's activity.
    for a in w.background_individuals:
        simulate_individual(w, a)
        if w.profile[a].get("second"):
            _simulate_own_transfers(w, a, w.profile[a]["second"])
    for a in w.businesses:
        simulate_business(w, a)
    _simulate_employers(w)
    _simulate_suppliers(w)


def _make_individuals(w: World, n: int) -> None:
    """People are created in households: members share a surname, address and home Wi-Fi."""
    r = w.rng
    created = 0
    while created < n:
        size = r.choices([1, 2, 3, 4], [0.65, 0.2, 0.1, 0.05])[0]
        city = r.choice(names.CITIES)
        surname = r.choice(names.SURNAMES)
        address = w.address(city)
        home_ip = w.ip()
        family_tablet = w.device() if size > 1 and r.random() < 0.15 else None
        members = []
        for m in range(size):
            if m == 0:
                occ = r.choices(["salaried", "self_employed", "retired"], [0.75, 0.15, 0.10])[0]
            else:
                occ = r.choices(["salaried", "student", "homemaker", "retired"],
                                [0.40, 0.30, 0.25, 0.05])[0]
            # About 6% of accounts are opened during the simulated period itself,
            # so "new account" alone never means fraud.
            if r.random() < 0.06:
                opened = w.between(config.WORLD_START, config.WORLD_END - timedelta(days=20)).date()
            else:
                opened = w.opened_years_before_world(0.2, 15)
            devices = [w.device()] + ([family_tablet] if family_tablet else [])
            household = size > 1
            _, acct = w.new_person(opened=opened, city=city, occupation=occ,
                                   surname=surname if household else None,
                                   address=address if household else None,
                                   home_ip=home_ip if household else None,
                                   devices=devices)
            members.append(acct.account_id)
            w.background_individuals.append(acct.account_id)
            created += 1
        for a in members:
            setup_individual_profile(w, a, household=[m for m in members if m != a])


def setup_individual_profile(w: World, acct_id: str, household: list[str] | None = None) -> dict:
    """Decide who pays this person, and whom they pay."""
    r = w.rng
    cust = w.customer_of(acct_id)
    prof = w.profile.setdefault(acct_id, {})
    prof["household"] = household or []
    if cust.occupation == "salaried":
        prof["employer"] = r.choice(w.employers)
    prof["billers"] = r.sample(w.billers, k=min(len(w.billers), r.randint(2, 3)))
    prof["merchants"] = r.sample(w.merchants, k=min(len(w.merchants), r.randint(5, 9)))

    others = [a for a in w.background_individuals if a != acct_id]
    same_city = [a for a in others if w.accounts[a].branch_city == cust.city]
    friends = [r.choice(same_city if same_city and r.random() < 0.7 else others)
               for _ in range(r.randint(2, 6))] if others else []
    prof["friends"] = list(dict.fromkeys(friends))  # remove duplicates, keep order

    pays_rent = cust.occupation in ("salaried", "self_employed") and r.random() < 0.35
    prof["landlord"] = r.choice(same_city or others) if pays_rent and others else None

    if cust.occupation in ("student", "homemaker"):
        earners = [h for h in prof["household"]
                   if w.customer_of(h).occupation in ("salaried", "self_employed", "retired")]
        prof["supporter"] = earners[0] if earners else (r.choice(others) if others else None)

    if cust.occupation == "salaried" and r.random() < 0.10:  # some people own a second account
        prof["second"] = w.add_account(cust, "SAVINGS",
                                       w.opened_years_before_world(0.5, 8)).account_id
    return prof


def setup_business_profile(w: World, acct_id: str) -> dict:
    r = w.rng
    prof = w.profile.setdefault(acct_id, {})
    prof["suppliers"] = r.sample(w.suppliers, k=min(len(w.suppliers), r.randint(1, 3)))
    prof["staff"] = r.sample(w.background_individuals, k=min(r.randint(0, 3), len(w.background_individuals)))
    prof["landlord"] = r.choice(w.background_individuals) if r.random() < 0.5 else None
    return prof


# =============================================================== simulation
def _is_open(w: World, ref: str, ts: datetime) -> bool:
    """True for CASH/EXT counterparties, or accounts already opened by ts."""
    return ref not in w.accounts or w.accounts[ref].open_date <= ts.date()


def _window(w: World, acct_id: str, start: datetime | None, end: datetime | None):
    """Activity can't start before the account was opened, or outside the world period."""
    s = max(start or config.WORLD_START, at(w.accounts[acct_id].open_date, 9))
    e = min(end or config.WORLD_END, config.WORLD_END)
    return s, e


def simulate_individual(w: World, acct_id: str, start: datetime | None = None,
                        end: datetime | None = None) -> None:
    """Income, shopping, bills, rent, payments to friends and ATM withdrawals."""
    r = w.rng
    s, e = _window(w, acct_id, start, end)
    if s >= e:
        return
    cust = w.customer_of(acct_id)
    prof = w.profile[acct_id]
    income = cust.declared_monthly_income
    spend_scale = max(0.6, min(3.0, (income or 12_000) / 35_000))  # richer people spend more

    def emit(ts: datetime, src: str, dst: str, *args, **kwargs):
        # Skip anything outside the window, or touching an account not yet opened.
        if s <= ts <= e and _is_open(w, src, ts) and _is_open(w, dst, ts):
            w.pay(ts, src, dst, *args, **kwargs)

    for m0 in month_starts(s, e):
        mon = MONTHS[m0.month - 1]
        next_month = date(m0.year + (m0.month == 12), m0.month % 12 + 1, 1)
        last_day = (next_month - timedelta(days=1)).day

        def day(lo: int, hi: int) -> date:
            return m0.replace(day=min(last_day, r.randint(lo, hi)))

        # --- income
        occ = cust.occupation
        if occ == "salaried":
            emp = prof["employer"]
            emp_short = w.customer_of(emp).name.split()[0].upper()
            emit(w.dt(day(1, 2), 9, 13), emp, acct_id, income * r.uniform(0.97, 1.03),
                 "NEFT", f"SALARY {mon} {emp_short}")
        elif occ == "retired":
            emit(w.dt(day(1, 3), 9, 13), "EXT:Pension Disbursing Office", acct_id, income,
                 "NEFT", f"PENSION {mon}")
        elif occ == "self_employed":
            for _ in range(r.randint(2, 5)):
                emit(w.dt(day(1, last_day)), "EXT:Client Payment", acct_id,
                     max(2000, income / 3 * r.uniform(0.5, 1.4)), "NEFT",
                     r.choice(["professional fees", "invoice", "work payment"]))
        elif occ in ("student", "homemaker") and prof.get("supporter"):
            amt = r.randint(3, 15) * 1000 if occ == "student" else r.randint(8, 25) * 1000
            emit(w.dt(day(1, 6)), prof["supporter"], acct_id, amt, "UPI",
                 "pocket money" if occ == "student" else "household expenses")

        # --- shopping: lots of small payments, a few bigger ones (log-normal)
        for _ in range(r.randint(6, 18)):
            amt = min(25_000, max(40, r.lognormvariate(6.2, 0.9) * spend_scale))
            emit(w.dt(day(1, last_day)), acct_id, r.choice(prof["merchants"]), round(amt),
                 "UPI" if r.random() < 0.7 else "CARD_POS", "purchase")

        # --- bills
        for b in prof["billers"]:
            emit(w.dt(day(5, 15)), acct_id, b, r.randint(300, 3500), "UPI",
                 f"{w.customer_of(b).name.split()[0].upper()} BILL {mon}")

        # --- rent
        if prof.get("landlord"):
            emit(w.dt(day(1, 5)), acct_id, prof["landlord"],
                 round(income * r.uniform(0.20, 0.32), -2), "UPI", f"RENT {mon}")

        # --- friends
        for _ in range(r.randint(0, 4)):
            if prof["friends"]:
                emit(w.dt(day(1, last_day)), acct_id, r.choice(prof["friends"]),
                     r.randint(2, 60) * 100, "UPI", r.choice(P2P_NOTES))

        # --- cash withdrawals
        for _ in range(r.randint(0, 3)):
            ts = w.dt(day(1, last_day), 7, 23)
            if s <= ts <= e:
                w.txn(ts, acct_id, "CASH", r.randint(1, 10) * 1000, "ATM_WITHDRAWAL",
                      "ATM cash", city=cust.city)


def _simulate_own_transfers(w: World, acct_id: str, second: str) -> None:
    """People with two accounts move some savings across a few days after payday."""
    r = w.rng
    income = w.customer_of(acct_id).declared_monthly_income
    for m0 in month_starts(config.WORLD_START, config.WORLD_END):
        ts = w.dt(m0.replace(day=r.randint(3, 10)))
        if _is_open(w, acct_id, ts) and _is_open(w, second, ts):
            w.pay(ts, acct_id, second, round(income * r.uniform(0.1, 0.4), -2), "IMPS",
                  "self transfer")


def simulate_business(w: World, acct_id: str, start: datetime | None = None,
                      end: datetime | None = None, cash_amount=None) -> None:
    """Daily customer payments, regular cash deposits, weekly suppliers, monthly staff and rent.

    cash_amount: optional function returning a deposit amount; Step 5 uses it
    to give one business a specific deposit pattern.
    """
    r = w.rng
    s, e = _window(w, acct_id, start, end)
    acct = w.accounts[acct_id]
    prof = w.profile[acct_id]
    p = CATEGORY_PROFILES.get(acct.business_category, CATEGORY_PROFILES["kirana"])
    next_cash_day = s.date()
    supplier_weekday = r.randint(0, 6)

    def emit(ts: datetime, src: str, dst: str, *args, **kwargs):
        # Skip anything outside the window, or touching an account not yet opened.
        if s <= ts <= e and _is_open(w, src, ts) and _is_open(w, dst, ts):
            w.pay(ts, src, dst, *args, **kwargs)

    for d in days_between(s, e):
        for _ in range(r.randint(*p["upi"])):
            emit(w.dt(d, 9, 21), r.choice(w.background_individuals), acct_id,
                 r.randint(*p["upi_amt"]), "UPI", "purchase")

        if d >= next_cash_day:
            amt = cash_amount() if cash_amount else r.randrange(p["cash"][0], p["cash"][1], 100)
            ts = w.dt(d, 16, 19)
            if s <= ts <= e:
                w.txn(ts, "CASH", acct_id, amt, "CASH_DEPOSIT", "Cash deposit", city=acct.branch_city)
            next_cash_day = d + timedelta(days=r.randint(*p["cash_every"]))

        if d.weekday() == supplier_weekday and prof["suppliers"]:
            emit(w.dt(d, 10, 17), acct_id, r.choice(prof["suppliers"]),
                 r.randrange(10_000, 60_000, 500), "NEFT", f"Stock purchase inv {r.randint(1000, 9999)}")

        if d.day == 5:
            mon = MONTHS[d.month - 1]
            for staff in prof["staff"]:
                emit(w.dt(d, 10, 18), acct_id, staff, r.randrange(9_000, 18_000, 500), "IMPS",
                     f"Salary {mon}")
            if prof["landlord"]:
                emit(w.dt(d, 10, 18), acct_id, prof["landlord"], r.randrange(12_000, 45_000, 1000),
                     "NEFT", f"Shop rent {mon}")


def _simulate_employers(w: World) -> None:
    """Employers receive client payments that roughly cover their payroll."""
    r = w.rng
    payroll = {e: 0 for e in w.employers}
    for a, prof in w.profile.items():
        if prof.get("employer"):
            payroll[prof["employer"]] += w.customer_of(a).declared_monthly_income
    for emp, total in payroll.items():
        for m0 in month_starts(config.WORLD_START, config.WORLD_END):
            for _ in range(r.randint(2, 3)):
                amt = max(500_000, total * r.uniform(0.5, 0.8))
                w.pay(w.dt(m0.replace(day=r.randint(10, 28)), 10, 17), "EXT:Client", emp,
                      round(amt, -3), "RTGS", f"Client payment inv {r.randint(10000, 99999)}")


def _simulate_suppliers(w: World) -> None:
    """Suppliers pay their manufacturers every Wednesday."""
    r = w.rng
    for sup in w.suppliers:
        for d in days_between(config.WORLD_START, config.WORLD_END):
            if d.weekday() == 2:
                amt = r.randrange(80_000, 400_000, 1000)
                w.pay(w.dt(d, 11, 16), sup, "EXT:Manufacturer", amt,
                      "RTGS" if amt >= 200_000 else "NEFT", f"PO {r.randint(1000, 9999)}")