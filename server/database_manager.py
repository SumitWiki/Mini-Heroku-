"""
Database Add-on System
Provision PostgreSQL, MySQL, Redis, MongoDB for applications
Similar to Heroku Add-ons
"""
import docker
import secrets
import string
from typing import Dict, Optional


class DatabaseManager:
    """Manage database add-ons for applications"""
    
    def __init__(self):
        self.client = docker.from_env()
        self.network = 'mini-heroku_proxy-tier'
    
    def generate_password(self, length=32):
        """Generate secure random password"""
        alphabet = string.ascii_letters + string.digits
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    def create_postgres(self, app_name: str) -> Dict[str, str]:
        """
        Create PostgreSQL database container
        Returns connection info
        """
        db_name = f"{app_name}-postgres"
        db_user = app_name.replace('-', '_')
        db_password = self.generate_password()
        db_database = app_name.replace('-', '_')
        
        try:
            # Check if already exists
            try:
                existing = self.client.containers.get(db_name)
                return {
                    'error': f'PostgreSQL database already exists for {app_name}'
                }
            except docker.errors.NotFound:
                pass
            
            # Create PostgreSQL container
            container = self.client.containers.run(
                'postgres:15-alpine',
                name=db_name,
                detach=True,
                environment={
                    'POSTGRES_USER': db_user,
                    'POSTGRES_PASSWORD': db_password,
                    'POSTGRES_DB': db_database,
                },
                volumes={
                    f'{db_name}-data': {'bind': '/var/lib/postgresql/data', 'mode': 'rw'}
                },
                network=self.network,
                restart_policy={'Name': 'always'},
                labels={
                    'miniheroku.addon': 'postgres',
                    'miniheroku.app': app_name,
                }
            )
            
            # Generate connection URL
            database_url = f"postgresql://{db_user}:{db_password}@{db_name}:5432/{db_database}"
            
            return {
                'type': 'postgres',
                'container_name': db_name,
                'container_id': container.id[:12],
                'database_url': database_url,
                'user': db_user,
                'password': db_password,
                'database': db_database,
                'host': db_name,
                'port': 5432,
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def create_mysql(self, app_name: str) -> Dict[str, str]:
        """Create MySQL database container"""
        db_name = f"{app_name}-mysql"
        db_user = app_name.replace('-', '_')
        db_password = self.generate_password()
        db_database = app_name.replace('-', '_')
        root_password = self.generate_password()
        
        try:
            try:
                existing = self.client.containers.get(db_name)
                return {'error': f'MySQL database already exists for {app_name}'}
            except docker.errors.NotFound:
                pass
            
            container = self.client.containers.run(
                'mysql:8.0',
                name=db_name,
                detach=True,
                environment={
                    'MYSQL_ROOT_PASSWORD': root_password,
                    'MYSQL_USER': db_user,
                    'MYSQL_PASSWORD': db_password,
                    'MYSQL_DATABASE': db_database,
                },
                volumes={
                    f'{db_name}-data': {'bind': '/var/lib/mysql', 'mode': 'rw'}
                },
                network=self.network,
                restart_policy={'Name': 'always'},
                labels={
                    'miniheroku.addon': 'mysql',
                    'miniheroku.app': app_name,
                }
            )
            
            database_url = f"mysql://{db_user}:{db_password}@{db_name}:3306/{db_database}"
            
            return {
                'type': 'mysql',
                'container_name': db_name,
                'container_id': container.id[:12],
                'database_url': database_url,
                'user': db_user,
                'password': db_password,
                'database': db_database,
                'host': db_name,
                'port': 3306,
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def create_redis(self, app_name: str) -> Dict[str, str]:
        """Create Redis cache container"""
        db_name = f"{app_name}-redis"
        db_password = self.generate_password()
        
        try:
            try:
                existing = self.client.containers.get(db_name)
                return {'error': f'Redis already exists for {app_name}'}
            except docker.errors.NotFound:
                pass
            
            container = self.client.containers.run(
                'redis:7-alpine',
                name=db_name,
                detach=True,
                command=f'redis-server --requirepass {db_password}',
                volumes={
                    f'{db_name}-data': {'bind': '/data', 'mode': 'rw'}
                },
                network=self.network,
                restart_policy={'Name': 'always'},
                labels={
                    'miniheroku.addon': 'redis',
                    'miniheroku.app': app_name,
                }
            )
            
            redis_url = f"redis://:{db_password}@{db_name}:6379/0"
            
            return {
                'type': 'redis',
                'container_name': db_name,
                'container_id': container.id[:12],
                'redis_url': redis_url,
                'password': db_password,
                'host': db_name,
                'port': 6379,
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def create_mongodb(self, app_name: str) -> Dict[str, str]:
        """Create MongoDB database container"""
        db_name = f"{app_name}-mongodb"
        db_user = app_name.replace('-', '_')
        db_password = self.generate_password()
        db_database = app_name.replace('-', '_')
        
        try:
            try:
                existing = self.client.containers.get(db_name)
                return {'error': f'MongoDB already exists for {app_name}'}
            except docker.errors.NotFound:
                pass
            
            container = self.client.containers.run(
                'mongo:7',
                name=db_name,
                detach=True,
                environment={
                    'MONGO_INITDB_ROOT_USERNAME': db_user,
                    'MONGO_INITDB_ROOT_PASSWORD': db_password,
                    'MONGO_INITDB_DATABASE': db_database,
                },
                volumes={
                    f'{db_name}-data': {'bind': '/data/db', 'mode': 'rw'}
                },
                network=self.network,
                restart_policy={'Name': 'always'},
                labels={
                    'miniheroku.addon': 'mongodb',
                    'miniheroku.app': app_name,
                }
            )
            
            mongodb_url = f"mongodb://{db_user}:{db_password}@{db_name}:27017/{db_database}?authSource=admin"
            
            return {
                'type': 'mongodb',
                'container_name': db_name,
                'container_id': container.id[:12],
                'mongodb_url': mongodb_url,
                'user': db_user,
                'password': db_password,
                'database': db_database,
                'host': db_name,
                'port': 27017,
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def list_addons(self, app_name: Optional[str] = None) -> list:
        """List all database add-ons, optionally filtered by app"""
        filters = {'label': 'miniheroku.addon'}
        if app_name:
            filters['label'] = [f'miniheroku.app={app_name}', 'miniheroku.addon']
        
        containers = self.client.containers.list(all=True, filters=filters)
        
        addons = []
        for c in containers:
            addon_type = c.labels.get('miniheroku.addon', 'unknown')
            app = c.labels.get('miniheroku.app', 'unknown')
            
            addons.append({
                'app': app,
                'type': addon_type,
                'name': c.name,
                'container_id': c.id[:12],
                'status': c.status,
            })
        
        return addons
    
    def remove_addon(self, container_name: str) -> bool:
        """Remove a database add-on"""
        try:
            container = self.client.containers.get(container_name)
            container.remove(force=True, v=True)  # v=True removes volumes
            return True
        except Exception as e:
            print(f"Error removing addon: {str(e)}")
            return False
    
    def get_addon_info(self, app_name: str, addon_type: str) -> Optional[Dict]:
        """Get connection info for an existing addon"""
        container_name = f"{app_name}-{addon_type}"
        
        try:
            container = self.client.containers.get(container_name)
            env_vars = {}
            for env in container.attrs.get('Config', {}).get('Env', []):
                if '=' in env:
                    key, val = env.split('=', 1)
                    env_vars[key] = val
            
            if addon_type == 'postgres':
                user = env_vars.get('POSTGRES_USER', '')
                password = env_vars.get('POSTGRES_PASSWORD', '')
                database = env_vars.get('POSTGRES_DB', '')
                return {
                    'type': 'postgres',
                    'database_url': f"postgresql://{user}:{password}@{container_name}:5432/{database}",
                    'host': container_name,
                    'port': 5432,
                }
            elif addon_type == 'redis':
                # Redis password is in command, harder to extract
                return {
                    'type': 'redis',
                    'host': container_name,
                    'port': 6379,
                }
            
            return None
            
        except docker.errors.NotFound:
            return None
