/* Theme management for Opti UI */

function toggleTheme() {
    const html = document.documentElement;
    const isDark = html.classList.toggle('dark');
    
    // Store preference in localStorage
    localStorage.setItem('color-theme', isDark ? 'dark' : 'light');
    
    // Update meta tag for better iOS support
    const metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (metaThemeColor) {
        metaThemeColor.setAttribute('content', isDark ? '#0f172a' : '#ffffff');
    }
}

// Initialize theme on page load
function initTheme() {
    const storedTheme = localStorage.getItem('color-theme');
    const html = document.documentElement;
    
    if (storedTheme === 'dark' || 
        (!storedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
        html.classList.add('dark');
    } else {
        html.classList.remove('dark');
    }
    
    // Update meta tag
    const metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (metaThemeColor) {
        const isDark = html.classList.contains('dark');
        metaThemeColor.setAttribute('content', isDark ? '#0f172a' : '#ffffff');
    }
}

// Listen for system theme changes
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
    const html = document.documentElement;
    if (!localStorage.getItem('color-theme')) {
        if (e.matches) {
            html.classList.add('dark');
        } else {
            html.classList.remove('dark');
        }
    }
});

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', initTheme);

// Expose globally for HTML onclick attributes
window.toggleTheme = toggleTheme;