"""
Buildpack system for automatic language detection and building
Similar to Heroku's buildpack system
"""
import os
import json

class Buildpack:
    """Base class for buildpacks"""
    
    def __init__(self, app_path):
        self.app_path = app_path
    
    def detect(self):
        """Return True if this buildpack can handle the app"""
        raise NotImplementedError
    
    def get_name(self):
        """Return buildpack name"""
        raise NotImplementedError
    
    def get_dockerfile(self):
        """Generate Dockerfile for this buildpack"""
        raise NotImplementedError
    
    def get_start_command(self):
        """Get the command to start the app"""
        raise NotImplementedError


class PythonBuildpack(Buildpack):
    """Python buildpack - detects requirements.txt or Pipfile"""
    
    def detect(self):
        return (os.path.exists(os.path.join(self.app_path, 'requirements.txt')) or
                os.path.exists(os.path.join(self.app_path, 'Pipfile')) or
                os.path.exists(os.path.join(self.app_path, 'setup.py')))
    
    def get_name(self):
        return "Python"
    
    def get_dockerfile(self):
        # Check for runtime.txt to specify Python version
        python_version = "3.11"
        runtime_file = os.path.join(self.app_path, 'runtime.txt')
        if os.path.exists(runtime_file):
            with open(runtime_file, 'r') as f:
                runtime = f.read().strip()
                if runtime.startswith('python-'):
                    python_version = runtime.replace('python-', '')
        
        return f"""FROM python:{python_version}-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt* Pipfile* setup.py* ./
RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi
RUN if [ -f Pipfile ]; then pip install pipenv && pipenv install --system --deploy; fi
RUN if [ -f setup.py ]; then pip install -e .; fi

# Copy application code
COPY . .

# Set port
ENV PORT=8080
EXPOSE 8080

# Start command (will be overridden by Procfile if exists)
CMD {self.get_start_command()}
"""
    
    def get_start_command(self):
        # Check for Procfile
        procfile = os.path.join(self.app_path, 'Procfile')
        if os.path.exists(procfile):
            with open(procfile, 'r') as f:
                for line in f:
                    if line.startswith('web:'):
                        return json.dumps(line.split(':', 1)[1].strip().split())
        
        # Default Python start commands
        if os.path.exists(os.path.join(self.app_path, 'app.py')):
            return '["gunicorn", "app:app", "--bind", "0.0.0.0:8080"]'
        elif os.path.exists(os.path.join(self.app_path, 'wsgi.py')):
            return '["gunicorn", "wsgi:application", "--bind", "0.0.0.0:8080"]'
        elif os.path.exists(os.path.join(self.app_path, 'main.py')):
            return '["python", "main.py"]'
        else:
            return '["python", "-m", "flask", "run", "--host=0.0.0.0", "--port=8080"]'


class NodeBuildpack(Buildpack):
    """Node.js buildpack - detects package.json"""
    
    def detect(self):
        return os.path.exists(os.path.join(self.app_path, 'package.json'))
    
    def get_name(self):
        return "Node.js"
    
    def get_dockerfile(self):
        # Check for node version in package.json
        node_version = "18"
        package_json = os.path.join(self.app_path, 'package.json')
        if os.path.exists(package_json):
            with open(package_json, 'r') as f:
                try:
                    data = json.load(f)
                    engines = data.get('engines', {})
                    if 'node' in engines:
                        # Extract version number (e.g., ">=18.0.0" -> "18")
                        node_version = engines['node'].strip('>=^~').split('.')[0]
                except:
                    pass
        
        return f"""FROM node:{node_version}-slim

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm ci --only=production

# Copy application code
COPY . .

# Build if needed
RUN if [ -f "package.json" ] && grep -q '\\"build\\"' package.json; then npm run build; fi

# Set port
ENV PORT=8080
EXPOSE 8080

# Start command
CMD {self.get_start_command()}
"""
    
    def get_start_command(self):
        # Check for Procfile
        procfile = os.path.join(self.app_path, 'Procfile')
        if os.path.exists(procfile):
            with open(procfile, 'r') as f:
                for line in f:
                    if line.startswith('web:'):
                        return json.dumps(line.split(':', 1)[1].strip().split())
        
        # Check package.json for start script
        package_json = os.path.join(self.app_path, 'package.json')
        if os.path.exists(package_json):
            with open(package_json, 'r') as f:
                try:
                    data = json.load(f)
                    scripts = data.get('scripts', {})
                    if 'start' in scripts:
                        return '["npm", "start"]'
                except:
                    pass
        
        # Default Node start
        return '["node", "index.js"]'


