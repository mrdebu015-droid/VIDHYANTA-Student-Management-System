// Advanced JavaScript for Student Management System

// Global variables
let socket = null;
let currentUser = null;
let isOnline = navigator.onLine;

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    initializeServiceWorker();
    checkConnectionStatus();
});

// Initialize the application
function initializeApp() {
    console.log('Initializing Advanced Student Management System...');
    
    // Initialize tooltips
    initializeTooltips();
    
    // Initialize animations
    initializeAnimations();
    
    // Initialize charts if present
    initializeCharts();
    
    // Initialize real-time features
    initializeRealTimeFeatures();
    
    // Initialize PWA features
    initializePWAFeatures();
    
    console.log('Application initialized successfully');
}

// Setup event listeners
function setupEventListeners() {
    // Online/offline status
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    // Before unload
    window.addEventListener('beforeunload', handleBeforeUnload);
    
    // Visibility change
    document.addEventListener('visibilitychange', handleVisibilityChange);
    
    // Keyboard shortcuts
    document.addEventListener('keydown', handleKeyboardShortcuts);
    
    // Form submissions
    document.addEventListener('submit', handleFormSubmission);
    
    // File uploads
    document.addEventListener('change', handleFileUpload);
}

// Initialize tooltips
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Initialize animations
function initializeAnimations() {
    // Intersection Observer for scroll animations
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in');
            }
        });
    }, observerOptions);
    
    // Observe elements with animation classes
    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
}

// Initialize charts
function initializeCharts() {
    // Initialize Chart.js charts if present
    if (typeof Chart !== 'undefined') {
        initializeDashboardCharts();
    }
}

