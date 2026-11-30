# Weekly policy refresh

Ad policy drifts. `compliance.md` carries a **"Policy last reviewed"** date and is meant to be
re-checked against Meta's official pages **every week** so the toolkit never ships stale rules.

## Sources of truth (check these, in this order)
1. Health and Wellness — https://transparency.meta.com/policies/ad-standards/restricted-goods-services/health-wellness/
2. Personal attributes — https://transparency.meta.com/policies/ad-standards/objectionable-content/personal-attributes
3. Advertising Standards (index + change log) — https://transparency.meta.com/policies/ad-standards/
4. Drugs & Pharmaceuticals — https://transparency.meta.com/policies/ad-standards/restricted-goods-services/drugs-pharmaceuticals/

Each page shows a **change log with dates**. If the top ("Today") block or a new dated block is
newer than the "Policy last reviewed" date in `compliance.md`, something changed.

## What to do each week
1. Open the pages above; note the newest change-log date on each.
2. Diff the current rules against sections **A–C** of `compliance.md` (the hard Meta rules).
3. If anything changed: update the affected bullets, bump **"Policy last reviewed"** to today, and
   add a one-line note of what changed. Keep section **D** (house defaults) as-is unless the new
   rule makes a default wrong.
4. Commit: `docs: refresh Meta policy review (YYYY-MM-DD)`.

## Automate it
Run this prompt weekly (a scheduled agent, a cron that invokes your CLI, or by hand):

> Fetch the four Meta Advertising Standards URLs in `docs/POLICY-REFRESH.md`. Compare the current
> rules to sections A–C of `docs/compliance.md`. If Meta's policy changed, edit those bullets, bump
> the "Policy last reviewed" date to today, add a short changelog line, and open a PR titled
> "docs: refresh Meta policy review". If nothing changed, just bump the date and say "no change".
> Never weaken section D (house defaults) unless a new rule requires it.

> **Note:** an automated agent can only edit this file if the repo is reachable (e.g. pushed to
> GitHub so it can open a PR). Until then, the weekly run **reports** the diff for you to apply.
