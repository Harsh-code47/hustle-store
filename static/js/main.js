var root = document.documentElement;

function getStoredTheme() {
    try {
        return window.localStorage.getItem("theme");
    } catch (error) {
        return null;
    }
}

function saveTheme(theme) {
    try {
        window.localStorage.setItem("theme", theme);
    } catch (error) {
        return null;
    }
    return theme;
}

function applyTheme(theme) {
    var toggle = document.getElementById("themeToggle");
    root.setAttribute("data-theme", theme);
    if (toggle) {
        toggle.setAttribute("aria-label", theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
        toggle.setAttribute("title", theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
    }
}

function setupThemeToggle() {
    var themeToggle = document.getElementById("themeToggle");
    applyTheme(getStoredTheme() || root.getAttribute("data-theme") || "light");

    if (themeToggle) {
        themeToggle.addEventListener("click", function () {
            var currentTheme = root.getAttribute("data-theme") || "light";
            var nextTheme = currentTheme === "dark" ? "light" : "dark";
            saveTheme(nextTheme);
            applyTheme(nextTheme);
        });
    }
}

function setupMobileMenu() {
    var menuToggle = document.getElementById("menuToggle");
    var siteNav = document.getElementById("siteNav");

    if (!menuToggle || !siteNav) {
        return;
    }

    menuToggle.addEventListener("click", function () {
        var isOpen = siteNav.classList.toggle("is-open");
        menuToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
        menuToggle.setAttribute("aria-label", isOpen ? "Close menu" : "Open menu");
    });

    siteNav.addEventListener("click", function (event) {
        if (event.target.tagName === "A") {
            siteNav.classList.remove("is-open");
            menuToggle.setAttribute("aria-expanded", "false");
            menuToggle.setAttribute("aria-label", "Open menu");
        }
    });
}

function setupSearchShortcut() {
    var searchInput = document.getElementById("siteSearch");

    document.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
            event.preventDefault();
            if (searchInput) {
                searchInput.focus();
                searchInput.select();
            } else {
                window.location.href = "/products/";
            }
        }
    });
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
        setupThemeToggle();
        setupMobileMenu();
        setupSearchShortcut();
    });
} else {
    setupThemeToggle();
    setupMobileMenu();
    setupSearchShortcut();
}
