"""
Git-based deployment system
Clone repos from GitHub/GitLab and deploy automatically
"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class GitDeployer:
    """Handle git-based deployments"""
    
    def __init__(self, workspace_dir="/tmp/miniheroku-builds", max_repo_size_mb=500):
        self.workspace_dir = workspace_dir
        self.max_repo_size_mb = max_repo_size_mb  # Maximum repo size limit
        os.makedirs(workspace_dir, exist_ok=True)
    
    def clone_repo(self, git_url, branch="main"):
        """
        Clone a git repository
        Returns: path to cloned repo or None on error
        """
        try:
            # Create unique directory for this clone
            repo_name = git_url.rstrip('/').split('/')[-1].replace('.git', '')
            clone_path = os.path.join(self.workspace_dir, repo_name)
            
            # Remove existing directory if present
            if os.path.exists(clone_path):
                shutil.rmtree(clone_path)
            
            # Clone the repository
            print(f"Cloning {git_url} (branch: {branch})...")
            
            # Try main branch first, fallback to master
            cmd = ['git', 'clone', '--depth', '1', '--single-branch']
            if branch:
                cmd.extend(['-b', branch])
            cmd.extend([git_url, clone_path])
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                # If branch not found and we tried 'main', try 'master'
                if branch == 'main' and 'not found' in result.stderr.lower():
                    print("Branch 'main' not found, trying 'master'...")
                    return self.clone_repo(git_url, branch='master')
                
                print(f"Git clone failed: {result.stderr}")
                return None
            
            # Check repository size
            repo_size_mb = sum(f.stat().st_size for f in Path(clone_path).rglob('*') if f.is_file()) / (1024 * 1024)
            if repo_size_mb > self.max_repo_size_mb:
                print(f"Repository size ({repo_size_mb:.1f}MB) exceeds limit ({self.max_repo_size_mb}MB)")
                shutil.rmtree(clone_path)
                return None
            
            print(f"Successfully cloned to {clone_path} (size: {repo_size_mb:.1f}MB)")
            return clone_path
            
        except subprocess.TimeoutExpired:
            print("Git clone timed out after 5 minutes")
            return None
        except Exception as e:
            print(f"Error cloning repository: {str(e)}")
            return None
    
    def validate_git_url(self, git_url):
        """
        Validate if the URL is a valid git repository
        Supports GitHub, GitLab, Bitbucket, and generic git URLs
        """
        if not git_url:
            return False, "Git URL is required"
        
        # Check for common git hosting patterns
        valid_patterns = [
            'github.com',
            'gitlab.com',
            'bitbucket.org',
            '.git',
        ]
        
        # Check if it's HTTPS or git protocol
        if not (git_url.startswith('https://') or 
                git_url.startswith('git@') or 
                git_url.startswith('git://')):
            return False, "URL must start with https://, git@, or git://"
        
        # Check if it matches common patterns
        if not any(pattern in git_url for pattern in valid_patterns):
            return False, "URL doesn't appear to be from a known git hosting service"
        
        return True, "Valid"
    
    def extract_repo_name(self, git_url):
        """
        Extract repository name from git URL
        E.g., https://github.com/user/myapp.git -> myapp
        """
        # Remove .git suffix if present
        url = git_url.rstrip('/').replace('.git', '')
        
        # Get last part of URL
        parts = url.split('/')
        return parts[-1] if parts else 'app'
    
    def cleanup(self, repo_path):
        """Remove cloned repository"""
        try:
            if repo_path and os.path.exists(repo_path):
                shutil.rmtree(repo_path)
                print(f"Cleaned up {repo_path}")
        except Exception as e:
            print(f"Error cleaning up {repo_path}: {str(e)}")
    
    def get_git_info(self, repo_path):
        """
        Get git information from cloned repo
        Returns: dict with commit hash, author, message, date
        """
        try:
            # Get latest commit info
            result = subprocess.run(
                ['git', '-C', repo_path, 'log', '-1', '--format=%H|%an|%s|%ai'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                parts = result.stdout.strip().split('|')
                if len(parts) == 4:
                    return {
                        'commit_hash': parts[0][:8],  # Short hash
                        'author': parts[1],
                        'message': parts[2],
                        'date': parts[3],
                    }
            
            return None
        except Exception as e:
            print(f"Error getting git info: {str(e)}")
            return None
