from flask import Flask, render_template, request, send_file, redirect, url_for, flash, send_from_directory
from fpdf import FPDF
from io import BytesIO
from docx import Document
from docx.shared import Inches
import qrcode
import random, base64, csv, datetime
from pathlib import Path

try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except Exception:
    WEASYPRINT_AVAILABLE = False

HERE = Path(__file__).parent
TEMPLATE_PATH = HERE / "templates_doc/Goodwillstores_Raffle_Card_DarkGrey_Bordered_Template.docx"
OUTPUT_DIR = HERE / "output"
DATA_FILE = OUTPUT_DIR / "raffle_data.csv"
OUTPUT_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.secret_key = "replace-with-a-secret"


def load_existing_numbers():
    existing = set()
    if DATA_FILE.exists():
        with open(DATA_FILE, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing.add(row.get('raffle_number','').strip())
    return existing


def generate_unique_raffle_number():
    existing = load_existing_numbers()
    while True:
        number = ''.join(str(random.randint(0,9)) for _ in range(8))
        if number not in existing:
            return number


def replace_placeholders_in_docx(template_path: Path, name: str, raffle_number: str, qr_image_bytes: bytes) -> BytesIO:
    doc = Document(str(template_path))

    def replace_in_runs(paragraph, old, new):
        for run in paragraph.runs:
            if old in run.text:
                run.text = run.text.replace(old, new)

    for p in doc.paragraphs:
        replace_in_runs(p, "{{NAME}}", name)
        replace_in_runs(p, "{{RAFFLE_NUMBER}}", raffle_number)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_runs(p, "{{NAME}}", name)
                    replace_in_runs(p, "{{RAFFLE_NUMBER}}", raffle_number)

    # Insert QR where exact placeholder paragraph exists
    inserted = False
    for p in doc.paragraphs:
        if p.text.strip() == "{{QR_CODE}}":
            for i in range(len(p.runs)-1, -1, -1):
                p.runs[i]._element.getparent().remove(p.runs[i]._element)
            run = p.add_run()
            run.add_picture(BytesIO(qr_image_bytes), width=Inches(1.2))
            inserted = True
            break
    if not inserted:
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if p.text.strip() == "{{QR_CODE}}":
                            for i in range(len(p.runs)-1, -1, -1):
                                p.runs[i]._element.getparent().remove(p.runs[i]._element)
                            run = p.add_run()
                            run.add_picture(BytesIO(qr_image_bytes), width=Inches(1.2))
                            inserted = True
                            break
                    if inserted:
                        break
                if inserted:
                    break
            if inserted:
                break

    bio = BytesIO()
    doc.save(bio)
    bio.seek(0)
    return bio


def build_qr_image_bytes(name: str, raffle_number: str) -> bytes:
    data = f"{name} - Ticket #{raffle_number}"
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    bio = BytesIO()
    img.save(bio, format="PNG")
    bio.seek(0)
    return bio.getvalue()

def log_ticket(name, raffle_number):
    header = ['timestamp','name','raffle_number']
    exists = DATA_FILE.exists()
    with open(DATA_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(header)
        writer.writerow([datetime.datetime.utcnow().isoformat(), name, raffle_number])


@app.route("/", methods=["GET","POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        export = request.form.get("export","docx")
        if not name:
            flash("Enter a name.")
            return redirect(url_for("index"))

        raffle_number = generate_unique_raffle_number()
        qr_bytes = build_qr_image_bytes(name, raffle_number)
        docx_io = replace_placeholders_in_docx(TEMPLATE_PATH, name, raffle_number, qr_bytes)

        # Log/save ticket metadata and also save generated file in output/
        log_ticket(name, raffle_number)
        # save a server-side copy
        out_name_docx = OUTPUT_DIR / f"raffle_{raffle_number}.docx"
        with open(out_name_docx, 'wb') as f:
            f.write(docx_io.getbuffer())

        if export == "docx":
            filename = f"raffle_{raffle_number}.docx"
            # send the freshly saved copy
            return send_file(str(out_name_docx), as_attachment=True, download_name=filename, mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        else:
            if not WEASYPRINT_AVAILABLE:
                flash("PDF export requires WeasyPrint. Install system deps per README.")
                return redirect(url_for("index"))
            qr_b64 = base64.b64encode(qr_bytes).decode("ascii")
            qr_data_url = f"data:image/png;base64,{qr_b64}"
            rendered = render_template("ticket_pdf.html", name=name, raffle_number=raffle_number, qr_data_url=qr_data_url)
            pdf_io = BytesIO()
            HTML(string=rendered).write_pdf(pdf_io)
            pdf_io.seek(0)
            out_name_pdf = OUTPUT_DIR / f"raffle_{raffle_number}.pdf"
            with open(out_name_pdf, 'wb') as f:
                f.write(pdf_io.getbuffer())
            filename = f"raffle_{raffle_number}.pdf"
            return send_file(str(out_name_pdf), as_attachment=True, download_name=filename, mimetype="application/pdf")

    return render_template("index.html")


@app.route("/admin")
def admin():
    data = []
    if DATA_FILE.exists():
        with open(DATA_FILE, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            data = list(reader)
    return render_template("admin.html", data=data)


@app.route('/downloaded/<path:filename>')
def downloaded_file(filename):
    path = OUTPUT_DIR / filename
    if path.exists():
        return send_file(str(path), as_attachment=True, download_name=filename)
from flask import make_response

@app.route("/generate-pdf")
def generate_pdf():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=16)
    pdf.cell(200, 10, txt="🎉 PDF Generated Successfully!", ln=True, align="C")

    response = make_response(pdf.output(dest='S').encode('latin1'))
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'inline; filename=generated.pdf'
    return response404


if __name__ == "__main__":
    app.run(debug=True)
