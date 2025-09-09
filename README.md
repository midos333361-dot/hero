
# One-time WhatsApp QR Codes (Flask)

A small Flask app that generates **one-time-use** QR codes that redirect to your WhatsApp group invite URL on first use and become invalid afterward.

## Quick Deploy (Render.com)

1. Create a new **Web Service** on Render.
2. Connect this repository (or upload as a zip and create a repo).
3. Set:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
4. Set environment variables:
   - `TARGET_WHATSAPP_INVITE` = your WhatsApp invite link (we've put yours by default in app.py; you can override here).
   - `ADMIN_TOKEN` = nxSb1FvwTDfA8R8clucISJqf
5. Deploy.

### Generate 100 QR codes after deploy
Open in browser:
```
https://YOUR_DOMAIN/admin/generate?token=nxSb1FvwTDfA8R8clucISJqf&n=100
```
It will create 100 codes and PNGs on the server.

### Download all QR PNGs + manifest.csv
```
https://YOUR_DOMAIN/admin/download?token=nxSb1FvwTDfA8R8clucISJqf
```

## PythonAnywhere / Railway
- Use the same environment variables and start command (Gunicorn).
- Map your web app root to `app:app`.

## Local run
```bash
export TARGET_WHATSAPP_INVITE="https://chat.whatsapp.com/DhfAVvF57lZI3x50lH8uIc?mode=ems_copy_c"
export ADMIN_TOKEN="nxSb1FvwTDfA8R8clucISJqf"
pip install -r requirements.txt
python app.py
# then open /admin/generate?token=nxSb1FvwTDfA8R8clucISJqf&n=100
```

## Notes
- Codes are stored in `codes.db` (SQLite).
- PNG files live in `qrcodes/`.
- The app computes the public base URL dynamically from the request so links inside QR codes will match your domain.
- To regenerate from scratch, call **POST** `/admin/reset?token=...` then `/admin/generate` again.
