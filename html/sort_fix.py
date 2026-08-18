path = '/var/www/teloxlife/html/admin.js'
with open(path) as f:
    content = f.read()

old = '''                    const nameA = (a.full_name || '').trim();
                    const nameB = (b.full_name || '').trim();
                    return nameA.localeCompare(nameB, undefined, { numeric: true, sensitivity: 'base' });'''

new = '''                    const timeA = a.qualified_at ? new Date(a.qualified_at).getTime() : 0;
                    const timeB = b.qualified_at ? new Date(b.qualified_at).getTime() : 0;
                    return timeA - timeB;'''

if old not in content:
    print('ERROR: old block not found')
    raise SystemExit(1)

content = content.replace(old, new, 1)
with open(path, 'w') as f:
    f.write(content)
print('OK: sort changed to rank then qualification date')
