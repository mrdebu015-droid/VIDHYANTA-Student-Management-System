// Advanced Service Worker for Student Management System
const CACHE_NAME = 'student-ms-v1.0.0';
const STATIC_CACHE = 'static-cache-v1';
const DYNAMIC_CACHE = 'dynamic-cache-v1';

// Files to cache for offline functionality
const STATIC_FILES = [
    '/',
    '/static/css/advanced_style.css',
    '/static/css/style.css',
    '/static/js/script.js',
    '/static/manifest.json',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js',
    'https://cdn.jsdelivr.net/npm/chart.js',
    'https://cdn.socket.io/4.7.2/socket.io.min.js',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css'
];

// API endpoints to cache
const API_CACHE_PATTERNS = [
    /\/api\/dashboard\/analytics/,
    /\/api\/students\/.*\/analytics/,
    /\/api\/courses/,
    /\/api\/assignments/
];

// Install event - cache static files
self.addEventListener('install', event => {
    console.log('Service Worker: Installing...');
    
    event.waitUntil(
        caches.open(STATIC_CACHE)
            .then(cache => {
                console.log('Service Worker: Caching static files');
                return cache.addAll(STATIC_FILES);
            })
            .then(() => {
                console.log('Service Worker: Static files cached successfully');
                return self.skipWaiting();
            })
            .catch(error => {
                console.error('Service Worker: Error caching static files:', error);
            })
    );
});

// Activate event - clean up old caches
self.addEventListener('activate', event => {
    console.log('Service Worker: Activating...');
    
    event.waitUntil(
        caches.keys()
            .then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => {
                        if (cacheName !== STATIC_CACHE && cacheName !== DYNAMIC_CACHE) {
                            console.log('Service Worker: Deleting old cache:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            })
            .then(() => {
                console.log('Service Worker: Activated successfully');
                return self.clients.claim();
            })
    );
});

// Fetch event - serve cached content and implement offline strategies
self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);
    
    // Skip non-GET requests
    if (request.method !== 'GET') {
        return;
    }
    
    // Handle different types of requests
    if (request.destination === 'document') {
        // Handle page requests
        event.respondWith(handlePageRequest(request));
    } else if (request.destination === 'script' || request.destination === 'style') {
        // Handle static assets
        event.respondWith(handleStaticRequest(request));
    } else if (url.pathname.startsWith('/api/')) {
        // Handle API requests
        event.respondWith(handleApiRequest(request));
    } else {
        // Handle other requests
        event.respondWith(handleOtherRequest(request));
    }
});

// Handle page requests with network-first strategy
async function handlePageRequest(request) {
    try {
        // Try network first
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            // Cache successful responses
            const cache = await caches.open(DYNAMIC_CACHE);
            cache.put(request, networkResponse.clone());
            return networkResponse;
        }
        
        throw new Error('Network response not ok');
    } catch (error) {
        console.log('Service Worker: Network failed, trying cache for:', request.url);
        
        // Fallback to cache
        const cachedResponse = await caches.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Fallback to offline page
        return caches.match('/templates/offline.html') || new Response(
            '<h1>Offline</h1><p>Please check your internet connection and try again.</p>',
            { headers: { 'Content-Type': 'text/html' } }
        );
    }
}

// Handle static assets with cache-first strategy
async function handleStaticRequest(request) {
    // Check cache first
    const cachedResponse = await caches.match(request);
    if (cachedResponse) {
        return cachedResponse;
    }
    
    try {
        // Try network
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            // Cache the response
            const cache = await caches.open(STATIC_CACHE);
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: Failed to fetch static asset:', request.url);
        return new Response('Asset not available offline', { status: 404 });
    }
}

// Handle API requests with network-first strategy
async function handleApiRequest(request) {
    const url = new URL(request.url);
    
    // Check if this API endpoint should be cached
    const shouldCache = API_CACHE_PATTERNS.some(pattern => pattern.test(url.pathname));
    
    try {
        // Try network first
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok && shouldCache) {
            // Cache successful API responses
            const cache = await caches.open(DYNAMIC_CACHE);
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.log('Service Worker: API network failed, trying cache for:', request.url);
        
        // Fallback to cache for cached APIs
        if (shouldCache) {
            const cachedResponse = await caches.match(request);
            if (cachedResponse) {
                return cachedResponse;
            }
        }
        
        // Return offline response for API
        return new Response(
            JSON.stringify({ 
                error: 'Offline', 
                message: 'This feature requires an internet connection' 
            }),
            { 
                status: 503,
                headers: { 'Content-Type': 'application/json' }
            }
        );
    }
}

// Handle other requests
async function handleOtherRequest(request) {
    try {
        return await fetch(request);
    } catch (error) {
        const cachedResponse = await caches.match(request);
        return cachedResponse || new Response('Resource not available offline', { status: 404 });
    }
}

