# Trip Journal UI refresh

This plan governs the presentation changes to U1–U5. The existing services, database, data contracts, HTMX targets, form actions, test hooks and local-only assets stay in place. No new data ownership or workflow.

- [x] Step 1. Inspect the existing shared shell, routes, templates and story map.
- [x] Step 2. Rebuild navigation, typography, focus indicators, light and dark palettes, mobile widths and status treatments in trip_journal/pages/templates/base.html and trip_journal/pages/static/app.css. Apply to settings.html and errors/404.html (U1, US-17–18).
- [x] Step 3. Lay out a travel library, illustrated empty state, import panel, trip overview and day timeline in trip_journal/pages/templates/{trips,days,_partials}/ (U2–3, US-01–08).
- [x] Step 4. Style reading, editing, citation and conversation states in trip_journal/pages/templates/{journal,chat,_partials}/ (U4–5, US-09–16).
- [x] Step 5. Verify locally using tests/api/test_*pages.py and synthetic render checks at phone and desktop sizes in both themes. Check long titles, empty states, navigation, form targets and overflow. Record results and limitations in aidlc-docs/construction/. No installation, external network, deployment or model calls.

Partial PBT applies. PBT-02 and 03 have no new conversion or domain invariant. PBT-07, 08 and 09 have no generator, shrinking or framework changes. Reassess for any new logic.
