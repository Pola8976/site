const themeButton = document.getElementById('theme-toggle');
const root = document.documentElement;

function showTheme(dark) {
    root.dataset.theme = dark ? 'dark' : 'light';
    themeButton.setAttribute('aria-pressed', dark);
    themeButton.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
}

showTheme(root.dataset.theme === 'dark');
themeButton.hidden = false;

themeButton.addEventListener('click', () => {
    const toggle = () => {
        showTheme(root.dataset.theme !== 'dark');
        try {
            localStorage.setItem('theme', root.dataset.theme);
        } catch {} // Keep the switch usable without storage.
    };

    if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) {
        toggle();
        return;
    }

    const button = themeButton.getBoundingClientRect();
    root.style.setProperty('--switch-x', `${button.left + button.width / 2}px`);
    root.style.setProperty('--switch-y', `${button.top + button.height / 2}px`);
    document.startViewTransition(toggle);
});
