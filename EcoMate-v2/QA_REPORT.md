# EcoMate corrective package — QA report

## Windows SQLite cleanup patch

All six direct SQLite reads in four test files now use `contextlib.closing` to explicitly close connections. Application source and test assertions are unchanged. The four SQLite tests passed on Linux after the patch; a separate retained-reference check verified that all 16 connections created during those tests were closed. All Python source compiled. Six Flask tests remain skipped here because Flask is unavailable. Windows/Python 3.14 execution has not been independently verified. The original browser results below are retained from the previous delivery; this patch only changes test-side connection cleanup.

## Executed tests

| Area | Result | Scope |
|---|---|---|
| JavaScript syntax | PASS — 3 files | Node.js `--check` on bin-search.js, script.js, dashboard/js/app.js |
| Python syntax | PASS | `py_compile` on application and test modules |
| Chromium assertions | PASS — 52 | Original HTML/CSS/JS embedded into test browser documents; DOM behaviors, captured navigation events, suggestion fetch fixture, food storage fixtures |
| SQLite unit tests | PASS — 4 | Real temporary database writes, persistence, existing schema, duplicate protection, parameterized SQL |
| Flask test client | NOT RUN — 6 tests skipped | Flask and Werkzeug not installed; dependency installation unavailable |
| Live Flask/browser acceptance | NOT RUN | Test supplied; requires Flask and browser navigation |

Chromium covered four popular search actions, typed search, whitespace validation, six named results, all five result fields, case/space normalization, unknown/missing/overlong items, 100-character item wrapping, literal rendering of HTML-like input, suggestion visibility, input validation, request body, actual SQLite write through the fixture, failure feedback, form closing, five screen widths on three pages, active navigation, dashboard destination, missing-destination dialog, malformed food data, list/expiry, mark-used, add/edit and invalid edit. No uncaught JavaScript errors were observed.

## Exact test restrictions

The browser environment refused navigation to HTTP(S) and local file routes (`ERR_BLOCKED_BY_ADMINISTRATOR`). Browser checks therefore used `about:blank` pages with the supplied source embedded, and CDP `Page.frameRequestedNavigation` events to verify intended navigation. Suggestions used a fetch fixture connected to the real `storage.add_suggestion` function, not the Flask route. Food pages used an in-memory storage fixture and DOM elements corresponding to the original JavaScript because the real pages were absent. These checks do not establish full deployed browser/backend compatibility.

Flask/Werkzeug were absent. Attempts to install Flask using pip, including the public index, did not succeed; network DNS resolution failed. The real Flask integration and password hash verification must be run on a machine where dependencies can be installed. Python tests report `OK (skipped=6)`; this is not ten passing tests. The optional live acceptance test is supplied but unexecuted.

Original uploads were not modified. No test account database or credentials are included. Raw executed test logs are in `qa/`.

## Actual Food Tracker HTML integration update

The two client pages have now been supplied. The earlier statement about missing food HTML describes the previous release only. Chromium passed 12 new assertions against the actual supplied page structure, corrected JS and CSS, using embedded source, captured navigation and a shared storage fixture. The original 52 browser checks were rerun (the missing-destination dialog check now uses Ranks rather than Food); all passed. The 4 SQLite tests passed; 6 Flask tests remain skipped. The actual-page live test is available via `python -X utf8 -m tests.actual_food_checks --live`; it has not been executed because Flask is unavailable and browser HTTP navigation is blocked. All 8 Food Tracker functional blocks are exercised directly or indirectly. No new functionality or schema change was introduced; only known navigation links were connected. See `qa/actual-food-results.txt`.

## Home expiry reminder correction

Replaced static spinach placeholder with the existing `ecoFoods` data. The actual food-page suite now passes 22 assertions (12 prior, 10 added), including adding Fish curry through the actual form, navigating Home, updating the expiry date, marking used, earliest eligible expiry, preference filtering, expiry boundaries, empty and invalid storage, literal rendering and long-name wrapping. The prior 52 browser checks and 4 SQLite tests passed again. Six Flask tests remain skipped because Flask is unavailable. Browser tests still use embedded HTML, captured navigation and a shared storage fixture; live Windows/Flask verification is pending. Only dashboard source, the actual-food test and documentation/logs have been changed.

## Scrollable Home reminder update

32 actual-page assertions passed (22 previous plus 10 new), including all qualifying items, ascending expiry order and equal-date ties, unique heading IDs, vertical scrolling without horizontal overflow at 320/370/768/1440px, reaching the last item, focus refresh without duplication or scroll reset, its Check item navigation, and the single-item non-scrolling state. The 52 frontend regression assertions and four SQLite tests also passed again; six Flask tests skipped (dependency unavailable). JavaScript syntax passed. Default browser tests use embedded source, captured navigation and controlled storage; live Flask/Windows verification remains pending. Only the three dashboard source files and actual-food tests, logs and documentation changed.

## Scrollbar revision 2

Re-examined the prior archive: its code already renders all eligible records, with the existing 0–3 day and enabled-reminder filters. The user's actual stored records/browser were not available, so the specific reported one-card cause is not confirmed. Added non-shrinking flex cards, native scrollbar colors, a visible count/overflow instruction, and versioned asset references. Four added checks use three actual food form submissions and verify persistence, all three rendered titles, overflow/count, and access to the last card by scrolling. No change to the original filtering policy. Current runs: 36 actual-food assertions, 52 frontend regression assertions, four SQLite tests passed; six Flask tests skipped. Browser tests use real markup and JS with embedded assets, captured navigation and storage fixtures, not live HTTP or Windows. See qa results.
