/* Yemen Code | 3-Mode Theme Controller (dark default | light | system) */
(function () {
  const STORAGE_KEY = "yc_theme_mode";
  const mq = window.matchMedia("(prefers-color-scheme: dark)");

  function getSavedMode() {
    try {
      const m = localStorage.getItem(STORAGE_KEY);
      if (m === "light" || m === "dark" || m === "system") return m;
    } catch (_e) {}
    return "dark";
  }

  function resolveTheme(mode) {
    if (mode === "system") {
      return mq.matches ? "dark" : "light";
    }
    return mode;
  }

  function applyMode(mode) {
    const resolved = resolveTheme(mode);
    document.documentElement.setAttribute("data-theme", resolved);
    document.documentElement.setAttribute("data-theme-mode", mode);
    document.querySelectorAll("[data-set-theme]").forEach((btn) => {
      const isActive = btn.getAttribute("data-set-theme") === mode;
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-pressed", String(isActive));
    });
  }

  function setMode(mode) {
    try {
      localStorage.setItem(STORAGE_KEY, mode);
    } catch (_e) {}
    applyMode(mode);
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyMode(getSavedMode());
    document.querySelectorAll("[data-set-theme]").forEach((btn) => {
      btn.addEventListener("click", function () {
        setMode(btn.getAttribute("data-set-theme"));
      });
    });
  });

  mq.addEventListener("change", function () {
    if (getSavedMode() === "system") {
      applyMode("system");
    }
  });
})();
