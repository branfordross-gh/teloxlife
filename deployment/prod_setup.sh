#!/bin/bash
# ============================================================
# TeloxLife Production Server Setup Script
# Run this on the PRODUCTION server (76.170.54.172) as branford
# Usage: bash prod_setup.sh
# ============================================================

set -e

echo "========================================="
echo "TeloxLife Production Server Setup"
echo "========================================="

# --- Step 1: System Update & Dependencies ---
echo ""
echo "[1/7] Installing system dependencies..."
sudo apt update
sudo apt install -y \
    python3 python3-venv python3-pip python3-dev \
    postgresql postgresql-contrib \
    nginx certbot python3-certbot-nginx \
    git curl wget build-essential libpq-dev

echo "✅ System dependencies installed"

# --- Step 2: PostgreSQL Setup ---
echo ""
echo "[2/7] Setting up PostgreSQL..."
sudo systemctl enable postgresql
sudo systemctl start postgresql

# Create database and set password
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'a1066727';" 2>/dev/null || true
sudo -u postgres createdb teloxlife 2>/dev/null || echo "Database 'teloxlife' may already exist"

# Allow local password auth
PG_HBA=$(sudo -u postgres psql -t -c "SHOW hba_file;" | xargs)
if ! grep -q "teloxlife" "$PG_HBA" 2>/dev/null; then
    echo "Configuring PostgreSQL authentication..."
    sudo sed -i 's/local   all             all                                     peer/local   all             all                                     md5/' "$PG_HBA" 2>/dev/null || true
    sudo systemctl restart postgresql
fi

echo "✅ PostgreSQL configured (db: teloxlife, user: postgres, pw: a1066727)"

# --- Step 3: Application Directory ---
echo ""
echo "[3/7] Setting up application directory..."
sudo mkdir -p /var/www/teloxlife
sudo chown -R branford:branford /var/www/teloxlife

echo "✅ Directory /var/www/teloxlife ready"

# --- Step 4: SSH Key Setup (authorize dev server) ---
echo ""
echo "[4/7] Setting up SSH authorized keys..."
mkdir -p ~/.ssh
chmod 700 ~/.ssh

# The dev server's public key
DEV_KEY="ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAACAQC25HMzxu8MnKyiAw3Mw9lUL4Sm2FlH8Pw42I6ic7vqdXGgZOBBJ5dZC7F3l5lnhYTSh5c7cy62qLAtr5oSe1LNnkDYP5faBgerU1qBrnohSLnnv0jCi8VN32use87ZF30HCRyZSVWFcMcQenUbYPDpKNt611RR5J3Co5+Uy3yHrAmDUCq5TVrBCLK29XOy9jbKz5nU1M2Gstr8oWJZD3Ki6l/uz+Qs+40Ho7T5JC4634sEpfO6w95o5+RC8vj2HuvOFXmcXSwKCYMTK2FhJa5yU1SmKajFfsy6w2gLdNhmr6AXSkeQdtNVo8SG6cFEXpFhUAc8neIRK5YE24tWcm1BlSFu7LlJxmLJp7hVboUs1GHG1GSViy9PZ3D1tMG5S9zGNT01nTPQjX6UOVI34+zG9H6ZT6KviH5xWg2/ujUu6B+E6kwVHicKCVE4Q1jYVubThbn8LgHhMbT7Hd1X1aXzWPTAFhMMFHYxWwNuEWmdgUwVIKj6TzAxj3sx3yw5giBqEwm/94JeZ8EM3nFh1p3jbP3sCKhpvyjBQ8NFQZy985EqOnJyByxYVpEtmLIrkBRpGToBuRmXl1UzP6BdZg7dD/R0wD/dQXYUEo/ZnAbqV2lkdA+DmgtOJTp594l7lZeljqU5aZXZq3q5/d+zl+h2rpJHEDpoc1S53IvNlNafFw== kjchae@gmail.com"

if ! grep -q "kjchae@gmail.com" ~/.ssh/authorized_keys 2>/dev/null; then
    echo "$DEV_KEY" >> ~/.ssh/authorized_keys
    chmod 600 ~/.ssh/authorized_keys
    echo "✅ Dev server SSH key authorized"
else
    echo "✅ Dev server SSH key already authorized"
fi

# --- Step 5: Verify SSH is running ---
echo ""
echo "[5/7] Verifying SSH service..."
sudo systemctl enable ssh
sudo systemctl start ssh

# Check if SSH port 22 is listening
if ss -tlnp | grep -q ':22 '; then
    echo "✅ SSH listening on port 22"
else
    echo "⚠️  SSH NOT listening on port 22 — check sshd config"
fi

# --- Step 6: Verify Nginx ---
echo ""
echo "[6/7] Verifying Nginx..."
sudo systemctl enable nginx
sudo systemctl start nginx
echo "✅ Nginx running"

# --- Step 7: Firewall Check ---
echo ""
echo "[7/7] Checking firewall..."
if command -v ufw &>/dev/null; then
    sudo ufw status | head -5
    echo ""
    echo "If UFW is active, make sure these ports are allowed:"
    echo "  sudo ufw allow 22/tcp   # SSH"
    echo "  sudo ufw allow 80/tcp   # HTTP"
    echo "  sudo ufw allow 443/tcp  # HTTPS"
else
    echo "UFW not installed (no firewall detected)"
fi

# --- Summary ---
echo ""
echo "========================================="
echo "Setup Complete! Summary:"
echo "========================================="
echo "PostgreSQL:  ✅ (db: teloxlife)"
echo "SSH:         $(ss -tlnp | grep -q ':22 ' && echo '✅' || echo '⚠️')"
echo "Nginx:       $(systemctl is-active nginx)"
echo "Python:      $(python3 --version 2>&1)"
echo ""
echo "NEXT STEPS:"
echo "1. Ensure your router forwards port 22 → this machine's LAN IP"
echo "2. Ensure your router forwards port 80 → this machine's LAN IP"
echo "3. Ensure your router forwards port 443 → this machine's LAN IP"
echo "4. Verify with: curl ifconfig.me  (should show 76.170.54.172)"
echo ""
echo "Once port forwarding is set, the dev server can:"
echo "  ssh branford@76.170.54.172"
echo "  rsync code + database over"
echo "========================================="
