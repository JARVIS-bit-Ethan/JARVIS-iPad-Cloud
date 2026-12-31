# J.A.R.V.I.S. iPad Cloud — Upgrade

## Included
- `app.py`: updated dashboard and existing CLōD-compatible Flask backend
- `requirements.txt`: Python dependencies
- `Procfile`: Render web process

## Deploy
1. Keep your existing Render environment variables unchanged.
2. Replace the repository's `app.py`, `requirements.txt`, and `Procfile` with these files.
3. Keep the Render start command as `gunicorn app:app --bind 0.0.0.0:$PORT` (or use the included Procfile).
4. Commit and push the changes, then let Render deploy.

Do not put API keys or PINs in these files or commit them to GitHub.

## Notes
- Contacts, custom app links and notes are stored in this browser on this device using local browser storage.
- The app PIN only hides this page in the current browser; it is not iPad-level security.
- App links open supported websites/apps only. iPadOS does not let a website control every installed app.
- Voice output uses browser speech synthesis. Voice input depends on browser support; if unavailable, use the iPad keyboard dictation feature if enabled.
