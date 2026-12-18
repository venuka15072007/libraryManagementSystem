document.addEventListener("DOMContentLoaded", () => {
    const navToggle = document.querySelector(".nav-toggle");
    const navLinks = document.querySelector(".nav-links");
    if (navToggle && navLinks) {
        navToggle.addEventListener("click", () => {
            const open = navLinks.classList.toggle("open");
            navToggle.setAttribute("aria-expanded", String(open));
        });
    }

    document.querySelectorAll("[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!window.confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });

    document.querySelectorAll("[data-login-form]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            const idInput = form.querySelector("input[name$='_id']");
            const password = form.querySelector("input[name='password']");
            if (!idInput.value.trim() || password.value.length < 1) {
                event.preventDefault();
                window.alert("Please enter your ID and password.");
            }
        });
    });

    document.querySelectorAll(".flash").forEach((flash) => {
        window.setTimeout(() => {
            flash.style.opacity = "0";
            flash.style.transform = "translateY(-8px)";
            flash.style.transition = "opacity .25s ease, transform .25s ease";
            window.setTimeout(() => flash.remove(), 250);
        }, 4200);
    });
});