class GoBuildpack(Buildpack):
    """Go buildpack - detects go.mod"""
    
    def detect(self):
        return os.path.exists(os.path.join(self.app_path, 'go.mod'))
    
    def get_name(self):
        return "Go"
    
    def get_dockerfile(self):
        return """FROM golang:1.21-alpine AS builder

WORKDIR /app

# Copy go mod files
COPY go.* ./
RUN go mod download

# Copy source code
COPY . .

# Build
RUN CGO_ENABLED=0 GOOS=linux go build -o /app/server .

# Final stage
FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/server .

ENV PORT=8080
EXPOSE 8080

CMD ["./server"]
"""
    
    def get_start_command(self):
        return '["./server"]'


class RubyBuildpack(Buildpack):
    """Ruby buildpack - detects Gemfile"""
    
    def detect(self):
        return os.path.exists(os.path.join(self.app_path, 'Gemfile'))
    
    def get_name(self):
        return "Ruby"
    
    def get_dockerfile(self):
        return """FROM ruby:3.2-slim

WORKDIR /app

# Install dependencies
COPY Gemfile* ./
RUN bundle install --without development test

# Copy application code
COPY . .

ENV PORT=8080
EXPOSE 8080

CMD ["bundle", "exec", "rackup", "-o", "0.0.0.0", "-p", "8080"]
"""
    
    def get_start_command(self):
        procfile = os.path.join(self.app_path, 'Procfile')
        if os.path.exists(procfile):
            with open(procfile, 'r') as f:
                for line in f:
                    if line.startswith('web:'):
                        return json.dumps(line.split(':', 1)[1].strip().split())
        return '["bundle", "exec", "rackup", "-o", "0.0.0.0", "-p", "8080"]'


class PHPBuildpack(Buildpack):
    """PHP buildpack - detects composer.json or index.php"""
    
    def detect(self):
        return (os.path.exists(os.path.join(self.app_path, 'composer.json')) or
                os.path.exists(os.path.join(self.app_path, 'index.php')))
    
    def get_name(self):
        return "PHP"
    
    def get_dockerfile(self):
        return """FROM php:8.2-apache

WORKDIR /var/www/html

# Install composer if composer.json exists
RUN if [ -f "composer.json" ]; then \
    curl -sS https://getcomposer.org/installer | php -- --install-dir=/usr/local/bin --filename=composer && \
    composer install --no-dev --optimize-autoloader; \
    fi

# Copy application code
COPY . .

# Configure Apache
RUN a2enmod rewrite
ENV APACHE_DOCUMENT_ROOT=/var/www/html

ENV PORT=8080
EXPOSE 8080

CMD ["apache2-foreground"]
"""
    
    def get_start_command(self):
        return '["apache2-foreground"]'


class JavaBuildpack(Buildpack):
    """Java buildpack - detects pom.xml or build.gradle"""
    
    def detect(self):
        return (os.path.exists(os.path.join(self.app_path, 'pom.xml')) or
                os.path.exists(os.path.join(self.app_path, 'build.gradle')))
    
    def get_name(self):
        return "Java"
    
    def get_dockerfile(self):
        if os.path.exists(os.path.join(self.app_path, 'pom.xml')):
            # Maven project
            return """FROM maven:3.9-eclipse-temurin-17 AS builder

WORKDIR /app
COPY pom.xml ./
RUN mvn dependency:go-offline

COPY src ./src
RUN mvn package -DskipTests

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=builder /app/target/*.jar app.jar

ENV PORT=8080
EXPOSE 8080

CMD ["java", "-jar", "app.jar"]
"""
        else:
            # Gradle project
            return """FROM gradle:8.5-jdk17 AS builder

WORKDIR /app
COPY build.gradle settings.gradle ./
RUN gradle dependencies

COPY src ./src
RUN gradle build -x test

FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=builder /app/build/libs/*.jar app.jar

ENV PORT=8080
EXPOSE 8080

CMD ["java", "-jar", "app.jar"]
"""
    
    def get_start_command(self):
        return '["java", "-jar", "app.jar"]'


# Buildpack registry (order matters - first match wins)
BUILDPACKS = [
    NodeBuildpack,
    PythonBuildpack,
    RubyBuildpack,
    GoBuildpack,
    JavaBuildpack,
    PHPBuildpack,
]


def detect_buildpack(app_path):
    """
    Detect which buildpack to use for the application
    Returns: (buildpack_instance, buildpack_name) or (None, None)
    """
    for BuildpackClass in BUILDPACKS:
        buildpack = BuildpackClass(app_path)
        if buildpack.detect():
            return buildpack, buildpack.get_name()
    return None, None


def generate_dockerfile(app_path):
    """
    Generate Dockerfile based on detected buildpack
    Returns: (dockerfile_content, buildpack_name) or (None, None)
    """
    buildpack, name = detect_buildpack(app_path)
    if buildpack:
        return buildpack.get_dockerfile(), name
    return None, None
