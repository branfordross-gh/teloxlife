with open('/var/www/teloxlife/html/app.js', 'r') as f:
    content = f.read()

old_block = """        } else if (type === 'dividends' || type === 'transactions') {
            title.textContent = 'Transaction Ledger';
            const data = await apiCall('/api/admin/transactions?tx_type=DIVIDEND_ALL', 'GET');
            html += '<tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">User</th><th style="padding:8px;">Type</th><th style="padding:8px;">Source</th><th style="padding:8px;">Amount</th><th style="padding:8px;">Date</th><th style="padding:8px; text-align:right;">Actions</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(t => {
                    html += `<tr style="border-bottom: 1px solid var(--border-light);">
                        <td style="padding:8px;">${t.user_email || 'System'}</td>
                        <td style="padding:8px;">${t.tx_type}</td>
                        <td style="padding:8px;">${t.description}</td>
                        <td style="padding:8px;">$${fmt(t.amount)}</td>
                        <td style="padding:8px;">${new Date(t.created_at).toLocaleString()}</td>
                        <td style="padding:8px; text-align:right;">
                            <button class="btn-outline" style="padding:2px 6px; font-size:0.7rem; border-color:var(--accent-red); color:var(--accent-red);" 
                                    onclick="deleteTransaction('${t.id}')">Delete</button>
                        </td>
                    </tr>`;
                });
            }
        }"""

new_block = """        } else if (type === 'dividends' || type === 'transactions') {
            title.textContent = 'Incentive Ledger';
            html += `<div style="margin-bottom:15px; display:flex; gap:10px;">
                        <button class="btn-outline" onclick="showAdminList('transactions', 'COMMISSION')">Sponsoring</button>
                        <button class="btn-outline" onclick="showAdminList('transactions', 'DAILY_BONUS')">Daily</button>
                        <button class="btn-outline" onclick="showAdminList('transactions', 'WEEKLY_BONUS')">Weekly</button>
                        <button class="btn-outline" onclick="showAdminList('transactions', 'MONTHLY_BONUS')">Monthly</button>
                    </div>`;
            const txType = arguments[2] || 'COMMISSION';
            const data = await apiCall('/api/admin/transactions?tx_type=' + txType, 'GET');
            html += '<table style="width:100%; border-collapse:collapse;"><tr style="border-bottom: 1px solid var(--border-light); color:var(--text-secondary);"><th style="padding:8px;">User</th><th style="padding:8px;">Type</th><th style="padding:8px;">Source</th><th style="padding:8px;">Amount</th><th style="padding:8px;">Date</th><th style="padding:8px; text-align:right;">Actions</th></tr>';
            if (Array.isArray(data)) {
                data.forEach(t => {
                    html += `<tr style="border-bottom: 1px solid var(--border-light);">
                        <td style="padding:8px;">${t.user_email || 'System'}</td>
                        <td style="padding:8px;">${t.tx_type}</td>
                        <td style="padding:8px;">${t.description}</td>
                        <td style="padding:8px;">$${fmt(t.amount)}</td>
                        <td style="padding:8px;">${new Date(t.created_at).toLocaleString()}</td>
                        <td style="padding:8px; text-align:right;">
                            <button class="btn-outline" style="padding:2px 6px; font-size:0.7rem; border-color:var(--accent-red); color:var(--accent-red);" 
                                    onclick="deleteTransaction('${t.id}')">Delete</button>
                        </td>
                    </tr>`;
                });
            }
        }"""

content = content.replace(old_block, new_block)
with open('/var/www/teloxlife/html/app.js', 'w') as f:
    f.write(content)
