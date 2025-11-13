// Real-time Dashboard Updates
class MiniHerokuDashboard {
    constructor() {
        this.updateInterval = null;
        this.logStreams = new Map();
        this.init();
    }

    init() {
        // Delay initial stats update to ensure DOM is ready
        setTimeout(() => this.updateStats(), 100);
        this.startAutoRefresh();
        this.attachEventListeners();
        this.initializeAnimations();
    }

    // Auto-refresh stats every 5 seconds
    startAutoRefresh() {
        this.updateInterval = setInterval(() => {
            this.updateStats();
            this.updateAppStatuses();
        }, 5000);
    }

    // Update dashboard statistics
    async updateStats() {
        try {
            // Fetch stats from API
            const response = await fetch('/health/stats');
            if (response.ok) {
                const stats = await response.json();
                // Use the correct field names from the API
                this.setCounter('active-count', stats.total || 0);
                this.setCounter('running-count', stats.running || 0);
                // Count database containers (postgres, mysql, redis, mongodb)
                const dbCount = (stats.apps || []).filter(app => 
                    app.name.includes('postgres') || 
                    app.name.includes('mysql') || 
                    app.name.includes('redis') || 
                    app.name.includes('mongodb')
                ).length;
                this.setCounter('db-count', dbCount);
            } else {
                // Fallback to DOM-based counting if API fails
                const apps = document.querySelectorAll('.app-card');
                const activeCount = apps.length;
                const runningCount = document.querySelectorAll('.app-card.app-running').length;
                
                this.setCounter('active-count', activeCount);
                this.setCounter('running-count', runningCount);
                this.setCounter('db-count', 0);
            }
        } catch (error) {
            console.error('Failed to update stats:', error);
            // Fallback to DOM-based counting
            const apps = document.querySelectorAll('.app-card');
            const activeCount = apps.length;
            const runningCount = document.querySelectorAll('.app-card.app-running').length;
            
            this.setCounter('active-count', activeCount);
            this.setCounter('running-count', runningCount);
            this.setCounter('db-count', 0);
        }
    }

    // Set counter value directly (no animation for initial load)
    setCounter(elementId, value) {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const currentText = element.textContent.trim();
        
        // If this is the initial load (value is "-" or NaN), just set it without animation
        if (currentText === '-' || isNaN(parseInt(currentText))) {
            element.textContent = value;
            return;
        }
        
        const currentValue = parseInt(currentText);
        
        // Only animate if value actually changed
        if (!isNaN(currentValue) && currentValue !== value) {
            this.animateCounter(elementId, value, currentValue);
        } else {
            element.textContent = value;
        }
    }

    // Animate counter with smooth transition
    animateCounter(elementId, targetValue, fromValue = null) {
        const element = document.getElementById(elementId);
        if (!element) return;

        let currentValue = fromValue;
        if (currentValue === null) {
            const parsed = parseInt(element.textContent);
            currentValue = isNaN(parsed) ? 0 : parsed;
        }
        
        // Validate inputs
        if (isNaN(currentValue) || isNaN(targetValue)) {
            element.textContent = targetValue;
            return;
        }
        
        // If values are the same, no need to animate
        if (currentValue === targetValue) return;
        
        const increment = targetValue > currentValue ? 1 : -1;
        const duration = 500;
        const steps = Math.abs(targetValue - currentValue);
        
        // Don't animate if difference is too large (just set it)
        if (steps > 100) {
            element.textContent = targetValue;
            return;
        }
        
        const stepDuration = steps > 0 ? duration / steps : 0;

        let current = currentValue;
        const timer = setInterval(() => {
            current += increment;
            element.textContent = current;
            
            if (current === targetValue) {
                clearInterval(timer);
            }
        }, stepDuration);
    }

    // Update app statuses in real-time
    async updateAppStatuses() {
        const appCards = document.querySelectorAll('.app-card');
        
        appCards.forEach(card => {
            const appName = card.dataset.appName;
            if (appName) {
                this.checkAppStatus(appName, card);
            }
        });
    }

    // Check individual app status
    async checkAppStatus(appName, card) {
        try {
            const response = await fetch(`/api/apps/${appName}/status`);
            if (response.ok) {
                const data = await response.json();
                this.updateCardStatus(card, data.status);
            }
        } catch (error) {
            console.warn(`Failed to check status for ${appName}`);
        }
    }

    // Update app card visual status
    updateCardStatus(card, status) {
        const badge = card.querySelector('.status-badge');
        if (badge) {
            badge.className = 'status-badge ' + status;
            badge.textContent = status.charAt(0).toUpperCase() + status.slice(1);
        }
    }

