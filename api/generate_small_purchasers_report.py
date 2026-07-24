import os
import sys
import datetime
from decimal import Decimal
import markdown
from weasyprint import HTML

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import database
import models

def generate_report():
    db = database.SessionLocal()
    try:
        # Get all members
        members = db.query(models.Member).all()
        
        small_purchasers = []
        for m in members:
            # Get completed orders
            completed_orders = db.query(models.Order).filter(
                models.Order.member_id == m.id,
                models.Order.status == 'COMPLETED'
            ).order_by(models.Order.created_at.desc()).all()
            
            total_spent = sum(o.total_amount for o in completed_orders)
            
            # We filter if either the sum of completed orders or the stored accumulated_sales is < 1000
            # (To capture anyone who has bought < 1000 dynamically and reliably)
            effective_total = Decimal(str(total_spent))
            stored_sales = m.accumulated_sales or Decimal('0.00')
            
            # We classify as small purchaser if they spent < 1000
            # If they have no orders but stored sales is >= 1000 (e.g. seeded), we check both
            if effective_total < 1000 or stored_sales < 1000:
                small_purchasers.append({
                    'name': m.full_name or 'No Name',
                    'email': m.email,
                    'stored_sales': stored_sales,
                    'calculated_sales': effective_total,
                    'orders': completed_orders
                })
        
        # Sort small purchasers by calculated sales descending, then by name
        small_purchasers.sort(key=lambda x: (x['calculated_sales'], x['name']))
        
        # Generate Markdown content
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        markdown_content = f"""# TeloX Network - Small Amount Purchasers Report

**Generated on:** {now_str}  
**Target Group:** Registered members with total purchases less than $1,000.  
**Total Members Identified:** {len(small_purchasers)}

---

## Executive Summary
This report lists all members of the TeloX platform who have completed purchases totaling less than $1,000. This data assists administrators in identifying accounts that require reactivation campaigns, profile reviews, or validation of status.

---

## Detailed Member List

"""
        
        for idx, sp in enumerate(small_purchasers, 1):
            markdown_content += f"### {idx}. {sp['name']} ({sp['email']})\n"
            markdown_content += f"- **Stored Accumulated Sales:** ${sp['stored_sales']:.2f}\n"
            markdown_content += f"- **Calculated Orders Total:** ${sp['calculated_sales']:.2f}\n"
            
            if sp['orders']:
                markdown_content += "- **Purchase History:**\n"
                markdown_content += "  | Order ID | Date | Amount | Status |\n"
                markdown_content += "  | --- | --- | --- | --- |\n"
                for o in sp['orders']:
                    date_str = o.created_at.strftime("%Y-%m-%d %H:%M") if o.created_at else "N/A"
                    markdown_content += f"  | `{str(o.id)[:8]}...` | {date_str} | ${o.total_amount:.2f} | **{o.status}** |\n"
            else:
                markdown_content += "- **Purchase History:** *No completed orders found in database.*\n"
            
            markdown_content += "\n---\n\n"
            
        # Write Markdown file
        md_file_path = '/var/www/teloxlife/html/small_purchasers_report.md'
        with open(md_file_path, 'w') as f:
            f.write(markdown_content)
        print(f"Markdown report saved to {md_file_path}")
        
        # Render Markdown to HTML for PDF conversion
        html_body = markdown.markdown(markdown_content, extensions=['tables'])
        
        # Premium CSS styling for the PDF
        html_string = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>TeloX Network - Small Amount Purchasers Report</title>
<style>
    @page {{
        size: A4;
        margin: 20mm;
        @bottom-right {{
            content: "Page " counter(page) " of " counter(pages);
            font-size: 8pt;
            color: #777;
        }}
        @bottom-left {{
            content: "TeloX Network Confidential";
            font-size: 8pt;
            color: #777;
        }}
    }}
    body {{
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        color: #333;
        line-height: 1.5;
        font-size: 10pt;
    }}
    h1 {{
        color: #1a1a1a;
        font-size: 22pt;
        border-bottom: 2px solid #D4AF37;
        padding-bottom: 8px;
        margin-bottom: 15px;
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    h2 {{
        color: #333;
        font-size: 14pt;
        margin-top: 25px;
        border-bottom: 1px solid #ddd;
        padding-bottom: 5px;
    }}
    h3 {{
        color: #444;
        font-size: 11pt;
        margin-top: 20px;
        margin-bottom: 8px;
        background-color: #f9f9f9;
        padding: 6px 10px;
        border-left: 3px solid #D4AF37;
    }}
    p, ul, li {{
        margin-bottom: 8px;
    }}
    strong {{
        color: #111;
    }}
    table {{
        width: 100%;
        border-collapse: collapse;
        margin-top: 8px;
        margin-bottom: 12px;
        font-size: 9pt;
    }}
    th, td {{
        border: 1px solid #e0e0e0;
        padding: 6px 10px;
        text-align: left;
    }}
    th {{
        background-color: #f5f5f5;
        font-weight: bold;
        color: #555;
    }}
    tr:nth-child(even) {{
        background-color: #fafafa;
    }}
    code {{
        font-family: 'Courier New', Courier, monospace;
        background-color: #f4f4f4;
        padding: 2px 4px;
        border-radius: 3px;
        font-size: 8.5pt;
    }}
    hr {{
        border: 0;
        border-top: 1px solid #eee;
        margin: 20px 0;
    }}
</style>
</head>
<body>
{html_body}
</body>
</html>
"""
        
        pdf_file_path = '/var/www/teloxlife/html/small_purchasers_report.pdf'
        HTML(string=html_string).write_pdf(pdf_file_path)
        print(f"PDF report successfully rendered and saved to {pdf_file_path}")
        
    except Exception as e:
        print(f"Error generating report: {e}")
        raise e
    finally:
        db.close()

if __name__ == '__main__':
    generate_report()
