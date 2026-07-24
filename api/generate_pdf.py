import markdown
from weasyprint import HTML

with open('/var/www/teloxlife/USER_PERFORMING_HANDOFF.md', 'r') as f:
    text = f.read()

html_content = markdown.markdown(text, extensions=['tables'])

html_string = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
    body {{
        font-family: Arial, sans-serif;
        color: #333;
        line-height: 1.6;
        padding: 20px;
    }}
    h1 {{
        color: #D4AF37;
        border-bottom: 2px solid #eee;
        padding-bottom: 10px;
    }}
    h2 {{
        color: #444;
        margin-top: 30px;
    }}
    h3 {{
        color: #666;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 20px;
        margin-bottom: 20px;
    }}
    th, td {{
        border: 1px solid #ddd;
        padding: 12px;
        text-align: left;
    }}
    th {{
        background-color: #f8f9fa;
        font-weight: bold;
    }}
    code {{
        background-color: #f1f1f1;
        padding: 2px 4px;
        border-radius: 4px;
    }}
</style>
</head>
<body>
{html_content}
</body>
</html>
"""

HTML(string=html_string).write_pdf('/var/www/teloxlife/html/incentive_guide.pdf')
print("PDF generated successfully.")
