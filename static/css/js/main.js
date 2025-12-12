// static/js/main.js
document.addEventListener('DOMContentLoaded', function() {
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s';
            setTimeout(function() {
                alert.remove();
            }, 500);
        }, 5000);
    });
    
    // Add confirmation for removing items from wishlist
    const removeButtons = document.querySelectorAll('form[action*="/wishlist/remove/"]');
    removeButtons.forEach(function(button) {
        button.addEventListener('submit', function(e) {
            if (!confirm('Are you sure you want to remove this event from your wishlist?')) {
                e.preventDefault();
            }
        });
    });
    
    // Set minimum date for event creation to today
    const dateInput = document.getElementById('date');
    if (dateInput) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.setAttribute('min', today);
    }
});