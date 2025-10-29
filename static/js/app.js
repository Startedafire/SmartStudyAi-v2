// SmartStudy AI Dashboard JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the dashboard
    initializeDashboard();
    
    // Load stats data
    loadStats();
});

function initializeDashboard() {
    // Add click handlers for feature cards
    const featureCards = document.querySelectorAll('.feature-card');
    featureCards.forEach(card => {
        card.addEventListener('click', function() {
            // Add a subtle animation when clicked
            this.style.transform = 'scale(0.98)';
            setTimeout(() => {
                this.style.transform = 'translateY(-2px)';
            }, 100);
            
            // Navigate to the appropriate route
            const route = this.getAttribute('data-route');
            if (route) {
                setTimeout(() => {
                    window.location.href = `/${route}`;
                }, 150);
            }
        });
    });

    // Add hover effects for streak days
    const streakDays = document.querySelectorAll('.streak-day');
    streakDays.forEach(day => {
        day.addEventListener('mouseenter', function() {
            if (!this.classList.contains('completed')) {
                this.classList.add('border-gray-400');
            }
        });
        
        day.addEventListener('mouseleave', function() {
            if (!this.classList.contains('completed')) {
                this.classList.remove('border-gray-400');
            }
        });
    });
}

async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();
        
        // Update the stats on the dashboard
        document.getElementById('streak-days').textContent = stats.streak_days;
        document.getElementById('study-hours').textContent = stats.total_study_hours;
        document.getElementById('completed-quizzes').textContent = stats.completed_quizzes;
        document.getElementById('notes-created').textContent = stats.notes_created;
        
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

// Navigation helper functions
function navigateToScreen(screen) {
    const routes = {
        'home': '/',
        'notes': '/notes',
        'quiz': '/quiz',
        'stats': '/statistics'
    };
    
    if (routes[screen]) {
        window.location.href = routes[screen];
    }
}

// Utility functions
function showNotification(message, type = 'info') {
    // Create a simple notification system
    const notification = document.createElement('div');
    notification.className = `fixed top-24 right-4 p-4 rounded-lg shadow-lg z-50 ${
        type === 'success' ? 'bg-green-100 text-green-800 border border-green-200' :
        type === 'error' ? 'bg-red-100 text-red-800 border border-red-200' :
        'bg-blue-100 text-blue-800 border border-blue-200'
    }`;
    
    // Add icon based on type
    const iconClass = type === 'success' ? 'check-circle' : type === 'error' ? 'x-circle' : 'info';
    notification.innerHTML = `
        <div class="flex items-center gap-2">
            <i data-lucide="${iconClass}" class="w-4 h-4"></i>
            <span>${message}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    // Initialize Lucide icons for the notification
    if (window.lucide) {
        lucide.createIcons();
    }
    
    // If it's a success notification, trigger the notification bell
    if (type === 'success' && message.includes('Quiz generated')) {
        const notificationDot = document.getElementById('notificationDot');
        if (notificationDot) {
            notificationDot.classList.add('opacity-100');
        }
    }
    
    // Add general notifications to the bell dropdown (for non-quiz notifications)
    if (type === 'error' && !message.includes('Quiz')) {
        if (window.addNotification) {
            window.addNotification('Error', message, 'error');
        }
    }
    
    // Remove after 3 seconds
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Export functions for use in other scripts
window.SmartStudyAI = {
    navigateToScreen,
    showNotification,
    loadStats
};