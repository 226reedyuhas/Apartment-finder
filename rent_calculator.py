#!/usr/bin/env python3
"""
DC Rent Affordability Calculator
================================

Estimates how much rent you can afford in Washington, DC from your yearly
salary, then shows which DC neighborhoods fit your budget.

How the algorithm works
-----------------------
1. Estimate take-home pay for a single filer living in DC:
      gross salary
    - federal income tax   (2026 brackets, standard deduction)
    - FICA                 (Social Security 6.2% up to wage base, Medicare 1.45% + 0.9%)
    - DC income tax        (DC brackets, DC follows the federal standard deduction)
    = net (take-home) pay

2. Compute three rent budgets (monthly):
    - Comfortable : 25% of monthly take-home pay  (leaves room to save)
    - Recommended : 30% of gross monthly pay, capped at 40% of take-home
    - Stretch     : 35% of gross monthly pay (tight; little left to save)
   Also reported: the landlord limit, salary / 40. Most DC landlords require
   yearly income of at least 40x the monthly rent; above that you usually
   need a guarantor or a co-signer.
   Monthly debt payments (car, student loans, cards) reduce the comfortable
   and recommended budgets, keeping rent + debt under 36% of gross pay.

3. Compare each budget to typical DC neighborhood rents (studio / 1BR / 2BR)
   and to a 2BR split with a roommate.

NOTE: Tax figures are estimates (no credits, itemizing, 401k, or other
pre-tax deductions). Neighborhood rents are approximate 2025-2026 medians;
update NEIGHBORHOOD_RENTS below with current listings for best results.

Usage
-----
    python3 rent_calculator.py 85000
    python3 rent_calculator.py 85000 --debt 400
    python3 rent_calculator.py 85000 --pretax 6000   # e.g. 401k contributions
"""

import argparse

# ---------------------------------------------------------------------------
# Tax tables (2026, single filer)
# ---------------------------------------------------------------------------

STANDARD_DEDUCTION = 16_100  # federal 2026; DC conforms to the federal amount

# (upper limit of bracket, rate)
FEDERAL_BRACKETS = [
    (12_400, 0.10),
    (50_400, 0.12),
    (105_700, 0.22),
    (201_775, 0.24),
    (256_225, 0.32),
    (640_600, 0.35),
    (float("inf"), 0.37),
]

DC_BRACKETS = [
    (10_000, 0.04),
    (40_000, 0.06),
    (60_000, 0.065),
    (250_000, 0.085),
    (500_000, 0.0925),
    (1_000_000, 0.0975),
    (float("inf"), 0.1075),
]

SOCIAL_SECURITY_RATE = 0.062
SOCIAL_SECURITY_WAGE_BASE = 184_500  # 2026
MEDICARE_RATE = 0.0145
ADDITIONAL_MEDICARE_RATE = 0.009
ADDITIONAL_MEDICARE_THRESHOLD = 200_000

# ---------------------------------------------------------------------------
# Approximate median monthly rents by DC neighborhood: (studio, 1BR, 2BR)
# Edit these to match current listings.
# ---------------------------------------------------------------------------

NEIGHBORHOOD_RENTS = {
    "Navy Yard":               (2250, 2750, 3900),
    "Georgetown":              (2000, 2700, 3900),
    "Foggy Bottom / West End": (1900, 2600, 3800),
    "Logan Circle":            (1950, 2650, 3800),
    "Dupont Circle":           (1850, 2500, 3700),
    "Shaw":                    (1900, 2550, 3600),
    "NoMa":                    (2000, 2550, 3500),
    "U Street":                (1850, 2450, 3500),
    "Capitol Hill":            (1800, 2400, 3400),
    "Adams Morgan":            (1700, 2250, 3200),
    "Tenleytown":              (1700, 2300, 3200),
    "Woodley / Cleveland Park":(1650, 2200, 3200),
    "Columbia Heights":        (1650, 2200, 3000),
    "Brookland":               (1550, 2000, 2700),
    "Petworth":                (1500, 1950, 2700),
    "Fort Totten / Takoma":    (1450, 1850, 2500),
    "Anacostia":               (1200, 1500, 1900),
    "Congress Heights":        (1100, 1400, 1800),
}

UNIT_TYPES = ("Studio", "1BR", "2BR")


# ---------------------------------------------------------------------------
# Tax calculations
# ---------------------------------------------------------------------------

def progressive_tax(taxable_income, brackets):
    """Apply a progressive bracket table to taxable income."""
    tax = 0.0
    lower = 0.0
    for upper, rate in brackets:
        if taxable_income <= lower:
            break
        tax += (min(taxable_income, upper) - lower) * rate
        lower = upper
    return tax


def fica_tax(wages):
    social_security = min(wages, SOCIAL_SECURITY_WAGE_BASE) * SOCIAL_SECURITY_RATE
    medicare = wages * MEDICARE_RATE
    medicare += max(0.0, wages - ADDITIONAL_MEDICARE_THRESHOLD) * ADDITIONAL_MEDICARE_RATE
    return social_security + medicare


def estimate_take_home(salary, pretax_deductions=0.0):
    """Return a dict with the yearly tax breakdown and net pay."""
    taxable = max(0.0, salary - pretax_deductions - STANDARD_DEDUCTION)
    federal = progressive_tax(taxable, FEDERAL_BRACKETS)
    dc = progressive_tax(taxable, DC_BRACKETS)
    fica = fica_tax(salary)  # FICA applies to traditional 401k contributions too
    net = salary - pretax_deductions - federal - dc - fica
    return {
        "gross": salary,
        "pretax": pretax_deductions,
        "federal": federal,
        "dc": dc,
        "fica": fica,
        "net": net,
    }


