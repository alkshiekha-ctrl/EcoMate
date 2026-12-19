# EcoMate — corrective source package

This package corrects the supplied Which Bin? search and result screens and connects the supplied Page 3 Home Dashboard to the supplied Flask backend. It is a scoped repair, not a complete team repository. Preserve other team members' files when merging.

## Run locally

Extract the ZIP, open a terminal in `EcoMate-fixed` (the folder containing `main.py`), then run:

```sh
python -m venv .venv
```

Activate the environment (Windows PowerShell: `.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`), then:

```sh
python -m pip install -r requirements.txt
python main.py
```

Open **http://127.0.0.1:5000/home**, **http://127.0.0.1:5000/search.html**, or **http://127.0.0.1:5000/food_tracker.html** in a browser. The server creates `accounts.db` if needed; do not distribute a live user database. If the team's `Create Account.html` is present at the project root, `/` serves it; otherwise `/` redirects to the existing Home Dashboard. The dashboard displays actual saved food expiry reminders from browser localStorage; its other wireframe/demo values are not live account data. The app runs locally with debug mode off.

The search screens require JavaScript to display results; the suggestion feature requires the running Flask server. No API key, camera permission, external library or build step is required for the repaired search.

## Changes

- `search.html` and `bin_result.html`: dedicated `bin-search.js`, correct search destination and active Search navigation, connected Home and Search links, existing suggestion controls connected. Food now links to the supplied Food Tracker; Ranks and Profile remain disabled.
- `bin-search.js`: implements typed search and the four supplied popular searches, normalizes case/spacing, populates the five existing result fields, handles unknown or invalid names without guessing, submits the existing suggestion form to Flask and reports the server result. No new user-facing feature or screen is added.
- `style.css`: existing design preserved. Corrected active navigation on search screens and wrapping for long result item names.
- `script.js`: retains the existing Food Tracker form/list/expiry responsibilities and `ecoFoods`/`ecoUsedFoods` storage format. Adds defensive handling of malformed storage, stale or invalid edit indices, missing form fields and storage-write failures. No reminder scheduler or new food feature is introduced. The actual food HTML pages are now included and tested with the source embedded in Chromium, captured navigation, and a shared storage fixture. Verify any other team scripts' dependencies on the original globally declared functions before replacing this file.
- `main.py` and `storage.py`: connect `/home` to the actual supplied dashboard; preserve the signup route, original SQLite users table and password hashing; use per-operation database connections, explicit error statuses, guarded startup, restricted static file serving; add persistence for the existing item suggestion form via `POST /api/suggestions`. The server keeps the existing SQLite database choice; no MySQL migration or login system is assumed.
- `dashboard/`: original Page 3 markup and CSS, with only asset paths, existing Search and Food destinations and unavailable-destination message adjusted. Other destination preview dialogs and non-food dashboard demo data remain unchanged.

## Recycling data scope and sources

The supplied HTML named six items but supplied no actual recycling data. To make those exact examples functional, the implementation includes **only** those six item names, with general UK guidance paraphrased from the following Recycle Now sources. This is an implementation decision, not an existing client-provided dataset or verified local council policy. The result page retains its original local-council disclaimer. Unknown items receive no inferred classification.

- Plastic bottle: https://www.recyclenow.com/recycle-an-item/plastic-bottles
- Food scraps and banana peel: https://www.recyclenow.com/recycle-an-item/food-waste and https://www.recyclenow.com/how-to-recycle/how-to-recycle-food-waste
- Cardboard: https://www.recyclenow.com/how-to-recycle/recyclable-packaging-how-to-know-what-goes-where
- Glass jar: https://www.recyclenow.com/recycle-an-item/glass-bottles-jars
- Pizza box: https://www.recyclenow.com/recycle-an-item/pizza-boxes and https://www.recyclenow.com/how-to-recycle/recycling-contamination

## Run tests

