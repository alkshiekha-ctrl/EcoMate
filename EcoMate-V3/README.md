# EcoMate V3 — integration candidate

Team Kieran branch + V2 dashboard. Same-origin Flask, MySQL, public HTML/CSS/JS. Not yet production-certified.

## Local setup
Python 3.11+ and MySQL 8 required. From repository root:

1. Create a virtual environment (`python -m venv .venv`), activate it, then `python -m pip install -r api/requirements.txt`.
2. Copy `.env.example` to `.env` and configure a dedicated MySQL account and database. Do not commit `.env`.
3. For an empty database, execute `db/schema.sql`, `db/teams.sql`, `db/v3.sql`, then `db/bin_rules_data.sql` in that order. For an existing database, back up and inspect its schema; apply only missing migrations. These scripts are not repeatable migrations.
4. Run `python api/app.py`; open http://127.0.0.1:5000/register.html and register, or login.html for existing accounts.
5. Run `python -m unittest discover -s tests -v`.

## Deployment
Linux: `gunicorn --chdir api --bind 0.0.0.0:8000 app:app` behind an HTTPS reverse proxy. Set environment variables through hosting secrets. Configure database TLS, backups, request limits/rate limiting, monitoring and dependency lock before public launch. Flask development server is not production infrastructure. Camera access requires HTTPS or localhost and browser BarcodeDetector support; manual lookup remains available.

## API
Existing /login, /signup, /team, /team/create, /team/join, /team/leave, /products/<barcode>, /recipes, /health retained. New /api/foods (GET, POST), /api/foods/<id> (PUT, PATCH), /api/me (GET), /api/logout (POST), /api/suggestions (POST). Authenticated requests use Authorization: Bearer <token>. Food status transitions active to eaten/wasted. Food IDs are database IDs, scoped to account. Date type and reminder preference persisted. Dashboard uses database foods, no automatic import of legacy browser storage (avoid assigning shared browser data to wrong account).

## Known limitations / release gates
- MySQL and external API integration not exercised in this environment. Run actual DB tests including cross-account isolation, duplicate signup, team membership and food transitions before release.
- Analytics, leaderboard and some profile settings remain team previews; marked accordingly. No invented scoring or streak rules. Bin guidance remains existing general frontend guidance; team SQL seed not wired to search. Verify council rules before publishing.
- Camera support is browser-dependent; no universal decoder bundled. OpenRouter requires configured key; review recipe safety and output. Token stored in localStorage to preserve team contract; review XSS, token lifecycle, abuse limits and privacy before public deployment.
- Prior V2 QA logs are historical reference only, not V3 test evidence. New smoke tests require dependencies. No automatic migration of legacy localStorage data.
