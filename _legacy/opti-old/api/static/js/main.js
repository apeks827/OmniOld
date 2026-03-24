/* Main JavaScript for Opti UI */

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    console.log('Opti UI initialized');
    
    // Initialize drag and drop
    initDragAndDrop();
    
    // Initialize mobile menu
    initMobileMenu();
    
    // Initialize keyboard shortcuts
    initKeyboardShortcuts();
});

// Mobile menu toggle
function initMobileMenu() {
    const menuButton = document.querySelector('[data-mobile-menu-toggle]');
    const sidebar = document.getElementById('sidebar-mobile');
    
    if (menuButton && sidebar) {
        menuButton.addEventListener('click', () => {
            sidebar.classList.toggle('-translate-x-full');
        });
    }
}

// Keyboard shortcuts
function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Ctrl/Cmd + K for quick task capture
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const quickInput = document.querySelector('input[name="title"]');
            if (quickInput) quickInput.focus();
        }
        
        // Escape to close modals
        if (e.key === 'Escape') {
            const modal = document.querySelector('.modal-backdrop');
            if (modal) modal.classList.add('hidden');
        }
    });
}

// Drag and drop functionality
function initDragAndDrop() {
    let draggedElement = null;
    
    // Task items draggable
    document.addEventListener('dragstart', (e) => {
        if (e.target.draggable) {
            draggedElement = e.target;
            e.target.classList.add('dragging');
            e.dataTransfer.effectAllowed = 'move';
        }
    });
    
    document.addEventListener('dragend', (e) => {
        if (e.target.draggable) {
            e.target.classList.remove('dragging');
            draggedElement = null;
        }
    });
    
    // Drop zones
    document.addEventListener('dragover', (e) => {
        const dropZone = e.target.closest('.drop-zone');
        if (dropZone && draggedElement) {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        }
    });
    
    document.addEventListener('dragleave', (e) => {
        const dropZone = e.target.closest('.drop-zone');
        if (dropZone) {
            dropZone.classList.remove('drag-over');
        }
    });
    
    document.addEventListener('drop', (e) => {
        const dropZone = e.target.closest('.drop-zone');
        if (dropZone && draggedElement) {
            e.preventDefault();
            dropZone.classList.remove('drag-over');
            
            // Handle the drop - send HTMX request to update
            console.log('Task dropped into slot');
            // TODO: Implement actual API call via HTMX
        }
    });
}

// Utility: Show toast notification
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `fixed bottom-4 right-4 px-6 py-3 rounded-lg shadow-lg z-50 ${
        type === 'success' ? 'bg-green-500' :
        type === 'error' ? 'bg-red-500' :
        type === 'warning' ? 'bg-yellow-500' :
        'bg-indigo-500'
    } text-white`;
    toast.textContent = message;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Utility: Format date
function formatDate(date) {
    return new Intl.DateTimeFormat('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    }).format(new Date(date));
}

// Utility: Format time
function formatTime(time) {
    return new Intl.DateTimeFormat('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
    }).format(new Date(time));
}

// Export utilities
window.opti = {
    showToast,
    formatDate,
    formatTime
};