Windows cleanup patch: the four test modules now explicitly close SQLite read connections before temporary database cleanup. No application behavior or test assertions were changed.

```sh
python -m unittest discover -s tests -v
```

For optional Chromium tests:

```sh
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python -m tests.browser_checks
python -m tests.live_browser_checks
```

`tests.browser_checks` is a source/DOM test with a navigation-event capture, explicit network/storage fixtures and actual SQLite writes. `tests.live_browser_checks` starts a real local Flask HTTP server, exercises the browser flow and checks the database; it is intended for acceptance testing after dependency installation. See `QA_REPORT.md` for what was actually executed in the delivery environment.

## Integration limitations / unresolved client inputs

The full repository, account HTML, other pages, live account schema requirements, council-specific rules and barcode requirements were not supplied. No barcode scanner, login/session system, invented pages, database migration, additional recycling items, or live Eco Score logic have been invented. The barcode scanner was mentioned in the conversation, but its required behavior, UI, product data and route are not specified. Actual repository merge and real Flask acceptance tests remain pending. Do not present this package as the entire completed EcoMate application or as fully production-validated.

## Food Tracker integration update

The two newly supplied client pages `add_food.html` and `food_tracker.html` are included. Their form, categories, fields, controls and styling are preserved; only Home/Search/Food navigation links were connected to known routes. Food links in both recycling pages and the dashboard are now connected. No changes were made to `script.js`, `main.py`, `storage.py` or the database schema in this update. Ranks/Profile placeholders remain.

Run the actual-page checks with `python -X utf8 -m tests.actual_food_checks`. To test real Flask HTTP navigation and browser localStorage, run `python -X utf8 -m tests.actual_food_checks --live` after installing the test requirements. The default mode passed 22 assertions here; live mode has not been run in the restricted environment.

## Home expiry reminder correction

Home now reads `ecoFoods` on the same browser origin as the Food Tracker. It displays the nearest item expiring today through three days from today, provided its existing reminder checkbox is enabled. If no item qualifies it displays a neutral empty state; invalid storage displays an unavailable state. Returning to Home, restoring the page, focusing the window or changing food storage in another tab refreshes the card. The existing Check item action still opens the Food Tracker list. No reminder notifications, food data migration, or changes to score/streak are included. Keep the same host and port to retain existing localStorage.

## Scrollable Home expiry reminders

Supersedes the single-nearest-item display above: Home now displays every eligible item in ascending expiry order, retaining insertion order for equal expiry dates. The existing 0–3 day window and enabled reminder preference are unchanged. A 170px maximum-height region scrolls vertically only when needed; all eligible entries remain accessible. Each Check item action continues to open the existing Food Tracker list. No food storage, backend, recycling, score, or streak changes. The actual-page suite passed 32 assertions in fixture mode, including responsive scroll and multiple-item rendering. Live mode remains unverified here.

## Scrollbar visibility and three-item verification (revision 2)

Dashboard asset URLs now carry `?v=reminders-2` to distinguish the updated CSS/JS from cached copies. The reminder region uses non-shrinking vertical cards and a colored native scrollbar. When multiple eligible items exist, a count is shown; when the region overflows it also says "Scroll to see all". Eligibility remains today through three days ahead with the reminder checkbox enabled. Browser/OS settings may still auto-hide native scrollbar chrome; the count and instruction remain visible. No Food Tracker data or backend logic changes.

To confirm the revision, run `python main.py` from this folder, open `/home` and hard-refresh. Add three items expiring today, tomorrow and two days ahead with reminders checked. The heading should show `3 expiry reminders · Scroll to see all`; the third item is reachable by scrolling in the reminder region. The new test adds those items via actual form submissions, rather than seeding them directly. Run `python -X utf8 -m tests.actual_food_checks --live` for live Windows verification. Default fixture mode passed 36 assertions; the other frontend suite passed 52. Flask tests were skipped here (dependency unavailable).
