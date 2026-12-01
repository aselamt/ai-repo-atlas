(() => {
  "use strict";
  // Tema düğmesi: ziyaretçi seçmediyse sistem tercihini izler (app.js ile aynı davranış).
  const root = document.documentElement;
  const btn = document.querySelector(".theme");
  if (!btn) return;
  const media = matchMedia("(prefers-color-scheme: dark)");
  const isDark = () => root.dataset.theme ? root.dataset.theme === "dark" : media.matches;
  const sync = () => btn.setAttribute("aria-pressed", String(isDark()));
  btn.addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) { /* storage unavailable */ }
    sync();
  });
  media.addEventListener("change", sync);
  sync();
})();
