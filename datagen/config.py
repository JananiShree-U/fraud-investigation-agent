"""Central configuration for the synthetic data generator."""
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

SEED = 42

# The simulated period. Investigations happen "as of" WORLD_END.
WORLD_START = datetime(2026, 8, 1, tzinfo=IST)
WORLD_END = datetime(2026, 10, 31, 23, 59, tzinfo=IST)

# Fraud scenarios start inside this window, so each has weeks of normal
# history before it and finishes before WORLD_END.
SCENARIO_START_MIN = datetime(2026, 9, 15, tzinfo=IST)
SCENARIO_START_MAX = datetime(2026, 10, 17, tzinfo=IST)

# Background population
N_INDIVIDUALS = 1200
N_EMPLOYERS = 25
N_SMALL_BUSINESSES = 50
N_SUPPLIERS = 15

# Illustrative threshold: in India a PAN must be quoted for cash deposits
# above Rs 50,000 in a day, so structuring keeps deposits just under it.
CASH_THRESHOLD = 50_000

FRAUD_TYPOLOGIES = [
    "structuring",
    "circular_layering",
    "mule_fan_in_out",
    "rapid_pass_through",
    "account_takeover",
    "synthetic_identity_ring",
]
FRAUD_PER_TYPOLOGY = 20          # 6 x 20 = 120 fraud cases

# benign pattern -> the fraud typology it imitates
BENIGN_PATTERNS = {
    "business_cash_deposits": "structuring",
    "rotating_savings_or_trip_split": "circular_layering",
    "collections_account": "mule_fan_in_out",
    "own_account_movement": "rapid_pass_through",
    "new_device_or_travel": "account_takeover",
    "shared_household_or_network": "synthetic_identity_ring",
}
BENIGN_TOTAL = 80                # 120 fraud + 80 benign = 200 scenarios

DIFFICULTY_MIX = {"easy": 0.40, "medium": 0.35, "hard": 0.25}

# Share of alerts raised by a generic ML model instead of a named rule.
GENERIC_RULE_PROB = {"easy": 0.0, "medium": 0.2, "hard": 0.5}

# Tune prompts on "dev"; report final numbers on "test" only.
DEV_FRACTION = 0.25