    // Real-time log streaming
    async streamLogs(appName) {
        const modal = this.createLogModal(appName);
        document.body.appendChild(modal);

        try {
            // Use EventSource for server-sent events or fallback to polling
            const response = await fetch(`/api/apps/${appName}/logs/stream`);
            const reader = response.body.getReader();
            const decoder = new TextDecoder();

            const logContainer = modal.querySelector('.log-content');

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');
                
                lines.forEach(line => {
                    if (line.trim()) {
                        this.appendLogLine(logContainer, line);
                    }
                });
            }
        } catch (error) {
            console.error('Log streaming failed:', error);
            // Fallback to regular log fetching
            this.fetchLogs(appName);
        }
    }

    // Create beautiful log modal
    createLogModal(appName) {
        const modal = document.createElement('div');
        modal.className = 'log-modal';
        modal.innerHTML = `
            <div class="log-modal-content">
                <div class="log-modal-header">
                    <h3>📋 Logs: ${appName}</h3>
                    <div class="log-actions">
                        <button class="btn-icon" onclick="dashboard.clearLogs(this)" title="Clear">
                            🗑️
                        </button>
                        <button class="btn-icon" onclick="dashboard.downloadLogs('${appName}')" title="Download">
                            ⬇️
                        </button>
                        <button class="btn-icon close-modal" onclick="this.closest('.log-modal').remove()" title="Close">
                            ✖️
                        </button>
                    </div>
                </div>
                <div class="log-content" id="logs-${appName}"></div>
                <div class="log-footer">
                    <span class="log-status">🟢 Live</span>
                    <span class="log-time">${new Date().toLocaleTimeString()}</span>
                </div>
            </div>
        `;
        return modal;
    }

    // Append log line with syntax highlighting
    appendLogLine(container, line) {
        const logLine = document.createElement('div');
        logLine.className = 'log-line';
        
        // Basic syntax highlighting
        if (line.includes('ERROR') || line.includes('error')) {
            logLine.classList.add('log-error');
        } else if (line.includes('WARN') || line.includes('warning')) {
            logLine.classList.add('log-warning');
        } else if (line.includes('INFO') || line.includes('info')) {
            logLine.classList.add('log-info');
        }
        
        logLine.textContent = line;
        container.appendChild(logLine);
        
        // Auto-scroll to bottom
        container.scrollTop = container.scrollHeight;
        
        // Limit to last 1000 lines for performance
        if (container.children.length > 1000) {
            container.removeChild(container.firstChild);
        }
    }

    // Clear logs
    clearLogs(button) {
        const modal = button.closest('.log-modal-content');
        const logContent = modal.querySelector('.log-content');
        logContent.innerHTML = '';
    }

    // Download logs
    async downloadLogs(appName) {
        try {
            const response = await fetch(`/logs/${appName}`);
            const logs = await response.text();
            
            const blob = new Blob([logs], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `${appName}-logs-${Date.now()}.txt`;
            a.click();
            URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Failed to download logs:', error);
        }
    }

    // Enhanced form validation
    attachEventListeners() {
        const deployForm = document.getElementById('deployForm');
        if (deployForm) {
            deployForm.addEventListener('submit', (e) => {
                if (!this.validateDeployForm(deployForm)) {
                    e.preventDefault();
                }
            });
        }

        // Add keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl+K or Cmd+K to focus deploy
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                document.querySelector('input[name="name"]')?.focus();
            }
            
            // Escape to close modals
            if (e.key === 'Escape') {
                document.querySelectorAll('.log-modal').forEach(modal => modal.remove());
            }
        });

        // Add live search for apps
        this.initializeSearch();
    }

    // Form validation with visual feedback
    validateDeployForm(form) {
        const name = form.querySelector('input[name="name"]');
        const source = form.querySelector('input[name="image"]');
        const domain = form.querySelector('input[name="domain"]');
        const email = form.querySelector('input[name="email"]');

        let isValid = true;

        // App name validation
        if (!/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/.test(name.value)) {
            this.showFieldError(name, 'Invalid app name format');
            isValid = false;
        } else {
            this.clearFieldError(name);
        }

        // Domain validation
        if (!/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$/i.test(domain.value)) {
            this.showFieldError(domain, 'Invalid domain format');
            isValid = false;
        } else {
            this.clearFieldError(domain);
        }

        // Email validation
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
            this.showFieldError(email, 'Invalid email address');
            isValid = false;
        } else {
            this.clearFieldError(email);
        }

        return isValid;
    }

    showFieldError(field, message) {
        field.classList.add('field-error');
        
        let errorMsg = field.parentElement.querySelector('.error-message');
        if (!errorMsg) {
            errorMsg = document.createElement('div');
            errorMsg.className = 'error-message';
            field.parentElement.appendChild(errorMsg);
        }
        errorMsg.textContent = message;
    }

    clearFieldError(field) {
        field.classList.remove('field-error');
        const errorMsg = field.parentElement.querySelector('.error-message');
        if (errorMsg) {
            errorMsg.remove();
        }
    }

    // Initialize search functionality
    initializeSearch() {
        const searchInput = document.getElementById('appSearch');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.filterApps(e.target.value);
            });
        }
    }

    // Filter apps by search term
    filterApps(searchTerm) {
        const term = searchTerm.toLowerCase();
        const appCards = document.querySelectorAll('.app-card');

        appCards.forEach(card => {
            const appName = card.dataset.appName?.toLowerCase() || '';
            const domain = card.querySelector('.app-domain')?.textContent.toLowerCase() || '';
            
            if (appName.includes(term) || domain.includes(term)) {
                card.style.display = '';
                card.classList.add('fade-in');
            } else {
                card.style.display = 'none';
            }
        });
    }

    // Scroll to apps section and filter by type
    scrollToApps(filterType) {
        // Scroll to apps section
        const appsSection = document.querySelector('.apps-section');
        if (appsSection) {
            appsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }

        // Clear search input
        const searchInput = document.getElementById('appSearch');
        if (searchInput) {
            searchInput.value = '';
        }

        // Wait for scroll animation to complete
        setTimeout(() => {
            const appCards = document.querySelectorAll('.app-card');
            
            // Remove previous highlights
            appCards.forEach(card => card.classList.remove('highlight'));

            if (filterType === 'all') {
                // Show all apps with highlight
                appCards.forEach(card => {
                    card.style.display = '';
                    card.classList.add('highlight');
                });
            } else if (filterType === 'running') {
                // Show only running apps
                appCards.forEach(card => {
                    if (card.classList.contains('app-running')) {
                        card.style.display = '';
                        card.classList.add('highlight');
                    } else {
                        card.style.display = 'none';
                    }
                });
            } else if (filterType === 'databases') {
                // Show only database containers
                appCards.forEach(card => {
                    const appName = card.dataset.appName?.toLowerCase() || '';
                    const isDatabase = appName.includes('postgres') || 
                                     appName.includes('mysql') || 
                                     appName.includes('redis') || 
                                     appName.includes('mongodb');
                    
                    if (isDatabase) {
                        card.style.display = '';
                        card.classList.add('highlight');
                    } else {
                        card.style.display = 'none';
                    }
                });
            }

            // Show toast notification
            const filterNames = {
                'all': 'All Deployments',
                'running': 'Running Apps',
                'databases': 'Database Containers'
            };
            this.showToast(`Showing: ${filterNames[filterType]}`, 'info');

            // Remove highlight after animation
            setTimeout(() => {
                appCards.forEach(card => card.classList.remove('highlight'));
            }, 1500);
        }, 800);
    }

    // Smooth animations
    initializeAnimations() {
        // Intersection Observer for scroll animations
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                }
            });
        }, { threshold: 0.1 });

        document.querySelectorAll('.app-card, .stat-card').forEach(el => {
            observer.observe(el);
        });

        // Add ripple effect to buttons
        document.querySelectorAll('.btn-primary, .btn-secondary').forEach(button => {
            button.addEventListener('click', this.createRipple);
        });
    }

    // Ripple effect for buttons
    createRipple(event) {
        const button = event.currentTarget;
        const ripple = document.createElement('span');
        const rect = button.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = event.clientX - rect.left - size / 2;
        const y = event.clientY - rect.top - size / 2;

        ripple.style.width = ripple.style.height = `${size}px`;
        ripple.style.left = `${x}px`;
        ripple.style.top = `${y}px`;
        ripple.classList.add('ripple');

        button.appendChild(ripple);

        setTimeout(() => ripple.remove(), 600);
    }

    // Toast notifications
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `
            <span class="toast-icon">${this.getToastIcon(type)}</span>
            <span class="toast-message">${message}</span>
        `;
        
        document.body.appendChild(toast);
        
        setTimeout(() => toast.classList.add('show'), 10);
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    getToastIcon(type) {
        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };
        return icons[type] || icons.info;
    }
}

// Initialize dashboard when DOM is ready
let dashboard;
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        dashboard = new MiniHerokuDashboard();
    });
} else {
    dashboard = new MiniHerokuDashboard();
}

// Make dashboard globally accessible
window.dashboard = dashboard;
