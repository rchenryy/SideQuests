const toggleButton = document.getElementById('search-toggle');
const searchType = document.getElementById('search-type');
const searchInput = document.getElementById('search');

toggleButton.addEventListener('click', () => {
    if (searchType.value === 'events') {
        searchType.value = 'users';
        toggleButton.textContent = 'Users';
        searchInput.placeholder = 'Enter username...';
    } else {
        searchType.value = 'events';
        toggleButton.textContent = 'Events';
        searchInput.placeholder = 'Enter event name...';
    }
});
