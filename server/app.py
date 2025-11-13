from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from manager import Manager
from health_monitor import get_monitor
from git_deployer import GitDeployer
from buildpacks import detect_buildpack, generate_dockerfile
from database_manager import DatabaseManager
from datetime import datetime
import os
import shutil
import secrets
import re
import json

app = Flask(__name__)
app.secret_key = os.environ.get("WEBUI_SECRET") or secrets.token_hex(32)

# Disable caching for static files
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

manager = Manager()
health_monitor = get_monitor()
git_deployer = GitDeployer()
db_manager = DatabaseManager()

# Start health monitor on app startup
health_monitor.start()

# In-memory storage for notifications and settings
notifications = []
settings = {
    'auto_deploy': True,
    'email_alerts': True,
    'slack_notifications': False,
    'log_retention_days': 7,
    'max_apps': 10
}


@app.route('/')
def index():
    apps = manager.list_apps()
    unread_count = len([n for n in notifications if not n.get('read', False)])
    return render_template('index.html', apps=apps, unread_count=unread_count)


@app.route('/deploy', methods=['POST'])
def deploy():
    """Deploy application - supports Docker image or Git URL"""
    name = request.form.get('name')
    source = request.form.get('image')  # Can be Docker image or git URL
    domain = request.form.get('domain')
    email = request.form.get('email')
    branch = request.form.get('branch', 'main')
    
    # Parse config vars
    config_vars_str = request.form.get('config_vars', '')
    config_vars = {}
    if config_vars_str:
        for line in config_vars_str.strip().split('\n'):
            if '=' in line:
                key, value = line.split('=', 1)
                config_vars[key.strip()] = value.strip()
    
    if not (name and source and domain and email):
        flash('name, source, domain and email required', 'error')
        return redirect(url_for('index'))
    
    # Validate app name (lowercase alphanumeric and hyphens only)
    if not re.match(r'^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$', name):
        flash('App name must be lowercase alphanumeric with hyphens, 1-63 characters', 'error')
        return redirect(url_for('index'))
    
    # Validate domain format
    domain_pattern = r'^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$'
    if not re.match(domain_pattern, domain.lower()):
        flash('Invalid domain format', 'error')
        return redirect(url_for('index'))
    
    try:
        # Check if source is a git URL
        if source.startswith('http') or source.startswith('git@'):
            flash(f'Cloning repository...', 'info')
            
            # Validate and clone
            is_valid, msg = git_deployer.validate_git_url(source)
            if not is_valid:
                flash(f'Invalid git URL: {msg}', 'error')
                return redirect(url_for('index'))
            
            repo_path = git_deployer.clone_repo(source, branch)
            if not repo_path:
                flash('Failed to clone repository', 'error')
                return redirect(url_for('index'))
            
            try:
                # Detect buildpack
                buildpack, buildpack_name = detect_buildpack(repo_path)
                if not buildpack:
                    flash('Could not detect application type. Add Dockerfile or use supported language.', 'error')
                    git_deployer.cleanup(repo_path)
                    return redirect(url_for('index'))
                
                flash(f'Detected {buildpack_name} application', 'info')
                
                # Generate Dockerfile
                dockerfile_content = buildpack.get_dockerfile()
                dockerfile_path = os.path.join(repo_path, 'Dockerfile')
                with open(dockerfile_path, 'w') as f:
                    f.write(dockerfile_content)
                
                flash(f'Building application...', 'info')
                
                # Build image
                image_tag = manager.build_from_source(name, repo_path, buildpack_name)
                
                # Deploy
                container = manager.deploy_app(
                    name=name, 
                    image=image_tag, 
                    domain=domain, 
                    email=email,
                    config_vars=config_vars,
                    port=8080,  # Heroku-style port
                    buildpack=buildpack_name
                )
                
                flash(f'Deployed {name} ({buildpack_name}) as container {container.id[:12]}', 'success')
                add_notification(
                    '✅ Deployment Successful',
                    f'Application "{name}" ({buildpack_name}) deployed successfully',
                    'success'
                )
                
            finally:
                # Cleanup cloned repo
                git_deployer.cleanup(repo_path)
        
        else:
            # Deploy from Docker image - validate it exists first
            import docker
            docker_client = docker.from_env()
            
            try:
                # Try to pull the image if not present locally
                flash(f'Pulling Docker image {source}...', 'info')
                docker_client.images.pull(source)
            except docker.errors.ImageNotFound:
                flash(f'Docker image {source} not found', 'error')
                return redirect(url_for('index'))
            except docker.errors.APIError as e:
                flash(f'Failed to pull image: {str(e)}', 'error')
                return redirect(url_for('index'))
            
            container = manager.deploy_app(
                name=name, 
                image=source, 
                domain=domain, 
                email=email,
                config_vars=config_vars,
                port=80
            )
            flash(f'Deployed {name} as container {container.id[:12]}', 'success')
            add_notification(
                '✅ Deployment Successful',
                f'Docker container "{name}" deployed successfully',
                'success'
            )
    
    except Exception as e:
        flash(str(e), 'error')
        add_notification('❌ Deployment Failed', str(e), 'error')
    
    return redirect(url_for('index'))


