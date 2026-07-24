import os
from weasyprint import HTML

project_root = "/var/www/teloxlife"
html_file = os.path.join(project_root, "html", "incentive_guide_ko.html")
output_pdf = os.path.join(project_root, "html", "incentive_guide_ko.pdf")

try:
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # WeasyPrint needs base_url to resolve relative paths if any
    HTML(string=html_content, base_url=os.path.join(project_root, "html")).write_pdf(output_pdf)
    print(f"Success: Generated {output_pdf}")
except Exception as e:
    print(f"Error generating PDF: {e}")
