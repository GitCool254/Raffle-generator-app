from fpdf import FPDF

pdf = FPDF()
pdf.add_page()
pdf.set_font("Arial", size=16)

pdf.cell(200, 10, txt="PDF Generation Successful!", ln=True, align="C")
pdf.set_font("Arial", size=12)
pdf.multi_cell(0, 10, txt="This PDF was created successfully in Termux using FPDF.")

pdf.output("fpdf_output.pdf")

print("✅ PDF created successfully! Check 'fpdf_output.pdf'")

