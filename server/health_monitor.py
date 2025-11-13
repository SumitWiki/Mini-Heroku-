import docker
import time
import logging
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import threading
import os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('HealthMonitor')


class HealthMonitor:
    def __init__(self):
        self.client = docker.from_env()
        self.label = 'miniheroku.app'
        self.check_interval = 60  # Check every minute
        self.alert_email = os.getenv('ALERT_EMAIL', None)
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_user = os.getenv('SMTP_USER', None)
        self.smtp_pass = os.getenv('SMTP_PASS', None)
        self.running = False
        self.monitor_thread = None
        
    def send_alert(self, subject, message):
        """Send email alert"""
        if not all([self.alert_email, self.smtp_user, self.smtp_pass]):
            logger.warning(f"Alert: {subject} - {message} (Email not configured)")
            return
            
        try:
            msg = MIMEText(message)
            msg['Subject'] = f'[Mini Heroku Alert] {subject}'
            msg['From'] = self.smtp_user
            msg['To'] = self.alert_email
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_pass)
                server.send_message(msg)
                
            logger.info(f"Alert sent: {subject}")
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
    
    def check_container_health(self, container):
        """Check if container is healthy"""
        try:
            container.reload()
            status = container.status
            
            # Check if container has health check
            health = container.attrs.get('State', {}).get('Health', {})
            if health:
                health_status = health.get('Status', 'none')
                return status == 'running' and health_status in ['healthy', 'none']
            
            # If no health check, just verify it's running
            return status == 'running'
        except Exception as e:
            logger.error(f"Error checking container {container.name}: {e}")
            return False
    
    def restart_container(self, container):
        """Restart crashed container"""
        try:
            logger.info(f"Attempting to restart container: {container.name}")
            container.restart()
            time.sleep(3)  # Wait for container to start
            
            container.reload()
            if container.status == 'running':
                logger.info(f"✅ Successfully restarted: {container.name}")
                self.send_alert(
                    f"App Restarted: {container.name}",
                    f"Container {container.name} was automatically restarted at {datetime.now()}\n\n"
                    f"Status: {container.status}\n"
                    f"Container ID: {container.short_id}"
                )
                return True
            else:
                logger.error(f"❌ Failed to restart: {container.name}")
                return False
        except Exception as e:
            logger.error(f"Error restarting container {container.name}: {e}")
            self.send_alert(
                f"Restart Failed: {container.name}",
                f"Failed to restart {container.name}\nError: {str(e)}"
            )
            return False
    
    def monitor_apps(self):
        """Main monitoring loop"""
        logger.info("Health monitor started - checking every minute")
        
        while self.running:
            try:
                # Get all managed containers
                containers = self.client.containers.list(
                    all=True, 
                    filters={"label": self.label}
                )
                
                for container in containers:
                    name = container.name
                    status = container.status
                    
                    # Log status
                    logger.debug(f"Checking {name}: {status}")
                    
                    # Handle crashed/exited containers
                    if status in ['exited', 'dead', 'paused']:
                        logger.warning(f"⚠️  Container {name} is {status}")
                        self.send_alert(
                            f"App Down: {name}",
                            f"Container {name} is {status}\n"
                            f"Time: {datetime.now()}\n"
                            f"Attempting auto-restart..."
                        )
                        self.restart_container(container)
                    
                    # Handle unhealthy containers
                    elif status == 'running':
                        if not self.check_container_health(container):
                            logger.warning(f"⚠️  Container {name} is unhealthy")
                            self.send_alert(
                                f"App Unhealthy: {name}",
                                f"Container {name} failed health check\n"
                                f"Time: {datetime.now()}\n"
                                f"Attempting restart..."
                            )
                            self.restart_container(container)
                
                # Wait for next check
                time.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(10)  # Short wait before retry
    
    def start(self):
        """Start monitoring in background thread"""
        if self.running:
            logger.warning("Monitor already running")
            return
            
        self.running = True
        self.monitor_thread = threading.Thread(target=self.monitor_apps, daemon=True)
        self.monitor_thread.start()
        logger.info("Health monitor started in background")
    
    def stop(self):
        """Stop monitoring"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("Health monitor stopped")
    
    def get_stats(self):
        """Get current status of all apps"""
        try:
            containers = self.client.containers.list(
                all=True,
                filters={"label": self.label}
            )
            
            stats = {
                'total': len(containers),
                'running': 0,
                'stopped': 0,
                'unhealthy': 0,
                'apps': []
            }
            
            for c in containers:
                c.reload()
                status = c.status
                
                if status == 'running':
                    stats['running'] += 1
                else:
                    stats['stopped'] += 1
                
                # Check health
                healthy = self.check_container_health(c)
                if not healthy and status == 'running':
                    stats['unhealthy'] += 1
                
                stats['apps'].append({
                    'name': c.name,
                    'status': status,
                    'healthy': healthy,
                    'id': c.short_id,
                    'created': c.attrs.get('Created', 'unknown')
                })
            
            return stats
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {'error': str(e)}


# Global monitor instance
monitor = None

def get_monitor():
    global monitor
    if monitor is None:
        monitor = HealthMonitor()
    return monitor
