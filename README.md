# Mini Heroku - Containerized Deployment Platform

A lightweight, self-hosted "mini-Heroku" for deploying multiple apps on a single server using Docker, nginx-proxy, and Let's Encrypt.

## Features

- 🚀 **Easy Deployment**: Simple web UI to deploy Docker containers
- 🔒 **Auto SSL**: Automatic HTTPS certificates via Let's Encrypt
- 🌐 **Multi-App**: Deploy multiple apps on one server with domain-based routing
- 📊 **Health Monitoring**: Automatic health checks every minute
- 🔄 **Auto-Restart**: Crashed apps are automatically restarted
- 📧 **Email Alerts**: Optional alerts when apps crash (configurable)
- 🐳 **Docker-Native**: Uses Docker SDK for container management

## Stack

- **nginx-proxy**: Automated nginx reverse proxy for Docker containers
- **letsencrypt-companion**: Automatic SSL certificate management
- **Flask**: Web UI for deployment management
- **Docker SDK**: Programmatic container control

## Quick Start

### Prerequisites

- Docker Engine (20.10+)
- Docker Compose V2
- Ports 80, 443, and 5000 available
- Domain name(s) pointing to your server (for production SSL)

### Installation

1. **Run the setup script**:

```bash
./setup.sh
```

2. **Edit the .env file** and set your email:

```bash
nano .env
```

3. **Start the stack**:

```bash
docker compose up -d
```

4. **Access the Web UI**:

- Local: http://localhost:5000
- Network: http://<server-ip>:5000

## Usage

### Deploying an App via Web UI

1. Open the web UI
2. Fill in the deployment form:
   - **App name**: Unique identifier (e.g., `my-blog`)
   - **Image**: Docker image (e.g., `nginx:alpine`, `ghost:latest`)
   - **Domain**: Your domain (e.g., `blog.example.com`)
   - **Email**: Your email for Let's Encrypt notifications
3. Click **Deploy**

The app will be:
- Started as a Docker container
- Connected to the nginx-proxy network
- Automatically routed via the domain name
- Issued an SSL certificate (if domain DNS is configured)

### Managing Apps

- **Stop**: Pause a running app
- **Start**: Resume a stopped app
- **Remove**: Delete an app container

### How It Works

1. **nginx-proxy** watches Docker events and automatically configures nginx for new containers with `VIRTUAL_HOST` environment variable
2. **letsencrypt-companion** detects containers with `LETSENCRYPT_HOST` and obtains SSL certificates
3. **Web UI** uses Docker SDK to create/manage containers with the proper environment variables
4. Apps are connected to the `proxy-tier` network for internal routing

Testing locally

For local testing without real DNS:

1. Add a test domain to `/etc/hosts`:
```bash
sudo sh -c 'echo "127.0.0.1 miniheroku.local example.local" >> /etc/hosts'
```

2. Access the web UI at `http://localhost` or `http://miniheroku.local`

3. Deploy the sample app using the UI:
   - Name: `sample`
   - Image: `nginx:alpine` (or build the sample_app first)
   - Domain: `example.local`
   - Email: `test@example.com`

4. Visit `http://example.local` in your browser (the nginx-proxy will route to your deployed container)

## Architecture

```
Internet/User
    ↓
nginx-proxy (ports 80/443)
    ↓
Docker Network (proxy-tier)
    ↓
┌─────────────┬──────────────┬──────────────┐
│   Web UI    │  Sample App  │  Your Apps   │
│  (Flask)    │   (Flask)    │  (Any image) │
└─────────────┴──────────────┴──────────────┘
```

### Components

- **nginx-proxy**: Reverse proxy that auto-configures based on container labels
- **letsencrypt-companion**: Automatically obtains and renews SSL certificates
- **webui**: Flask app for deployment management (port 5000)
- **sample_app**: Demo Flask app showing the deployment pattern

## Project Structure

```
Mini Heroku/
├── docker-compose.yml       # Main orchestration file
├── .env.example             # Environment template
├── setup.sh                 # Setup script
├── README.md                # This file
├── server/                  # Web UI application
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app.py               # Flask routes
│   ├── manager.py           # Docker SDK wrapper
│   ├── templates/
│   │   └── index.html
│   └── static/
│       └── style.css
├── sample_app/              # Example deployable app
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app.py
└── nginx/                   # Auto-created nginx configs
    ├── certs/               # SSL certificates
    ├── vhost.d/             # Virtual host configs
    └── html/                # ACME challenge files
```

## Production Considerations

### Security

⚠️ **This is a demo project**. For production use:

- Add authentication to the Web UI (e.g., OAuth, basic auth)
- Use firewall rules to restrict port 5000
- Set proper file permissions on Docker socket
- Use Docker secrets for sensitive environment variables
- Implement rate limiting and access controls

### DNS Configuration

For SSL certificates to work:

1. Point your domain's A record to your server's public IP
2. Ensure ports 80 and 443 are accessible from the internet
3. Wait for DNS propagation (can take up to 48 hours)

### Scaling

To handle more apps:

- Increase Docker resources (CPU, memory)
- Use persistent volumes for app data
- Implement log rotation for containers
- Monitor disk usage in `/var/lib/docker`

## Troubleshooting

### Container keeps restarting

```bash
docker logs <container-name>
```

### SSL certificate not issued

- Verify DNS points to your server
- Check letsencrypt logs: `docker logs nginx-letsencrypt`
- Ensure ports 80/443 are accessible
- Let's Encrypt has rate limits (5 per domain per week)

### App not routing correctly

- Verify container is on `proxy-tier` network: `docker network inspect mini-heroku_proxy-tier`
- Check nginx-proxy logs: `docker logs nginx-proxy`
- Ensure `VIRTUAL_HOST` is set correctly

## Development

### Running locally

```bash
# Start in development mode
docker compose up

# View logs
docker compose logs -f webui

# Restart a service
docker compose restart webui

# Stop everything
docker compose down
```

### Making changes

After editing code:

```bash
# Rebuild and restart
docker compose up -d --build webui
```

## Extending

Ideas for enhancement:

- **Git integration**: Deploy from GitHub repos
- **Build support**: Build images from Dockerfiles
- **Environment variables UI**: Set env vars per app
- **Resource limits**: CPU/memory constraints
- **Backup/restore**: Automated backups
- **Metrics**: Prometheus/Grafana monitoring
- **Webhooks**: CI/CD integration
- **Multi-server**: Swarm or Kubernetes support

## License

MIT License - feel free to use and modify for your projects.

## Credits

Built with:
- [jwilder/nginx-proxy](https://github.com/nginx-proxy/nginx-proxy)
- [jrcs/letsencrypt-nginx-proxy-companion](https://github.com/nginx-proxy/acme-companion)
- [Flask](https://flask.palletsprojects.com/)
- [Docker SDK for Python](https://docker-py.readthedocs.io/)

---

**Note**: This project is designed for learning and demonstration. Review and enhance security measures before using in production.
