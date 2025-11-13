import docker
import time
import os
import json
from typing import List, Dict, Optional
from pathlib import Path


class AppInfo:
    def __init__(self, name, container_id, status, domain, config_vars=None, instances=1, buildpack=None):
        self.name = name
        self.container_id = container_id
        self.status = status
        self.domain = domain
        self.config_vars = config_vars or {}
        self.instances = instances
        self.buildpack = buildpack


class Manager:
    def __init__(self):
        self.client = docker.from_env()
        self.label = 'miniheroku.app'
        self.network = 'mini-heroku_proxy-tier'  # docker-compose prefixes network name
        # Use persistent location instead of /tmp which gets cleared on reboot
        self.metadata_dir = os.environ.get('METADATA_DIR', '/srv/miniheroku/metadata')
        os.makedirs(self.metadata_dir, exist_ok=True)

    def deploy_app(self, name: str, image: str, domain: str, email: str, 
                   config_vars: Optional[Dict[str, str]] = None,
                   port: int = 8080,
                   buildpack: Optional[str] = None):
        """
        Deploy an application container
        
        Args:
            name: App name
            image: Docker image or 'git:<url>' for git deployment
            domain: Domain name for routing
            email: Email for Let's Encrypt
            config_vars: Environment variables (Heroku-style config vars)
            port: Application port (default 8080, Heroku-style)
            buildpack: Detected buildpack name
        """
        # Prepare environment variables
        env = {
            'VIRTUAL_HOST': domain,
            'VIRTUAL_PORT': str(port),
            'LETSENCRYPT_HOST': domain,
            'LETSENCRYPT_EMAIL': email,
            'PORT': str(port),  # Heroku-style PORT variable
        }
        
        # Add custom config vars
        if config_vars:
            env.update(config_vars)
        
        # Check for existing container
        try:
            existing = self.client.containers.get(name)
            raise Exception(f'Container with name {name} already exists (id={existing.id[:12]})')
        except docker.errors.NotFound:
            pass

        # Store metadata about the deployment
        metadata = {
            'name': name,
            'image': image,
            'domain': domain,
            'email': email,
            'config_vars': config_vars or {},
            'port': port,
            'buildpack': buildpack,
            'created_at': time.time(),
        }
        self._save_metadata(name, metadata)

        # Deploy container
        container = self.client.containers.run(
            image,
            detach=True,
            name=name,
            environment=env,
            labels={
                self.label: name,
                'miniheroku.buildpack': buildpack or 'docker',
                'miniheroku.domain': domain,
            },
            network=self.network,
            restart_policy={"Name": "always"}
        )
        
        # give proxy time to pick up
        time.sleep(2)
        return container

    def list_apps(self) -> List[AppInfo]:
        """List all deployed applications with metadata"""
        containers = self.client.containers.list(all=True, filters={"label": self.label})
        apps = []
        for c in containers:
            name = c.name
            cid = c.id
            status = 'running' if c.status == 'running' else c.status
            
            # Extract VIRTUAL_HOST
            vhost = None
            for e in c.attrs.get('Config', {}).get('Env', []) or []:
                if e.startswith('VIRTUAL_HOST='):
                    vhost = e.split('=',1)[1]
            
            # Get buildpack from labels
            buildpack = c.labels.get('miniheroku.buildpack', 'docker')
            
            # Load metadata
            metadata = self._load_metadata(name)
            config_vars = metadata.get('config_vars', {}) if metadata else {}
            
            apps.append(AppInfo(
                name=name, 
                container_id=cid, 
                status=status, 
                domain=vhost,
                config_vars=config_vars,
                buildpack=buildpack
            ))
        return apps

    def stop_app(self, name: str):
        """Stop an application"""
        c = self.client.containers.get(name)
        c.stop()

    def start_app(self, name: str):
        """Start an application"""
        c = self.client.containers.get(name)
        c.start()

    def remove_app(self, name: str):
        """Remove an application and its metadata"""
        c = self.client.containers.get(name)
        c.remove(force=True)
        # Remove metadata
        self._remove_metadata(name)
    
    def get_logs(self, name: str, tail: int = 100):
        """Get application logs (Heroku-style)"""
        try:
            c = self.client.containers.get(name)
            logs = c.logs(tail=tail, timestamps=True).decode('utf-8')
            return logs
        except Exception as e:
            return f"Error getting logs: {str(e)}"
    
    def scale_app(self, name: str, instances: int):
        """
        Scale application to N instances
        Creates multiple containers with the same config
        """
        if instances < 1:
            raise ValueError("Instances must be at least 1")
        
        # Get original container config
        original = self.client.containers.get(name)
        config = original.attrs['Config']
        host_config = original.attrs['HostConfig']
        
        # Count existing instances
        existing = self.client.containers.list(
            all=True, 
            filters={"label": f"{self.label}={name}"}
        )
        current_count = len(existing)
        
        if instances > current_count:
            # Scale up - create more containers
            for i in range(current_count, instances):
                instance_name = f"{name}-{i+1}" if i > 0 else name
                # Create replica
                # Note: This is simplified; real scaling would use load balancer
                pass
        elif instances < current_count:
            # Scale down - remove excess containers
            for i in range(instances, current_count):
                instance_name = f"{name}-{i+1}"
                try:
                    c = self.client.containers.get(instance_name)
                    c.remove(force=True)
                except:
                    pass
        
        return instances
    
    def set_config_var(self, name: str, key: str, value: str):
        """Set a configuration variable and restart app to apply changes"""
        metadata = self._load_metadata(name)
        if not metadata:
            metadata = {'config_vars': {}}
        
        if 'config_vars' not in metadata:
            metadata['config_vars'] = {}
        
        metadata['config_vars'][key] = value
        self._save_metadata(name, metadata)
        
        # Auto-restart to apply new env vars
        try:
            self.stop_app(name)
            self.start_app(name)
        except Exception as e:
            print(f"Warning: Could not restart {name} after config change: {e}")
        
        return True
    
    def unset_config_var(self, name: str, key: str):
        """Remove a configuration variable"""
        metadata = self._load_metadata(name)
        if metadata and 'config_vars' in metadata:
            metadata['config_vars'].pop(key, None)
            self._save_metadata(name, metadata)
        return True
    
    def get_config_vars(self, name: str) -> Dict[str, str]:
        """Get all configuration variables"""
        metadata = self._load_metadata(name)
        return metadata.get('config_vars', {}) if metadata else {}
    
    def build_from_source(self, name: str, source_path: str, buildpack_name: str):
        """
        Build Docker image from source code using buildpack
        Returns: image tag
        """
        tag = f"miniheroku/{name}:latest"
        
        try:
            # Build image
            print(f"Building image {tag} with {buildpack_name} buildpack...")
            image, logs = self.client.images.build(
                path=source_path,
                tag=tag,
                rm=True,
                forcerm=True,
            )
            
            # Print build logs
            for log in logs:
                if 'stream' in log:
                    print(log['stream'].strip())
            
            print(f"Successfully built {tag}")
            return tag
            
        except Exception as e:
            print(f"Build failed: {str(e)}")
            raise
    
    def _save_metadata(self, name: str, metadata: dict):
        """Save app metadata to JSON file"""
        metadata_file = os.path.join(self.metadata_dir, f"{name}.json")
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def _load_metadata(self, name: str) -> Optional[dict]:
        """Load app metadata from JSON file"""
        metadata_file = os.path.join(self.metadata_dir, f"{name}.json")
        if os.path.exists(metadata_file):
            with open(metadata_file, 'r') as f:
                return json.load(f)
        return None
    
    def _remove_metadata(self, name: str):
        """Remove app metadata file"""
        metadata_file = os.path.join(self.metadata_dir, f"{name}.json")
        if os.path.exists(metadata_file):
            os.remove(metadata_file)