# ---------------------------------------------------------------------------
# Rent budget algorithm
# ---------------------------------------------------------------------------

def rent_budgets(salary, monthly_debt=0.0, pretax_deductions=0.0):
    taxes = estimate_take_home(salary, pretax_deductions)
    gross_monthly = salary / 12
    net_monthly = taxes["net"] / 12

    comfortable = 0.25 * net_monthly
    recommended = min(0.30 * gross_monthly, 0.40 * net_monthly)
    stretch = 0.35 * gross_monthly
    landlord_max = salary / 40  # the 40x income rule

    # Keep rent + debt payments under 36% of gross monthly income.
    if monthly_debt > 0:
        debt_cap = max(0.0, 0.36 * gross_monthly - monthly_debt)
        comfortable = min(comfortable, debt_cap)
        recommended = min(recommended, debt_cap)
        stretch = min(stretch, max(0.0, 0.43 * gross_monthly - monthly_debt))

    return {
        "taxes": taxes,
        "gross_monthly": gross_monthly,
        "net_monthly": net_monthly,
        "comfortable": comfortable,
        "recommended": recommended,
        "stretch": stretch,
        "landlord_max": landlord_max,
    }


def rate_rent(rent, budgets):
    """Label a rent against the budgets."""
    if rent <= budgets["comfortable"]:
        return "Comfortable"
    if rent <= budgets["recommended"]:
        return "Affordable"
    if rent <= budgets["stretch"]:
        return "Stretch"
    return "Over budget"


SYMBOLS = {"Comfortable": "++", "Affordable": "+ ", "Stretch": "~ ", "Over budget": "- "}


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def money(x):
    return "${:,.0f}".format(x)


def print_report(salary, monthly_debt=0.0, pretax_deductions=0.0):
    b = rent_budgets(salary, monthly_debt, pretax_deductions)
    t = b["taxes"]

    print()
    print("DC RENT AFFORDABILITY  -  salary {}".format(money(salary)))
    print("=" * 64)
    print("Estimated yearly taxes (single filer, DC resident)")
    if pretax_deductions:
        print("  Pre-tax deductions   {:>12}".format(money(t["pretax"])))
    print("  Federal income tax   {:>12}".format(money(t["federal"])))
    print("  DC income tax        {:>12}".format(money(t["dc"])))
    print("  Social Sec + Medicare{:>12}".format(money(t["fica"])))
    print("  Take-home pay        {:>12}  ({} / month)".format(
        money(t["net"]), money(b["net_monthly"])))
    if monthly_debt:
        print("  Monthly debt payments{:>12}".format(money(monthly_debt)))
    print()
    print("Monthly rent budget")
    print("  ++ Comfortable   up to {:>8}   (25% of take-home)".format(money(b["comfortable"])))
    print("  +  Recommended   up to {:>8}   (30% of gross)".format(money(b["recommended"])))
    print("  ~  Stretch       up to {:>8}   (35% of gross)".format(money(b["stretch"])))
    print("  Landlord 40x rule: most landlords approve rent up to {} without a guarantor".format(
        money(b["landlord_max"])))
    print()

    header = "{:<26}{:>10}{:>10}{:>10}{:>14}".format(
        "Neighborhood", "Studio", "1BR", "2BR", "2BR w/ mate")
    print(header)
    print("-" * len(header))
    for name, rents in NEIGHBORHOOD_RENTS.items():
        cells = []
        for rent in rents + (rents[2] / 2,):
            label = rate_rent(rent, b)
            cells.append("{}{}".format(SYMBOLS[label], money(rent)))
        print("{:<26}{:>10}{:>10}{:>10}{:>14}".format(name, *cells))
    print()
    print("++ comfortable   + affordable   ~ stretch   - over budget")

    # Summary: best options at the recommended budget
    fits = [
        (name, unit, rent)
        for name, rents in NEIGHBORHOOD_RENTS.items()
        for unit, rent in zip(UNIT_TYPES, rents)
        if rent <= b["recommended"]
    ]
    print()
    if fits:
        best = {}
        for name, unit, rent in fits:  # largest unit that fits in each area
            best[name] = (unit, rent)
        print("Within your recommended budget, you can likely rent:")
        for name, (unit, rent) in best.items():
            print("  - {} in {} (~{})".format(unit, name, money(rent)))
    else:
        print("No solo units fit your recommended budget; consider a roommate "
              "(see the '2BR w/ mate' column) or areas just outside DC.")
    print()
    print("Estimates only: no tax credits, itemized deductions, or utilities "
          "(budget ~$150-250/mo extra). Update NEIGHBORHOOD_RENTS with current listings.")
    print()


def main():
    parser = argparse.ArgumentParser(description="How much rent can you afford in Washington, DC?")
    parser.add_argument("salary", type=float, nargs="?", help="Yearly gross salary, e.g. 85000")
    parser.add_argument("--debt", type=float, default=0.0,
                        help="Monthly debt payments (student loans, car, cards)")
    parser.add_argument("--pretax", type=float, default=0.0,
                        help="Yearly pre-tax deductions, e.g. 401k or health insurance")
    args = parser.parse_args()

    salary = args.salary
    if salary is None:
        salary = float(input("Enter your yearly salary: $").replace(",", "").strip())
    print_report(salary, args.debt, args.pretax)


if __name__ == "__main__":
    main()
