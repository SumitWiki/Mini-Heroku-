#!/bin/bash
set -e

echo "🚀 Mini Heroku Setup"
echo "===================="

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

echo "✅ Docker found"

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker is not running. Please start Docker."
    exit 1
fi

echo "✅ Docker is running"

# Create .env if not exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env and set your email address"
fi

# Create necessary directories
mkdir -p nginx/certs nginx/vhost.d nginx/html apps

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and set your LETSENCRYPT_EMAIL"
echo "2. Run: docker compose up -d"
echo "3. Access web UI at http://localhost:5000"
echo ""
echo "For local testing, add to /etc/hosts:"
echo "  127.0.0.1 example.local miniheroku.local"
echo ""