// Background sync for offline actions
self.addEventListener('sync', event => {
    console.log('Service Worker: Background sync triggered:', event.tag);
    
    if (event.tag === 'assignment-submission') {
        event.waitUntil(syncAssignmentSubmissions());
    } else if (event.tag === 'attendance-marking') {
        event.waitUntil(syncAttendanceMarkings());
    } else if (event.tag === 'message-sending') {
        event.waitUntil(syncMessages());
    }
});

// Sync assignment submissions when back online
async function syncAssignmentSubmissions() {
    try {
        const cache = await caches.open(DYNAMIC_CACHE);
        const requests = await cache.keys();
        const submissionRequests = requests.filter(req => 
            req.url.includes('/submit_assignment') && req.method === 'POST'
        );
        
        for (const request of submissionRequests) {
            try {
                await fetch(request);
                await cache.delete(request);
                console.log('Service Worker: Synced assignment submission');
            } catch (error) {
                console.error('Service Worker: Failed to sync assignment submission:', error);
            }
        }
    } catch (error) {
        console.error('Service Worker: Error syncing assignment submissions:', error);
    }
}

// Sync attendance markings when back online
async function syncAttendanceMarkings() {
    try {
        const cache = await caches.open(DYNAMIC_CACHE);
        const requests = await cache.keys();
        const attendanceRequests = requests.filter(req => 
            req.url.includes('/mark_attendance') && req.method === 'POST'
        );
        
        for (const request of attendanceRequests) {
            try {
                await fetch(request);
                await cache.delete(request);
                console.log('Service Worker: Synced attendance marking');
            } catch (error) {
                console.error('Service Worker: Failed to sync attendance marking:', error);
            }
        }
    } catch (error) {
        console.error('Service Worker: Error syncing attendance markings:', error);
    }
}

// Sync messages when back online
async function syncMessages() {
    try {
        const cache = await caches.open(DYNAMIC_CACHE);
        const requests = await cache.keys();
        const messageRequests = requests.filter(req => 
            req.url.includes('/messages') && req.method === 'POST'
        );
        
        for (const request of messageRequests) {
            try {
                await fetch(request);
                await cache.delete(request);
                console.log('Service Worker: Synced message');
            } catch (error) {
                console.error('Service Worker: Failed to sync message:', error);
            }
        }
    } catch (error) {
        console.error('Service Worker: Error syncing messages:', error);
    }
}

// Push notifications
self.addEventListener('push', event => {
    console.log('Service Worker: Push notification received');
    
    const options = {
        body: event.data ? event.data.text() : 'New notification from Student Management System',
        icon: '/static/icons/icon-192x192.png',
        badge: '/static/icons/badge-72x72.png',
        vibrate: [200, 100, 200],
        data: {
            dateOfArrival: Date.now(),
            primaryKey: 1
        },
        actions: [
            {
                action: 'explore',
                title: 'View Details',
                icon: '/static/icons/checkmark.png'
            },
            {
                action: 'close',
                title: 'Close',
                icon: '/static/icons/xmark.png'
            }
        ]
    };
    
    event.waitUntil(
        self.registration.showNotification('Student Management System', options)
    );
});

// Handle notification clicks
self.addEventListener('notificationclick', event => {
    console.log('Service Worker: Notification clicked');
    
    event.notification.close();
    
    if (event.action === 'explore') {
        event.waitUntil(
            clients.openWindow('/dashboard')
        );
    } else if (event.action === 'close') {
        // Just close the notification
    } else {
        // Default action - open the app
        event.waitUntil(
            clients.openWindow('/')
        );
    }
});

// Periodic background sync (if supported)
self.addEventListener('periodicsync', event => {
    console.log('Service Worker: Periodic sync triggered:', event.tag);
    
    if (event.tag === 'analytics-sync') {
        event.waitUntil(syncAnalyticsData());
    }
});

// Sync analytics data periodically
async function syncAnalyticsData() {
    try {
        // Sync cached analytics data
        const cache = await caches.open(DYNAMIC_CACHE);
        const requests = await cache.keys();
        const analyticsRequests = requests.filter(req => 
            req.url.includes('/analytics')
        );
        
        for (const request of analyticsRequests) {
            try {
                const response = await fetch(request);
                if (response.ok) {
                    await cache.put(request, response.clone());
                }
            } catch (error) {
                console.error('Service Worker: Failed to sync analytics data:', error);
            }
        }
    } catch (error) {
        console.error('Service Worker: Error syncing analytics data:', error);
    }
}

// Message handling from main thread
self.addEventListener('message', event => {
    console.log('Service Worker: Message received:', event.data);
    
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    } else if (event.data && event.data.type === 'CACHE_URLS') {
        event.waitUntil(
            caches.open(STATIC_CACHE)
                .then(cache => cache.addAll(event.data.urls))
        );
    }
});

// Error handling
self.addEventListener('error', event => {
    console.error('Service Worker: Error occurred:', event.error);
});

self.addEventListener('unhandledrejection', event => {
    console.error('Service Worker: Unhandled promise rejection:', event.reason);
});

console.log('Service Worker: Loaded successfully');
