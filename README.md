# Raffle Generator Pro - Flask App (with QR, dedupe, auto-save, admin)

## Quick start (local)

1. Create virtualenv and activate:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. Install packages:
   ```bash
   pip install -r requirements.txt
   ```

3. (Optional for PDF) Install WeasyPrint system deps (cairo, pango, gdk-pixbuf), then `pip install WeasyPrint`.

4. Run:
   ```bash
   gunicorn app:app --bind 0.0.0.0:5000
   ```
   or for debugging:
   ```bash
   python app.py
   ```

5. Visit http://127.0.0.1:5000

## Deploy to Render
- Create a GitHub repo with this project, then create a Render Web Service:
  - Build command: `pip install -r requirements.txt`
  - Start command: `gunicorn app:app`
- Ensure the `templates_doc/Goodwillstores_Raffle_Card_Template_PLACEHOLDER.docx` is present in repo.

## Notes
- Generated tickets are saved in `output/` (both DOCX and PDF if PDF export used).
- Metadata logged in `output/raffle_data.csv` (timestamp UTC, name, raffle_number).
- Admin page: `/admin` (not password protected by request).

