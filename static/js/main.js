/* * MaiSQL MOOC Platform - Main Logic
 * Handles Sidebar toggle, Search filtering, and Global UI interactions
 */

document.addEventListener("DOMContentLoaded", function () {
    
    // --- 1. Sidebar Toggle Logic ---
    const sidebar = document.getElementById('sidebar');
    const content = document.getElementById('content');
    const sidebarCollapseBtn = document.getElementById('sidebarCollapse');

    if (sidebarCollapseBtn) {
        sidebarCollapseBtn.addEventListener('click', function () {
            sidebar.classList.toggle('active');
        });
    }

    // --- 2. Live Search Functionality (Client-Side) ---
    // This allows students/admins to filter tables/grids instantly
    const searchInput = document.getElementById('globalSearch');
    if (searchInput) {
        searchInput.addEventListener('keyup', function (e) {
            const term = e.target.value.toLowerCase();
            
            // Filter Course Cards
            const cards = document.querySelectorAll('.card');
            cards.forEach(card => {
                const title = card.querySelector('.card-title')?.innerText.toLowerCase() || "";
                const subtitle = card.querySelector('.card-subtitle')?.innerText.toLowerCase() || "";
                if (title.includes(term) || subtitle.includes(term)) {
                    card.parentElement.style.display = 'block'; // Assumes card is in a col div
                } else {
                    card.parentElement.style.display = 'none';
                }
            });

            // Filter Tables (Admin/Instructor views)
            const rows = document.querySelectorAll('table tbody tr');
            rows.forEach(row => {
                const text = row.innerText.toLowerCase();
                row.style.display = text.includes(term) ? '' : 'none';
            });
        });
    }

    // --- 3. Bootstrap Form Validation ---
    // Disables form submissions if there are invalid fields
    const forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // --- 4. Active Link Highlight ---
    // Highlight sidebar link based on current URL
    const currentLocation = window.location.href;
    const menuItems = document.querySelectorAll('#sidebar a');
    menuItems.forEach(item => {
        if(item.href === currentLocation){
            item.parentElement.classList.add('active');
        }
    });
});