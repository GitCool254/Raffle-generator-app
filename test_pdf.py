from weasyprint import HTML

html_content = """
<h1 style='color:blue;'>PDF generation successful!</h1>
<p>This PDF was created using WeasyPrint in Termux.</p>
"""

try:
    HTML(string=html_content).write_pdf("test_output.pdf")
    print("✅ PDF created successfully! Check 'test_output.pdf'")
except Exception as e:
    print("❌ Error generating PDF:", e)
