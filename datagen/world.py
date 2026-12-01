"""The World: an in-memory simulated bank that the generators write into."""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

from . import config, names
from .config import IST
from .models import Account, AccountEvent, Alert, Customer, ScenarioTruth, Transaction

DIGITS = "0123456789"
HEX = "0123456789ABCDEF"
DIGITAL_CHANNELS = {"UPI", "IMPS", "NEFT", "RTGS"}

INCOME_RANGES = {
    "salaried": (18_000, 150_000),
    "self_employed": (15_000, 100_000),
    "retired": (15_000, 70_000),
    "student": (0, 0),
    "homemaker": (0, 0),
    "unemployed": (0, 0),
}


class World:
    def __init__(self, seed: int = config.SEED):
        # One private random generator, so the same seed always gives the same world.
        self.rng = random.Random(seed)
        self.customers: dict[str, Customer] = {}
        self.accounts: dict[str, Account] = {}
        self.transactions: list[Transaction] = []
        self.events: list[AccountEvent] = []

        self._used_ids: set[str] = set()
        self._logins: set[tuple[str, date, str]] = set()

        # Role pools, filled in Step 3.
        self.employers: list[str] = []
        self.merchants: list[str] = []
        self.billers: list[str] = []
        self.suppliers: list[str] = []
        self.businesses: list[str] = []
        self.background_individuals: list[str] = []
        self.profile: dict[str, dict] = {}

        # Step 4: scenarios
        self.alerts: list[Alert] = []
        self.truths: list[ScenarioTruth] = []
        self.core_reserved: set[str] = set()  # accounts already used as the core of a scenario

    # ---------------------------------------------------------- IDs & attributes
    def new_id(self, prefix: str, n: int, alphabet: str = DIGITS) -> str:
        """A random, unique ID like AC4829105736. Random, not sequential, on purpose."""
        while True:
            s = prefix + "".join(self.rng.choice(alphabet) for _ in range(n))
            if s not in self._used_ids:
                self._used_ids.add(s)
                return s

    def phone(self) -> str:
        return "+91" + self.rng.choice("6789") + "".join(self.rng.choice(DIGITS) for _ in range(9))

    def device(self) -> str:
        return self.new_id("DV-", 8, HEX)

    def ip(self) -> str:
        r = self.rng
        return f"{r.randint(27, 223)}.{r.randint(0, 255)}.{r.randint(0, 255)}.{r.randint(1, 254)}"

    def email(self, name: str) -> str:
        first, last = name.lower().split()[0], name.lower().split()[-1]
        handle = self.rng.choice([f"{first}.{last}", f"{first}{last[0]}", f"{first}_{last}"])
        return f"{handle}{self.rng.randint(1, 999)}@{self.rng.choice(names.EMAIL_DOMAINS)}"

    def address(self, city: str) -> str:
        return f"{self.rng.randint(1, 250)}, {self.rng.choice(names.STREETS)}, {city}"

    def person_name(self, surname: str | None = None) -> str:
        first = self.rng.choice(names.MALE_FIRST + names.FEMALE_FIRST)
        return f"{first} {surname or self.rng.choice(names.SURNAMES)}"

    def income_for(self, occupation: str) -> int:
        lo, hi = INCOME_RANGES[occupation]
        if hi == 0:
            return 0
        # random() ** 2 skews towards the low end, like real incomes.
        return int(round(lo + (hi - lo) * self.rng.random() ** 2, -3))

    # ------------------------------------------------------------------ entities
    def add_customer(self, *, name: str, segment: str, city: str, occupation: str,
                     income: int, since: date, phone: str | None = None,
                     email: str | None = None, address: str | None = None,
                     home_ip: str | None = None, devices: list[str] | None = None,
                     kyc_risk: str | None = None) -> Customer:
        if kyc_risk is None:
            kyc_risk = self.rng.choices(["low", "medium", "high"], [0.75, 0.2, 0.05])[0]
        birth_year = None
        if segment == "individual":
            lo, hi = {"student": (2001, 2008), "retired": (1950, 1964)}.get(occupation, (1966, 2000))
            birth_year = self.rng.randint(lo, hi)
        c = Customer(
            customer_id=self.new_id("CU", 8),
            name=name, segment=segment, birth_year=birth_year,
            phone=phone or self.phone(),
            email=email or self.email(name),
            address=address or self.address(city),
            city=city, occupation=occupation, declared_monthly_income=income,
            kyc_risk=kyc_risk, customer_since=since,
            registered_devices=list(devices) if devices else [self.device()],
            home_ip=home_ip or self.ip(),
        )
        self.customers[c.customer_id] = c
        return c

    def add_account(self, cust: Customer, account_type: str, open_date: date,
                    branch_city: str | None = None, business_category: str = "") -> Account:
        a = Account(
            account_id=self.new_id("AC", 10),
            customer_id=cust.customer_id,
            account_type=account_type,
            business_category=business_category,
            open_date=open_date,
            branch_city=branch_city or cust.city,
        )
        self.accounts[a.account_id] = a
        cust.customer_since = min(cust.customer_since, open_date)
        return a

    def new_person(self, *, opened: date, city: str | None = None,
                   occupation: str | None = None, income: int | None = None,
                   surname: str | None = None, **customer_kwargs) -> tuple[Customer, Account]:
        """Create an individual customer with one account."""
        city = city or self.rng.choice(names.CITIES)
        occupation = occupation or self.rng.choices(
            ["salaried", "self_employed", "student", "retired", "homemaker"],
            [0.6, 0.15, 0.1, 0.08, 0.07])[0]
        income = self.income_for(occupation) if income is None else income
        cust = self.add_customer(name=self.person_name(surname), segment="individual",
                                 city=city, occupation=occupation, income=income,
                                 since=opened, **customer_kwargs)
        acct = self.add_account(cust, "SALARY" if occupation == "salaried" else "SAVINGS", opened)
        return cust, acct

    def new_business(self, *, opened: date, category: str, name: str | None = None,
                     city: str | None = None, segment: str = "business") -> tuple[Customer, Account]:
        """Create a business customer with one current account."""
        city = city or self.rng.choice(names.CITIES)
        if name is None:
            label = dict(names.SMALL_BUSINESS_TYPES).get(category, category.title())
            name = f"{self.rng.choice(names.SHOP_PREFIXES)} {label}"
        cust = self.add_customer(name=name, segment=segment, city=city, occupation=category,
                                 income=0, since=opened, kyc_risk="low")
        acct = self.add_account(cust, "CURRENT", opened, business_category=category)
        return cust, acct

    def customer_of(self, account_id: str) -> Customer:
        return self.customers[self.accounts[account_id].customer_id]

    # ---------------------------------------------------------------------- time
    def dt(self, d: date, h0: int = 8, h1: int = 22) -> datetime:
        """A random moment on day d between h0:00 and h1:00."""
        seconds = self.rng.randint(h0 * 3600, h1 * 3600 - 1)
        return datetime.combine(d, time(0), IST) + timedelta(seconds=seconds)

    def between(self, a: datetime, b: datetime) -> datetime:
        return a + timedelta(seconds=self.rng.randint(0, max(0, int((b - a).total_seconds()))))

    def opened_years_before_world(self, lo_years: float, hi_years: float) -> date:
        days = int(self.rng.uniform(lo_years, hi_years) * 365)
        return (config.WORLD_START - timedelta(days=days)).date()

    # -------------------------------------------------------- money & logins
    def digital_context(self, account_id: str, mobile_prob: float = 0.3) -> tuple[str, str, str]:
        """The device, IP and city this customer normally transacts from."""
        c = self.customer_of(account_id)
        devs = c.registered_devices
        device = devs[0] if len(devs) == 1 or self.rng.random() < 0.8 else self.rng.choice(devs[1:])
        ip = c.home_ip if self.rng.random() > mobile_prob else self.ip()  # sometimes on mobile data
        return device, ip, c.city

    def txn(self, ts: datetime, src: str, dst: str, amount: float, channel: str,
            description: str = "", device: str | None = None, ip: str | None = None,
            city: str | None = None) -> str:
        """Record a raw transaction. Digital payments automatically get a login before them."""
        t = Transaction(self.new_id("TX", 12, HEX), ts, src, dst, round(float(amount), 2),
                        channel, description, device, ip, city)
        self.transactions.append(t)
        if channel in DIGITAL_CHANNELS and device and src in self.accounts:
            self.ensure_login(src, ts, device, ip, city)
        return t.txn_id

    def pay(self, ts: datetime, src: str, dst: str, amount: float, channel: str = "UPI",
            description: str = "", *, device: str | None = None, ip: str | None = None,
            city: str | None = None, mobile_prob: float = 0.3) -> str:
        """A payment from src, filling in src's usual device, IP and city if not given."""
        if src in self.accounts:
            if channel in DIGITAL_CHANNELS and device is None:
                device, normal_ip, normal_city = self.digital_context(src, mobile_prob)
                ip = ip or normal_ip
                city = city or normal_city
            elif city is None:
                city = self.customer_of(src).city
        return self.txn(ts, src, dst, amount, channel, description, device, ip, city)

    def event(self, ts: datetime, account_id: str, event_type: str, device: str | None = None,
              ip: str | None = None, city: str | None = None, details: str = "") -> str:
        e = AccountEvent(self.new_id("EV", 10), ts, account_id, event_type, device, ip, city, details)
        self.events.append(e)
        if event_type == "LOGIN" and device:
            self._logins.add((account_id, ts.date(), device))
        return e.event_id

    def ensure_login(self, account_id: str, ts: datetime, device: str,
                     ip: str | None, city: str | None) -> None:
        """Add a LOGIN a few minutes before ts, unless this device already logged in today."""
        if (account_id, ts.date(), device) in self._logins:
            return
        login_ts = max(ts - timedelta(minutes=self.rng.randint(1, 15)),
                       datetime.combine(ts.date(), time(0), IST))
        self.event(login_ts, account_id, "LOGIN", device, ip, city)

    # ================================================================ Step 4
    # ------------------------------------------------------------ scenario time
    def scenario_start(self, needs_days: int = 0) -> datetime:
        """Midnight of a random day in the scenario window, leaving needs_days before WORLD_END."""
        latest = min(config.SCENARIO_START_MAX, config.WORLD_END - timedelta(days=needs_days))
        span = max(0, (latest - config.SCENARIO_START_MIN).days)
        d = (config.SCENARIO_START_MIN + timedelta(days=self.rng.randint(0, span))).date()
        return datetime.combine(d, time(0), IST)

    def opened_before(self, ref: datetime, lo_days: int, hi_days: int) -> date:
        return (ref - timedelta(days=self.rng.randint(lo_days, hi_days))).date()

    # ------------------------------------------------------------------ pickers
    def peripheral(self, k: int, city: str | None = None) -> list[str]:
        """k background people to act as victims, payers or payees (not reserved)."""
        pool = [a for a in self.background_individuals if a not in self.core_reserved]
        if city:
            local = [a for a in pool if self.accounts[a].branch_city == city]
            if len(local) >= k:
                pool = local
        return self.rng.sample(pool, k)

    def pick_background(self, pred=None) -> str:
        """Reserve one background person as the core of a scenario."""
        pool = [a for a in self.background_individuals
                if a not in self.core_reserved and (pred is None or pred(a))]
        if not pool:
            raise RuntimeError("Background population too small for the requested scenarios")
        acct = self.rng.choice(pool)
        self.core_reserved.add(acct)
        return acct

    # ------------------------------------------------------- finishing a case
    def finish_scenario(self, *, label: str, difficulty: str, focal: str, trigger_txn: str,
                        trigger_ts: datetime, rule: str, summary: str, involved: list[str],
                        roles: dict[str, str], key_txns: list[str], expected_tools: list[str],
                        narrative: str, typology: str | None = None,
                        benign_pattern: str | None = None, lookalike_of: str | None = None,
                        victims: list[str] | None = None) -> None:
        """Raise the alert the agent will see, and record the answer only the evaluator sees."""
        r = self.rng
        # The risk model has some signal, but fraud and benign scores overlap a lot.
        score = r.uniform(0.62, 0.97) if label == "fraud" else r.uniform(0.55, 0.93)
        if r.random() < config.GENERIC_RULE_PROB[difficulty]:
            rule = "ML_RISK_SCORE_HIGH"
            summary = ("Transaction-monitoring model flagged unusual recent activity on this "
                       f"account (model score {score:.2f}).")
        alert = Alert(
            alert_id=self.new_id("AL-", 6),
            created_at=trigger_ts + timedelta(minutes=r.randint(5, 90)),
            account_id=focal,
            trigger_txn_id=trigger_txn,
            rule=rule,
            risk_score=round(score, 3),
            summary=summary,
        )
        self.alerts.append(alert)
        self.truths.append(ScenarioTruth(
            scenario_id=f"SCN-{len(self.truths) + 1:03d}",
            alert_id=alert.alert_id,
            split="",  # assigned in Step 6
            label=label, typology=typology, benign_pattern=benign_pattern,
            lookalike_of=lookalike_of, difficulty=difficulty, focal_account=focal,
            involved_accounts=list(dict.fromkeys(involved)), roles=roles,
            victim_accounts=list(victims or []), key_txn_ids=key_txns,
            expected_tools=expected_tools, rule_fired=rule, narrative=narrative,
        ))
        self.core_reserved.update(involved)