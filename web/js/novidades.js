/**
 * Standalone Datalog / Novidades page controller (100% CSP-compliant, no inline scripts).
 */

import { renderDatalogEntriesHtml } from "./credits.js";
import { initPhysicsBackground } from "./physics-bg.js";

function initTheme() {
  const saved = localStorage.getItem("engfisica_theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);
  return saved;
}

async function boot() {
  initTheme();
  const physicsBg = initPhysicsBackground(document.getElementById("physics-bg-canvas"));

  const themeBtn = document.getElementById("nov-theme-btn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") || "dark";
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("engfisica_theme", next);
      physicsBg?.setTheme(next);
    });
  }

  const menuBtn = document.getElementById("standalone-menu-btn");
  const navEl = document.getElementById("standalone-nav");
  if (menuBtn && navEl) {
    menuBtn.addEventListener("click", () => {
      const open = navEl.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", String(open));
    });
  }

  const anoEl = document.getElementById("nov-ano");
  if (anoEl) anoEl.textContent = String(new Date().getFullYear());

  const listEl = document.getElementById("nov-list");
  const searchEl = document.getElementById("nov-search");
  const scopeEl = document.getElementById("nov-scope");

  let entries = [];
  try {
    const res = await fetch("./data/changelog.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    entries = Array.isArray(data.entries) ? data.entries : [];
  } catch (err) {
    if (listEl) {
      listEl.innerHTML = `<div class="card"><p class="muted">Não foi possível carregar <span class="mono">changelog.json</span>: ${err.message}</p></div>`;
    }
    return;
  }

  const draw = () => {
    if (!listEl) return;
    listEl.innerHTML = renderDatalogEntriesHtml(entries, {
      query: searchEl?.value || "",
      scope: scopeEl?.value || "",
    });
  };

  searchEl?.addEventListener("input", draw);
  scopeEl?.addEventListener("change", draw);
  draw();
}

boot();
