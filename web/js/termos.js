import { initPhysicsBackground } from "./physics-bg.js";

function boot() {
  const saved = localStorage.getItem("engfisica_theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);
  const physicsBg = initPhysicsBackground(document.getElementById("physics-bg-canvas"));

  document.getElementById("termos-theme-btn")?.addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") || "dark";
    const next = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("engfisica_theme", next);
    physicsBg?.setTheme(next);
  });

  const menuBtn = document.getElementById("standalone-menu-btn");
  const navEl = document.getElementById("standalone-nav");
  if (menuBtn && navEl) {
    menuBtn.addEventListener("click", () => {
      const open = navEl.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
  }

  const ano = document.getElementById("termos-ano");
  if (ano) ano.textContent = String(new Date().getFullYear());
}

boot();