// Initialize dashboard charts
function initializeDashboardCharts() {
    // Grade distribution chart
    const gradeCtx = document.getElementById('gradeDistributionChart');
    if (gradeCtx) {
        new Chart(gradeCtx, {
            type: 'doughnut',
            data: {
                labels: ['A (90-100)', 'B (80-89)', 'C (70-79)', 'D (60-69)', 'F (Below 60)'],
                datasets: [{
                    data: [25, 35, 20, 15, 5],
                    backgroundColor: [
                        '#28a745',
                        '#ffc107',
                        '#17a2b8',
                        '#fd7e14',
                        '#dc3545'
                    ],
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
    
    // Attendance trend chart
    const attendanceCtx = document.getElementById('attendanceTrendChart');
    if (attendanceCtx) {
        new Chart(attendanceCtx, {
            type: 'line',
            data: {
                labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4', 'Week 5', 'Week 6'],
                datasets: [{
                    label: 'Attendance Rate (%)',
                    data: [85, 88, 92, 89, 94, 91],
                    borderColor: '#ffc107',
                    backgroundColor: 'rgba(255, 193, 7, 0.1)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
    }
}

// Initialize real-time features
function initializeRealTimeFeatures() {
    // Initialize Socket.IO if available
    if (typeof io !== 'undefined') {
        initializeSocketIO();
    }
    
    // Initialize real-time notifications
    initializeNotifications();
}

// Initialize Socket.IO
function initializeSocketIO() {
    socket = io();
    
    socket.on('connect', function() {
        console.log('Connected to server');
        updateConnectionStatus(true);
        showToast('Connected to server', 'success');
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        updateConnectionStatus(false);
        showToast('Disconnected from server', 'warning');
    });
    
    socket.on('new_notification', function(data) {
        showNotification(data);
    });
    
    socket.on('urgent_notification', function(data) {
        showUrgentNotification(data);
    });
    
    socket.on('error', function(data) {
        showToast(data.message, 'error');
    });
}

// Initialize notifications
function initializeNotifications() {
    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
        Notification.requestPermission().then(function(permission) {
            if (permission === 'granted') {
                console.log('Notification permission granted');
            }
        });
    }
}

// Initialize PWA features
function initializePWAFeatures() {
    // Check if app is running as PWA
    if (window.matchMedia('(display-mode: standalone)').matches) {
        document.body.classList.add('pwa-mode');
    }
    
    // Handle PWA install prompt
    let deferredPrompt;
    window.addEventListener('beforeinstallprompt', function(e) {
        e.preventDefault();
        deferredPrompt = e;
        showInstallPrompt();
    });
    
    // Handle PWA installed
    window.addEventListener('appinstalled', function() {
        console.log('PWA installed successfully');
        showToast('App installed successfully!', 'success');
    });
}

// Show PWA install prompt
function showInstallPrompt() {
    const installButton = document.createElement('button');
    installButton.className = 'btn btn-primary btn-sm';
    installButton.innerHTML = '<i class="fas fa-download me-1"></i>Install App';
    installButton.onclick = function() {
        if (deferredPrompt) {
            deferredPrompt.prompt();
            deferredPrompt.userChoice.then(function(choiceResult) {
                if (choiceResult.outcome === 'accepted') {
                    console.log('User accepted the install prompt');
                }
                deferredPrompt = null;
            });
        }
    };
    
    // Add to navbar
    const navbar = document.querySelector('.navbar-nav.ms-auto');
    if (navbar) {
        navbar.insertBefore(installButton, navbar.firstChild);
    }
}

// Handle online status
function handleOnline() {
    isOnline = true;
    updateConnectionStatus(true);
    showToast('Connection restored', 'success');
    
    // Sync offline data
    syncOfflineData();
}

// Handle offline status
function handleOffline() {
    isOnline = false;
    updateConnectionStatus(false);
    showToast('You are now offline', 'warning');
}

// Update connection status indicator
function updateConnectionStatus(connected) {
    const statusElements = document.querySelectorAll('.connection-status');
    statusElements.forEach(el => {
        el.className = `connection-status ${connected ? 'online' : 'offline'}`;
        el.innerHTML = `<i class="fas fa-circle ${connected ? 'text-success' : 'text-danger'}"></i> ${connected ? 'Online' : 'Offline'}`;
    });
}

// Check connection status
function checkConnectionStatus() {
    updateConnectionStatus(navigator.onLine);
}

// Handle before unload
function handleBeforeUnload(e) {
    // Save any unsaved data
    saveUnsavedData();
    
    // Disconnect socket
    if (socket) {
        socket.disconnect();
    }
}

// Handle visibility change
function handleVisibilityChange() {
    if (document.hidden) {
        // Page is hidden
        if (socket) {
            socket.emit('user_away');
        }
    } else {
        // Page is visible
        if (socket) {
            socket.emit('user_back');
        }
    }
}

// Handle keyboard shortcuts
function handleKeyboardShortcuts(e) {
    // Ctrl/Cmd + K for search
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        focusSearch();
    }
    
    // Ctrl/Cmd + D for dark mode toggle
    if ((e.ctrlKey || e.metaKey) && e.key === 'd') {
        e.preventDefault();
        toggleTheme();
    }
    
    // Escape to close modals
    if (e.key === 'Escape') {
        closeAllModals();
    }
}

// Focus search input
function focusSearch() {
    const searchInput = document.querySelector('input[type="search"]');
    if (searchInput) {
        searchInput.focus();
    }
}

// Close all modals
function closeAllModals() {
    const modals = document.querySelectorAll('.modal.show');
    modals.forEach(modal => {
        const modalInstance = bootstrap.Modal.getInstance(modal);
        if (modalInstance) {
            modalInstance.hide();
        }
    });
}

// Handle form submission
function handleFormSubmission(e) {
    const form = e.target;
    
    // Add loading state
    const submitButton = form.querySelector('button[type="submit"]');
    if (submitButton) {
        submitButton.disabled = true;
        submitButton.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Processing...';
    }
    
    // Show loading overlay for long operations
    if (form.classList.contains('long-operation')) {
        showLoading();
    }
}

// Handle file upload
function handleFileUpload(e) {
    const input = e.target;
    if (input.type === 'file') {
        const files = input.files;
        const maxSize = 16 * 1024 * 1024; // 16MB
        
        for (let file of files) {
            if (file.size > maxSize) {
                showToast(`File ${file.name} is too large. Maximum size is 16MB.`, 'error');
                input.value = '';
                return;
            }
        }
        
        // Show upload progress
        showUploadProgress(files.length);
    }
}

// Show upload progress
function showUploadProgress(fileCount) {
    const progressHTML = `
        <div class="upload-progress">
            <div class="progress">
                <div class="progress-bar progress-bar-striped progress-bar-animated" role="progressbar" style="width: 0%"></div>
            </div>
            <small class="text-muted">Uploading ${fileCount} file(s)...</small>
        </div>
    `;
    
    // Add to form
    const form = document.querySelector('form');
    if (form) {
        form.insertAdjacentHTML('beforeend', progressHTML);
    }
}

// Show notification
function showNotification(data) {
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification(data.title || 'New Notification', {
            body: data.message,
            icon: '/static/icons/icon-192x192.png',
            badge: '/static/icons/badge-72x72.png'
        });
    }
    
    // Also show toast
    showToast(data.message, data.type || 'info');
}

// Show urgent notification
function showUrgentNotification(data) {
    // Show browser notification
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('URGENT: ' + (data.title || 'Urgent Notification'), {
            body: data.message,
            icon: '/static/icons/icon-192x192.png',
            badge: '/static/icons/badge-72x72.png',
            requireInteraction: true
        });
    }
    
    // Show urgent toast
    showToast('URGENT: ' + data.message, 'danger');
    
    // Play notification sound if available
    playNotificationSound();
}

// Play notification sound
function playNotificationSound() {
    try {
        const audio = new Audio('/static/sounds/notification.mp3');
        audio.play().catch(e => console.log('Could not play notification sound:', e));
    } catch (e) {
        console.log('Notification sound not available');
    }
}

// Sync offline data
async function syncOfflineData() {
    try {
        // Get offline data from IndexedDB or localStorage
        const offlineData = await getOfflineData();
        
        if (offlineData.length > 0) {
            showToast(`Syncing ${offlineData.length} offline items...`, 'info');
            
            for (const item of offlineData) {
                try {
                    await fetch(item.url, {
                        method: item.method,
                        body: item.body,
                        headers: item.headers
                    });
                    
                    // Remove from offline storage
                    await removeOfflineData(item.id);
                } catch (error) {
                    console.error('Failed to sync item:', error);
                }
            }
            
            showToast('Offline data synced successfully!', 'success');
        }
    } catch (error) {
        console.error('Error syncing offline data:', error);
    }
}

// Get offline data
async function getOfflineData() {
    // This would typically use IndexedDB
    // For now, return empty array
    return [];
}

// Remove offline data
async function removeOfflineData(id) {
    // This would typically use IndexedDB
    console.log('Removing offline data:', id);
}

// Save unsaved data
function saveUnsavedData() {
    // Save form data to localStorage
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        const formData = new FormData(form);
        const data = {};
        for (let [key, value] of formData.entries()) {
            data[key] = value;
        }
        localStorage.setItem(`form_${form.id || 'default'}`, JSON.stringify(data));
    });
}

// Initialize service worker
function initializeServiceWorker() {
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.addEventListener('message', function(event) {
            console.log('Message from service worker:', event.data);
            
            if (event.data.type === 'CACHE_UPDATED') {
                showToast('App updated! Refresh to see changes.', 'info');
            }
        });
    }
}

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Export functions for global use
window.AdvancedStudentMS = {
    showToast,
    showLoading,
    hideLoading,
    toggleTheme,
    updateConnectionStatus,
    syncOfflineData,
    debounce,
    throttle
};
