(() => {
    const form = document.querySelector("form[data-focus-errors]");
    if (!form) return;

    const focusError = () => {
        // A planned-service form lives inside a collapsible panel.
        const panel = form.closest("details");
        if (panel) panel.open = true;

        const error = form.querySelector(".field-errors");
        const field = error?.closest(".form-field");
        const input = field?.querySelector(
            'input:not([type="hidden"]):not([disabled]), select:not([disabled]), textarea:not([disabled])'
        );
        const target = input || form;
        target.focus({ preventScroll: true });
        (field || form).scrollIntoView({ block: "center", inline: "nearest" });
    };

    // Run after page restoration/layout, but do not steal focus on a normal
    // GET or when returning via the back/forward cache.
    window.addEventListener("pageshow", (event) => {
        if (!event.persisted) window.requestAnimationFrame(focusError);
    }, { once: true });
})();
