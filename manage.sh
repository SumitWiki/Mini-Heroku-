#!/bin/bash
# Mini Heroku - Management Script

set -e

case "$1" in
  start)
    echo "🚀 Starting Mini Heroku..."
    docker compose up -d
    sleep 3
    echo "✅ Services started!"
    echo "   Web UI: http://localhost:5000"
    docker compose ps
    ;;
    
  stop)
    echo "🛑 Stopping Mini Heroku..."
    docker compose down
    echo "✅ All services stopped"
    ;;
    
  restart)
    echo "🔄 Restarting Mini Heroku..."
    docker compose restart
    echo "✅ Services restarted"
    ;;
    
  logs)
    SERVICE=${2:-webui}
    echo "📋 Showing logs for $SERVICE..."
    docker compose logs -f "$SERVICE"
    ;;
    
  status)
    echo "📊 Mini Heroku Status"
    echo "===================="
    echo ""
    docker compose ps
    echo ""
    echo "Web UI Health:"
    curl -s http://localhost:5000/health 2>/dev/null && echo "" || echo "❌ Web UI not responding"
    ;;
    
  rebuild)
    SERVICE=${2:-webui}
    echo "🔨 Rebuilding $SERVICE..."
    docker compose up -d --build "$SERVICE"
    echo "✅ $SERVICE rebuilt"
    ;;
    
  clean)
    echo "🧹 Cleaning up..."
    docker compose down -v
    echo "✅ Containers and volumes removed"
    ;;
    
  ui)
    echo "🌐 Opening Web UI..."
    xdg-open http://localhost:5000 2>/dev/null || open http://localhost:5000 2>/dev/null || echo "Open http://localhost:5000 in your browser"
    ;;
    
  *)
    echo "Mini Heroku - Management Script"
    echo ""
    echo "Usage: ./manage.sh [command]"
    echo ""
    echo "Commands:"
    echo "  start          Start all services"
    echo "  stop           Stop all services"
    echo "  restart        Restart all services"
    echo "  status         Show status of all services"
    echo "  logs [svc]     Show logs (default: webui)"
    echo "  rebuild [svc]  Rebuild service (default: webui)"
    echo "  clean          Stop and remove all containers/volumes"
    echo "  ui             Open web UI in browser"
    echo ""
    echo "Examples:"
    echo "  ./manage.sh start"
    echo "  ./manage.sh logs nginx-proxy"
    echo "  ./manage.sh rebuild webui"
    echo ""
    exit 1
    ;;
esac