@app.route('/action/<cmd>/<name>', methods=['POST'])
def action(cmd, name):
    try:
        if cmd == 'stop':
            manager.stop_app(name)
        elif cmd == 'start':
            manager.start_app(name)
        elif cmd == 'remove':
            manager.remove_app(name)
        else:
            return jsonify({'error': 'unknown command'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    return jsonify({'ok': True})


@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


@app.route('/health/stats')
def health_stats():
    """Get detailed health statistics"""
    stats = health_monitor.get_stats()
    return jsonify(stats)


@app.route('/health/monitor/start', methods=['POST'])
def start_monitor():
    """Manually start health monitor"""
    health_monitor.start()
    return jsonify({'status': 'started'})


@app.route('/health/monitor/stop', methods=['POST'])
def stop_monitor():
    """Manually stop health monitor"""
    health_monitor.stop()
    return jsonify({'status': 'stopped'})


@app.route('/logs/<name>')
def logs(name):
    """Get application logs (Heroku-style)"""
    tail = request.args.get('tail', 100, type=int)
    try:
        logs = manager.get_logs(name, tail=tail)
        return jsonify({'logs': logs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/config/<name>', methods=['GET', 'POST', 'DELETE'])
def config_vars(name):
    """Manage configuration variables (Heroku-style config vars)"""
    try:
        if request.method == 'GET':
            # Get all config vars
            vars = manager.get_config_vars(name)
            return jsonify(vars)
        
        elif request.method == 'POST':
            # Set config var
            data = request.get_json()
            key = data.get('key')
            value = data.get('value')
            if not key:
                return jsonify({'error': 'key required'}), 400
            manager.set_config_var(name, key, value)
            return jsonify({'success': True, 'message': f'{key} set (restart required)'})
        
        elif request.method == 'DELETE':
            # Unset config var
            data = request.get_json()
            key = data.get('key')
            if not key:
                return jsonify({'error': 'key required'}), 400
            manager.unset_config_var(name, key)
            return jsonify({'success': True, 'message': f'{key} unset'})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/scale/<name>', methods=['POST'])
def scale(name):
    """Scale application instances"""
    try:
        data = request.get_json()
        instances = data.get('instances', 1)
        manager.scale_app(name, instances)
        return jsonify({'success': True, 'instances': instances})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/addons/<app_name>', methods=['GET'])
def list_app_addons(app_name):
    """List add-ons for an application"""
    try:
        addons = db_manager.list_addons(app_name)
        return jsonify(addons)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/addons/<app_name>/create', methods=['POST'])
def create_addon(app_name):
    """Create a database add-on (Heroku-style)"""
    try:
        data = request.get_json() if request.is_json else request.form
        addon_type = data.get('type')  # postgres, mysql, redis, mongodb
        
        if not addon_type:
            return jsonify({'error': 'addon type required'}), 400
        
        if addon_type == 'postgres':
            result = db_manager.create_postgres(app_name)
        elif addon_type == 'mysql':
            result = db_manager.create_mysql(app_name)
        elif addon_type == 'redis':
            result = db_manager.create_redis(app_name)
        elif addon_type == 'mongodb':
            result = db_manager.create_mongodb(app_name)
        else:
            return jsonify({'error': f'Unknown addon type: {addon_type}'}), 400
        
        if 'error' in result:
            return jsonify(result), 400
        
        # Auto-set config var with connection URL
        if 'database_url' in result:
            manager.set_config_var(app_name, 'DATABASE_URL', result['database_url'])
        elif 'redis_url' in result:
            manager.set_config_var(app_name, 'REDIS_URL', result['redis_url'])
        elif 'mongodb_url' in result:
            manager.set_config_var(app_name, 'MONGODB_URL', result['mongodb_url'])
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/addons/<app_name>/<addon_name>', methods=['DELETE'])
def remove_addon(app_name, addon_name):
    """Remove a database add-on"""
    try:
        success = db_manager.remove_addon(addon_name)
        if success:
            return jsonify({'success': True, 'message': f'Removed {addon_name}'})
        else:
            return jsonify({'error': 'Failed to remove addon'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/addons', methods=['GET'])
def list_all_addons():
    """List all database add-ons"""
    try:
        addons = db_manager.list_addons()
        return jsonify(addons)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/notifications', methods=['GET'])
def get_notifications():
    """Get all notifications"""
    return jsonify(notifications)


@app.route('/notifications/mark-read/<int:notification_id>', methods=['POST'])
def mark_notification_read(notification_id):
    """Mark a notification as read"""
    if 0 <= notification_id < len(notifications):
        notifications[notification_id]['read'] = True
        return jsonify({'success': True})
    return jsonify({'error': 'Notification not found'}), 404


@app.route('/notifications/clear', methods=['POST'])
def clear_notifications():
    """Clear all notifications"""
    notifications.clear()
    return jsonify({'success': True})


@app.route('/settings', methods=['GET'])
def get_settings():
    """Get application settings"""
    return jsonify(settings)


@app.route('/settings', methods=['POST'])
def update_settings():
    """Update application settings"""
    try:
        data = request.get_json()
        settings.update(data)
        add_notification('⚙️ Settings Updated', 'Your settings have been saved successfully', 'success')
        return jsonify({'success': True, 'settings': settings})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


def add_notification(title, message, type='info'):
    """Helper function to add notifications"""
    notifications.insert(0, {
        'id': len(notifications),
        'title': title,
        'message': message,
        'type': type,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'read': False
    })
    # Keep only last 50 notifications
    if len(notifications) > 50:
        notifications.pop()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
