// Runs before the page is drawn, so a dark page never flashes white first.
(() => {
  let t = null; try { t = localStorage.getItem("theme"); } catch {}
  document.documentElement.dataset.theme = t === "dark" || t === "light" ? t : matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
})();
