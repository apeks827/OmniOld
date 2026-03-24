/* HTMX utility functions and global handlers */

// Global HTMX configuration
document.body.addEventListener('htmx:configRequest', function(evt) {
    // Add CSRF token if available
    const tokenMeta = document.querySelector('meta[name="csrf-token"]');
    if (tokenMeta) {
        evt.detail.headers['X-CSRF-Token'] = tokenMeta.getAttribute('content');
    }
});

// Show loading indicator
document.body.addEventListener('htmx:beforeRequest', function(evt) {
    const indicator = document.createElement('div');
    indicator.id = 'htmx-indicator';
    indicator.className = 'fixed top-4 right-4 z-50';
    indicator.innerHTML = `
        <div class="bg-white dark:bg-gray-800 shadow-lg rounded-lg px-4 py-2 flex items-center gap-2">
            <svg class="animate-spin h-5 w-5 text-indigo-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
            </svg>
            <span class="text-sm">Loading...</span>
        </div>
    `;
    
    // Only add if not already मौजूद
    if (!document.getElementById('htmx-indicator')) {
        document.body.appendChild(indicator);
    }
});

// Hide loading indicator
document.body.addEventListener('htmx:afterRequest', function(evt) {
    const indicator = document.getElementById('htmx-indicator');
    if (indicator) {
        indicator.remove();
    }
});

// Handle errors
document.body.addEventListener('htmx:responseError', function(evt) {
    console.error('HTMX request failed:', evt.detail);
    
    // Show error toast if utility exists
    if (window.opti && window.opti.showToast) {
        window.opti.showToast('An error occurred. Please try again.', 'error');
    }
});

// Re-initialize dynamic content after swap
document.body.addEventListener('htmx:afterSwap', function(evt) {
    // Re-initialize drag and drop if new content contains draggable elements
    if (evt.detail.target.querySelector('[draggable="true"]')) {
        if (window.initDragAndDrop) {
            window.initDragAndDrop();
        }
    }
    
    // Re-initialize any tooltips or other dynamic behaviors
    console.log('HTMX content swapped, re-initializing components');
});

// Handle form validation errors
document.body.addEventListener('htmx:validation:validate', function(evt) {
    const form = evt.target.closest('form');
    if (form) {
        const invalidInputs = form.querySelectorAll(':invalid');
        invalidInputs.forEach(input => {
            input.classList.add('border-red-500', 'ring-red-500');
        });
    }
});

// Custom event for successful operations
document.body.addEventListener('htmx:afterSwap', function(evt) {
    if (evt.detail.xhr.status === 200) {
        // Check for custom success headers
        const successMessage = evt.detail.xhr.getResponseHeader('X-Success-Message');
        if (successMessage && window.opti && window.opti.showToast) {
            window.opti.showToast(successMessage, 'success');
        }
    }
});

// Enable boost for all links with data-boost attribute
document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('a[data-boost]').forEach(link => {
        link.setAttribute('hx-boost', 'true');
    });
});