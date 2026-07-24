#!/bin/bash
# ============================================================
# TeloxLife Production Deployment Script
# Run this on the PRODUCTION server as branford
# Usage: bash prod_deploy.sh
# ============================================================

set -e

DEV_SERVER="kchae@76.170.48.63"
APP_DIR="/var/www/teloxlife"

echo "========================================="
echo "TeloxLife Production Deployment"
echo "========================================="

# --- Step 1: Sync Files ---
echo ""
echo "[1/6] Syncing application files from dev server..."
# Using rsync to copy all files, excluding venv, __pycache__, and git
rsync -avz --progress --exclude 'venv*' --exclude '__pycache__' --exclude '.git' \
    $DEV_SERVER:$APP_DIR/ $APP_DIR/

echo "✅ Files synced successfully"

# --- Step 2: Restore Database ---
echo ""
echo "[2/6] Restoring database..."
# Drop existing tables if any, and restore from dump
sudo -u postgres psql -d teloxlife -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
sudo -u postgres psql -d teloxlife < $APP_DIR/deployment/teloxlife_dump.sql

echo "✅ Database restored"

# --- Step 3: Setup Virtual Environment ---
echo ""
echo "[3/6] Setting up Python virtual environment..."
cd $APP_DIR/api
python3 -m venv venv312
source venv312/bin/activate
pip install -r requirements.txt

echo "✅ Python dependencies installed"

# --- Step 4: Setup Systemd Service ---
echo ""
echo "[4/6] Setting up systemd service..."
sudo bash -c "cat > /etc/systemd/system/teloxlife.service << 'EOF'
[Unit]
Description=TeloxLife API Server
After=network.target postgresql.service

[Service]
Type=simple
User=branford
WorkingDirectory=/var/www/teloxlife/api
EnvironmentFile=/var/www/teloxlife/api/.env
ExecStart=/var/www/teloxlife/api/venv312/bin/uvicorn main:app --host 0.0.0.0 --port 8001
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF"

sudo systemctl daemon-reload
sudo systemctl enable teloxlife
sudo systemctl restart teloxlife

echo "✅ Systemd service created and started"

# --- Step 5: Setup Nginx ---
echo ""
echo "[5/6] Configuring Nginx..."
sudo bash -c "cat > /etc/nginx/sites-available/teloxlife.com << 'EOF'
server {
    listen 80;
    server_name teloxlife.com www.teloxlife.com;

    location / {
        proxy_pass http://localhost:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static/ {
        alias /var/www/teloxlife/html/;
    }
}
EOF"

sudo ln -sf /etc/nginx/sites-available/teloxlife.com /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

echo "✅ Nginx configured"

# --- Step 6: Setup SSL ---
echo ""
echo "[6/6] Setting up SSL certificate..."
echo "Running certbot to get SSL certificate..."
sudo certbot --nginx -d teloxlife.com -d www.teloxlife.com --non-interactive --agree-tos -m branfordross@gmail.com || echo "⚠️ Certbot failed. Check if domain is pointing to this server's IP."

echo ""
echo "========================================="
echo "Deployment Complete!"
echo "========================================="
echo "You can check the API service status with:"
echo "  sudo systemctl status teloxlife"
echo ""
echo "Verify the site at https://teloxlife.com"
echo "========================================="
