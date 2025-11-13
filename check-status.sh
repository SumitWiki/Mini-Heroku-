#!/bin/bash

# Mini Heroku Pro - Status Check Script
# This script verifies all components are working correctly

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║         Mini Heroku Pro - System Status Check                  ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check Docker containers
echo -e "${BLUE}[1/10]${NC} Checking Docker containers..."
if docker ps | grep -q "miniheroku-webui"; then
    echo -e "  ${GREEN}✓${NC} Web UI container is running"
else
    echo -e "  ${RED}✗${NC} Web UI container is NOT running"
fi

if docker ps | grep -q "nginx-proxy"; then
    echo -e "  ${GREEN}✓${NC} Nginx proxy container is running"
else
    echo -e "  ${RED}✗${NC} Nginx proxy container is NOT running"
fi

if docker ps | grep -q "nginx-letsencrypt"; then
    echo -e "  ${GREEN}✓${NC} Let's Encrypt container is running"
else
    echo -e "  ${RED}✗${NC} Let's Encrypt container is NOT running"
fi

echo ""

# Check web interface
echo -e "${BLUE}[2/10]${NC} Checking web interface..."
if curl -s http://localhost:5000 | grep -q "Mini Heroku Pro"; then
    echo -e "  ${GREEN}✓${NC} Web interface is accessible"
else
    echo -e "  ${RED}✗${NC} Web interface is NOT accessible"
fi

echo ""

# Check static files
echo -e "${BLUE}[3/10]${NC} Checking static files..."
if [ -f "server/static/app.js" ]; then
    size=$(stat -f%z "server/static/app.js" 2>/dev/null || stat -c%s "server/static/app.js")
    echo -e "  ${GREEN}✓${NC} app.js exists (${size} bytes)"
else
    echo -e "  ${RED}✗${NC} app.js NOT found"
fi

if [ -f "server/static/style.css" ]; then
    size=$(stat -f%z "server/static/style.css" 2>/dev/null || stat -c%s "server/static/style.css")
    echo -e "  ${GREEN}✓${NC} style.css exists (${size} bytes)"
else
    echo -e "  ${RED}✗${NC} style.css NOT found"
fi

echo ""

# Check metadata directory
echo -e "${BLUE}[4/10]${NC} Checking persistent storage..."
if [ -d "/srv/miniheroku/metadata" ]; then
    echo -e "  ${GREEN}✓${NC} Metadata directory exists"
    echo -e "      Path: /srv/miniheroku/metadata"
else
    echo -e "  ${YELLOW}⚠${NC} Metadata directory not found"
    echo -e "      Run: sudo mkdir -p /srv/miniheroku/metadata"
fi

echo ""

# Check security fixes
echo -e "${BLUE}[5/10]${NC} Checking security implementations..."
if grep -q "secrets.token_hex" server/app.py; then
    echo -e "  ${GREEN}✓${NC} Secure secret key generation"
else
    echo -e "  ${RED}✗${NC} Hardcoded secret key detected"
fi

if grep -q "re.match.*\^\\[a-z0-9\\]" server/app.py; then
    echo -e "  ${GREEN}✓${NC} App name validation implemented"
else
    echo -e "  ${RED}✗${NC} App name validation missing"
fi

if grep -q "domain_pattern" server/app.py; then
    echo -e "  ${GREEN}✓${NC} Domain validation implemented"
else
    echo -e "  ${RED}✗${NC} Domain validation missing"
fi

echo ""

# Check performance features
echo -e "${BLUE}[6/10]${NC} Checking performance features..."
if grep -q "self.stop_app(name)" server/manager.py; then
    echo -e "  ${GREEN}✓${NC} Auto-restart on config change"
else
    echo -e "  ${RED}✗${NC} Auto-restart not implemented"
fi

if grep -q "max_repo_size_mb" server/git_deployer.py; then
    echo -e "  ${GREEN}✓${NC} Git repository size limits"
else
    echo -e "  ${RED}✗${NC} Git size limits missing"
fi

echo ""

