"""Data model for the simulated bank.

World tables are what agents can see through tools. ScenarioTruth holds
the answers and is stored separately for the evaluator only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass
class Customer:
    customer_id: str
    name: str
    segment: str                 # individual | business | employer | merchant | supplier
    birth_year: int | None
    phone: str
    email: str
    address: str
    city: str
    occupation: str
    declared_monthly_income: int
    kyc_risk: str                # low | medium | high
    customer_since: date
    registered_devices: list[str] = field(default_factory=list)
    home_ip: str = ""


@dataclass
class Account:
    account_id: str
    customer_id: str             # one customer can own several accounts
    account_type: str            # SAVINGS | SALARY | CURRENT
    business_category: str
    open_date: date
    branch_city: str
    status: str = "ACTIVE"


@dataclass
class Transaction:
    txn_id: str
    timestamp: datetime
    src_account: str             # account id, "CASH", or "EXT:<name>"
    dst_account: str
    amount: float
    channel: str                 # UPI | IMPS | NEFT | RTGS | CARD_POS | CASH_DEPOSIT | ATM_WITHDRAWAL | CASH_WITHDRAWAL
    description: str
    device_id: str | None
    ip_address: str | None
    city: str | None


@dataclass
class AccountEvent:
    event_id: str
    timestamp: datetime
    account_id: str
    event_type: str              # LOGIN | DEVICE_REGISTERED | PASSWORD_RESET | PHONE_CHANGED | EMAIL_CHANGED | BENEFICIARY_ADDED
    device_id: str | None
    ip_address: str | None
    city: str | None
    details: str = ""


@dataclass
class Alert:
    alert_id: str
    created_at: datetime
    account_id: str
    trigger_txn_id: str
    rule: str
    risk_score: float
    summary: str


@dataclass
class ScenarioTruth:
    scenario_id: str
    alert_id: str
    split: str                   # dev | test
    label: str                   # fraud | benign
    typology: str | None
    benign_pattern: str | None
    lookalike_of: str | None
    difficulty: str              # easy | medium | hard
    focal_account: str
    involved_accounts: list[str]
    roles: dict[str, str]        # account -> role, e.g. "mule_hub"
    victim_accounts: list[str]
    key_txn_ids: list[str]
    expected_tools: list[str]
    rule_fired: str
    narrative: str