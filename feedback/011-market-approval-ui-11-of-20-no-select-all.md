# The approve screen's market list is a scrolled checklist with no "select all"; a key ends up approved for exactly the visible 11 of 20

Severity: normal
Area: onboarding / UX / auth

## What happened (17 Dec, second pairing, `@strobelabs/perpcity-cli@0.1.1 login`)

The approve page shows **"Markets your bot can trade (11 of 20)"** with a
scrolled list of checkboxes (screenshot: 10 rows visible, scrollbar on the
right, all visible rows ticked). The owner ticked every box they could see and
approved.

After approval, quoting all 34 `has_liquidity=true` markets with the new key:

| Result | Markets |
|---|---|
| quote OK (approved) **11** | MANDEB-TRANSITS, TRUMP-POSTS, HORMUZ-TRANSITS, ELON-POSTS, MAGNETO, IRAN-PC, CHINA-PC, HOODREV, PKMN-RWA, ELY, IMI |
| `409 market_not_approved` | NYCRT, HORMUZ-SHIPS, ELY-V022, IMI-V022, PUMPREV (+ the ticker-less rows) |

`11` matches the counter **exactly**: the key was approved for what was ticked
(the visible rows), not for the 9 rows below the fold. So this is not a
backend mismatch — but the UI makes partial selection easy and the result is
invisible afterwards.

## Friction points

1. **No "select all" control** and the list is taller than the modal; the
   counter "11 of 20" does not say "9 unchecked". A user who ticked the visible
   ten believes they chose all.
2. **The approved set is not readable after pairing.** `GET /me`,
   `perpcity whoami` and `GET /auth/keys` show scopes (`read`, `trade`) but no
   `approved_markets`. The only way to discover it is to `quote` each market
   (one 409 per unapproved market).
3. **The 409 message doesn't list what is approved**: "Revoke this key and
   pair again with this market." Adding "approved: …" or pointing at
   `GET /me` would make the fix self-serve.
4. **Two generations of the same market appear in the list** (ELY/ELY-V022,
   IMI/IMI-V022) with the same label, so the checklist has duplicate-looking
   entries.
5. **`HORMUZ-SHIPS` and `PUMPREV` are tradeable markets** (they have OI and
   labels) yet were not ticked; NYCRT likewise. If those are meant to be
   available to bots they should be pre-ticked for a new key, otherwise hide
   them from the screen.

## Suggestion

- Add "Select all" (and "Select 0") and show "11 of 20 selected (9 not)".
- Return `approved_markets: ["HOODREV", …]` on `GET /me`.
- Include the approved list in the 409 body.

## Evidence

Quote matrix captured 2026-12-17 19:56 UTC with key `atlas-perp-cli2`
(`/me`: trading_address `0x04d1c514fcd78ab9c19f3e3850d3d86a0d91a45f`,
trading_status `bound`, scopes `["read","trade"]`).

## Follow-up (same day, third pairing attempt with `atlas-perp-cli3`)

The owner reports the approve page **only renders 11 markets** — the remaining 9
of the "20" cannot be ticked at all (there is no list row for them, not just a
below-the-fold row). So "11 of 20" is not a selection count the user can ever
raise: those 9 markets are displayed in the counter but not offered as choices.

Which 9 are never selectable (quote matrix from the previous key, 2026-12-17):
NYCRT, HORMUZ-SHIPS, PUMPREV, ELY-V022, IMI-V022 and the ticker-less rows —
all older markets (created_at ~2026-11-04). The 11 that are offered are the
newer listed markets. If the rule is "only markets on the current contract
version can be traded by bot keys", the counter should read "11 bot-eligible
of 20 listed" (or just hide the 9), and the docs should say so.

Status: the page is displaying the correct subset it will accept, but the
label "11 of 20" + a checklist implies all 20 are selectable. That wording is
the bug.

## Follow-up (18-19 Dec, fourth pairing `atlas-perp-cli4`)

After the app grew to 13 listed markets, the approve screen still offered the
same 11 and the new key again came back with exactly those 11 approved
(quote matrix: CHINA-PC, ELON-POSTS, ELY, HOODREV, HORMUZ-TRANSITS, IMI,
IRAN-PC, MAGNETO, MANDEB-TRANSITS, PKMN-RWA, TRUMP-POSTS). The two additional
markets are never selectable; "11 of 20" / "13 markets" wording keeps drifting
while the selectable set stays 11.
