import sys

def replace_in_file(filepath, old_text, new_text):
    with open(filepath, 'r') as f:
        content = f.read()
    content = content.replace(old_text, new_text)
    with open(filepath, 'w') as f:
        f.write(content)

# Update main.py
replace_in_file('/var/www/teloxlife/api/main.py', 
                "if current_user.email != 'branfordross@gmail.com':", 
                "if current_user.email not in ['branfordross@gmail.com', 'usazeus101@gmail.com']:")

# Update app.js
replace_in_file('/var/www/teloxlife/html/app.js',
                "state.user.email==='branfordross@gmail.com'",
                "['branfordross@gmail.com', 'usazeus101@gmail.com'].includes(state.user.email)")

replace_in_file('/var/www/teloxlife/html/app.js',
                "state.user.email !== 'branfordross@gmail.com'",
                "!['branfordross@gmail.com', 'usazeus101@gmail.com'].includes(state.user.email)")

replace_in_file('/var/www/teloxlife/html/app.js',
                "Total Users",
                "Total Members")

replace_in_file('/var/www/teloxlife/html/app.js',
                "View Users",
                "View Members")

replace_in_file('/var/www/teloxlife/html/app.js',
                "User Management",
                "Member Management")

print("Files updated.")
