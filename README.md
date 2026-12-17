# DMV Rent Affordability Calculator

How much rent can you afford in Washington, DC, Northern Virginia and suburban Maryland?

Live site: https://rent-affordability-sable.vercel.app

## What it does

- Estimates take-home pay after federal, Social Security/Medicare and DC, Virginia or Maryland income tax (2026 rates).
- Gives three monthly rent budgets: comfortable (25% of take-home), recommended (30% of gross) and stretch (35% of gross).
- Partner mode: combine two incomes and split rent by income or 50/50.
- 43 neighborhoods with typical studio, 1BR and 2BR rents, a 1–10 safety score from 2025 crime data, and distances to Georgetown University and Johns Hopkins DC.
- English basement estimates for DC neighborhoods, with links to live listings.

## Files

- `index.html`: the whole website (no build step).
- `rent_calculator.py`: the original command-line version (DC only). Run `python3 rent_calculator.py 85000`.

## Updating

Edit `index.html`, then commit and push. Vercel redeploys automatically once the GitHub repository is connected to the Vercel project.
