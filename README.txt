J.A.R.V.I.S. iPad Cloud Command Centre — Upgrade Bundle

FILES
- app.py: Flask app and complete responsive dashboard.
- requirements.txt: Python dependencies.
- Procfile: Render start command.

DEPLOY
1. Keep a copy of your current GitHub files before replacing anything.
2. Replace app.py, requirements.txt and Procfile in the existing GitHub repository with these versions.
3. Commit the changes and let Render deploy.
4. Keep the existing Render environment variables unchanged:
   AI_API_KEY, AI_BASE_URL, AI_MODEL, AI_PROVIDER_NAME.
5. Render start command: gunicorn app:app --bind 0.0.0.0:$PORT

FEATURES
- Responsive blue HUD dashboard and hologram illustration.
- Scrollable chat, QUICK/FULL mode, browser speech output and optional speech recognition.
- Contacts with call/text/email links.
- Custom app and website shortcuts.
- Mission/task list with optional due dates.
- Intelligence links for weather, news, maps and calendar; travel notes.
- Smart-home control-page shortcuts (requires an external compatible service for actual device control).
- Study Mode prompt, entertainment shortcuts, local memory notes.
- JSON backup and restore for contacts, shortcuts, missions, smart-home links, memory and travel notes.
- Basic system diagnostics.

IMPORTANT LIMITATIONS
- Personal data is stored in this browser's local storage, not in a permanent cloud database. It can be lost if browser data is cleared or the browser/device is changed. Download backups regularly and keep them somewhere safe.
- Backup restore requires a previously downloaded JARVIS JSON backup.
- Weather/news/travel links open external services; they are not live feeds embedded in this dashboard.
- Smart-home links are shortcuts only. Device control requires a compatible provider integration.
- iPadOS does not allow a website to replace the operating system or universally control/launch all installed apps.
- Voice recognition availability depends on the browser and iPadOS. Keyboard dictation is an alternative.
- The existing AI endpoint has rate limiting but this bundle does not add user authentication. Do not share the dashboard URL publicly or enter passwords, PINs, API keys or other secrets into chat or notes. Have the account owner review access/security before using it with private data.
