# J.A.R.V.I.S. iPad Cloud Upgrade

Files:
- `app.py`: Flask backend and responsive holographic HUD.
- `requirements.txt`: Python packages.
- `Procfile`: Render/Gunicorn start command.

Keep these existing Render environment variables unchanged:
`AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, `AI_PROVIDER_NAME`.
Never place API keys in GitHub or browser code.

Deploy:
1. Back up the current working GitHub file.
2. Upload these files to the existing repository.
3. Ensure Render uses `gunicorn app:app --bind 0.0.0.0:$PORT`.
4. Deploy and test `/health`, `/api/status`, and the website.

Included:
- Animated hologram and HUD, QUICK/FULL chat, British browser speech output.
- Push-to-talk browser speech recognition (support varies by Safari/iPadOS).
- Local browser notes (not cloud-synced).
- Weather/map search launchers, Apple Music/Spotify launchers.
- SMS/email composer launchers (the user reviews and sends).
- Smart-home launch point and browser-level controls.

Limitations:
- Real smart-home control requires a compatible authenticated integration.
- Music playback is handled by the music service.
- SMS/email are not sent automatically.
- A webpage cannot control arbitrary iPad settings or other apps.
- Microphone is push-to-talk; no hidden or always-on recording.
- QUICK and FULL each make one provider request to avoid unnecessary API usage.