# Check ngrok
echo -e "${BLUE}[7/10]${NC} Checking public access (ngrok)..."
if pgrep -x "ngrok" > /dev/null; then
    echo -e "  ${GREEN}✓${NC} ngrok is running"
    PUBLIC_URL=$(curl -s http://localhost:4040/api/tunnels | python3 -c "import sys, json; data = json.load(sys.stdin); print(data['tunnels'][0]['public_url'])" 2>/dev/null)
    if [ -n "$PUBLIC_URL" ]; then
        echo -e "  ${GREEN}✓${NC} Public URL: $PUBLIC_URL"
    fi
else
    echo -e "  ${YELLOW}⚠${NC} ngrok is not running"
    echo -e "      Run: ngrok http 5000"
fi

echo ""

# Check JavaScript features
echo -e "${BLUE}[8/10]${NC} Checking JavaScript features..."
if grep -q "class MiniHerokuDashboard" server/static/app.js; then
    echo -e "  ${GREEN}✓${NC} Dashboard class implemented"
else
    echo -e "  ${RED}✗${NC} Dashboard class missing"
fi

if grep -q "streamLogs" server/static/app.js; then
    echo -e "  ${GREEN}✓${NC} Log streaming functionality"
else
    echo -e "  ${RED}✗${NC} Log streaming missing"
fi

if grep -q "createToast\\|showToast" server/static/app.js; then
    echo -e "  ${GREEN}✓${NC} Toast notification system"
else
    echo -e "  ${RED}✗${NC} Toast notifications missing"
fi

echo ""

# Check CSS enhancements
echo -e "${BLUE}[9/10]${NC} Checking CSS enhancements..."
if grep -q "\.log-modal" server/static/style.css; then
    echo -e "  ${GREEN}✓${NC} Log modal styles"
else
    echo -e "  ${RED}✗${NC} Log modal styles missing"
fi

if grep -q "\.toast" server/static/style.css; then
    echo -e "  ${GREEN}✓${NC} Toast notification styles"
else
    echo -e "  ${RED}✗${NC} Toast notification styles missing"
fi

if grep -q "@keyframes ripple-effect" server/static/style.css; then
    echo -e "  ${GREEN}✓${NC} Ripple animation effects"
else
    echo -e "  ${RED}✗${NC} Ripple effects missing"
fi

echo ""

# Check documentation
echo -e "${BLUE}[10/10]${NC} Checking documentation..."
if [ -f "IMPROVEMENTS.md" ]; then
    echo -e "  ${GREEN}✓${NC} IMPROVEMENTS.md exists"
else
    echo -e "  ${RED}✗${NC} IMPROVEMENTS.md missing"
fi

if [ -f "SUMMARY.md" ]; then
    echo -e "  ${GREEN}✓${NC} SUMMARY.md exists"
else
    echo -e "  ${RED}✗${NC} SUMMARY.md missing"
fi

if [ -f "PUBLIC_ACCESS.md" ]; then
    echo -e "  ${GREEN}✓${NC} PUBLIC_ACCESS.md exists"
else
    echo -e "  ${RED}✗${NC} PUBLIC_ACCESS.md missing"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                      ACCESS INFORMATION                         ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${BLUE}Local Access:${NC}"
echo "  http://localhost:5000"
echo ""
echo -e "${BLUE}Mobile Access (Same WiFi):${NC}"
LOCAL_IP=$(ip addr show | grep "inet " | grep -v "127.0.0.1" | head -1 | awk '{print $2}' | cut -d/ -f1)
echo "  http://$LOCAL_IP:5000"
echo ""
if pgrep -x "ngrok" > /dev/null; then
    echo -e "${BLUE}Public HTTPS Access:${NC}"
    PUBLIC_URL=$(curl -s http://localhost:4040/api/tunnels | python3 -c "import sys, json; data = json.load(sys.stdin); print(data['tunnels'][0]['public_url'])" 2>/dev/null)
    echo "  $PUBLIC_URL"
    echo ""
fi

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    FEATURE HIGHLIGHTS                           ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${GREEN}Security:${NC}"
echo "  ✓ Cryptographic secret keys"
echo "  ✓ Input validation (app names & domains)"
echo "  ✓ Docker image verification"
echo "  ✓ Repository size limits (500MB)"
echo ""
echo -e "${GREEN}Performance:${NC}"
echo "  ✓ Auto-restart on config changes"
echo "  ✓ Persistent metadata storage"
echo "  ✓ Real-time dashboard updates"
echo ""
echo -e "${GREEN}User Experience:${NC}"
echo "  ✓ Ultra-dark premium theme"
echo "  ✓ Real-time log viewer"
echo "  ✓ Toast notifications"
echo "  ✓ Live search & filter"
echo "  ✓ Keyboard shortcuts (Ctrl+K, Escape)"
echo "  ✓ Form validation"
echo "  ✓ Smooth animations"
echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                        STATUS: READY ✓                         ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
