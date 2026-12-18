/**
 * Shared Credits, Author ("Sobre o autor"), Datalog ("Novidades"), and Footers
 * aligned with https://brunohdmacedo.tech/capivatex/ across site and desktop/mobile apps.
 */

function esc(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export const AUTHOR_INFO = {
  name: "Bruno H. D. Macedo",
  bio: "Engenharia Física e mestrado em Física Aplicada · PPGFISA · Universidade Federal da Integração Latino-Americana (UNILA) · Foz do Iguaçu, Brasil",
  quote:
    "«Scientia, bonum commune generis humani, ab hominibus nata est ut universam naturam describeret: quod ab omnibus creatur, omnibus reddendum est. Docere est liberare; discere ius est, non privilegium. Ab unoquoque secundum facultates suas, unicuique secundum necessitates suas — sic et scientia.»",
  links: [
    { label: "✉ brunohdmacedo@gmail.com", href: "mailto:brunohdmacedo@gmail.com", external: false },
    { label: "🌐 brunohdmacedo.tech", href: "https://brunohdmacedo.tech/", external: true },
    { label: "🦫 Capivatech", href: "https://capivatech.github.io/", external: true },
    { label: "Lattes", href: "http://lattes.cnpq.br/7842985016416991", external: true },
    { label: "ORCID", href: "https://orcid.org/0000-0002-8152-0950", external: true },
    { label: "Google Scholar", href: "https://scholar.google.com/citations?user=zl-LdTMAAAAJ&hl=pt-BR", external: true },
    { label: "📺 YouTube @brunohdmacedo", href: "https://www.youtube.com/@brunohdmacedo", external: true },
    { label: "📸 Instagram @brunohdmacedo", href: "https://www.instagram.com/brunohdmacedo/", external: true },
    { label: "GitHub", href: "https://bit.ly/47dlUt0", external: true },
  ],
};

const SCOPE_LABELS = {
  app: "Aplicativo",
  site: "Site",
};

export function renderAuthorSectionHtml() {
  const pills = AUTHOR_INFO.links
    .map((lk) => {
      const attrs = lk.external ? 'target="_blank" rel="noopener"' : "";
      return `<li><a class="author-pill" href="${esc(lk.href)}" ${attrs}>${esc(lk.label)}</a></li>`;
    })
    .join("");

  return `
    <div class="author-card">
      <div class="author-avatar-wrap">
        <img
          class="author-avatar"
          src="./icons/autor.png"
          width="128"
          height="128"
          alt="Foto de Bruno H. D. Macedo (a mesma do GitHub)"
          loading="lazy"
        />
        <div class="author-avatar-fallback hidden" aria-hidden="true">BM</div>
      </div>
      <div class="author-meta">
        <h3 class="author-name">${esc(AUTHOR_INFO.name)}</h3>
        <p class="author-bio">${esc(AUTHOR_INFO.bio)}</p>
        <ul class="author-links" aria-label="Contato e redes">${pills}</ul>
      </div>
      <blockquote class="author-quote" lang="la">
        <p>${esc(AUTHOR_INFO.quote)}</p>
        <footer>— ${esc(AUTHOR_INFO.name)}</footer>
      </blockquote>
    </div>
  `;
}

export function bindAuthorAvatarFallbacks(rootEl) {
  if (!rootEl) return;
  rootEl.querySelectorAll(".author-avatar").forEach((img) => {
    img.addEventListener("error", () => {
      img.classList.add("hidden");
      const fb = img.parentElement?.querySelector(".author-avatar-fallback");
      if (fb) fb.classList.remove("hidden");
    });
  });
}

export function renderDatalogEntriesHtml(entries, { limit = 0, query = "", scope = "" } = {}) {
  const q = String(query || "").trim().toLowerCase();
  const sc = String(scope || "").trim().toLowerCase();

  let filtered = Array.isArray(entries) ? entries.slice() : [];
  if (sc) {
    filtered = filtered.filter((e) => Array.isArray(e.scopes) && e.scopes.includes(sc));
  }
  if (q) {
    filtered = filtered.filter((e) => {
      const hay = [e.version, e.date, e.title, ...(e.items || [])].join(" ").toLowerCase();
      return hay.includes(q);
    });
  }
  if (limit > 0) {
    filtered = filtered.slice(0, limit);
  }

  if (!filtered.length) {
    return `<div class="card"><p class="muted" style="margin:0;">Nenhuma atualização encontrada com esse filtro.</p></div>`;
  }

  return filtered
    .map((entry) => {
      const chips = (entry.scopes || [])
        .map((s) => `<span class="datalog-scope-chip">${esc(SCOPE_LABELS[s] || s)}</span>`)
        .join("");
      const bullets = (entry.items || []).map((it) => `<li>${esc(it)}</li>`).join("");
      return `
        <article class="datalog-entry">
          <div class="datalog-entry-head">
            <h3>
              <span class="datalog-tag">${esc(entry.version)}</span>
              <span>${esc(entry.title)}</span>
            </h3>
            <time class="datalog-date mono" datetime="${esc(entry.date)}">${esc(entry.date)}</time>
          </div>
          <div class="datalog-scopes">${chips}</div>
          <ul class="datalog-items">${bullets}</ul>
        </article>
      `;
    })
    .join("");
}

export function renderSiteFooterHtml() {
  const year = new Date().getFullYear();
  return `
    <footer class="site-footer" id="site-footer">
      <div class="site-footer-grid">
        <div class="site-footer-brand">
          <div class="site-footer-brandline">
            <div class="brand-logo" style="width:32px;height:32px;">
              <svg width="19" height="19" viewBox="0 0 64 64" fill="none" aria-hidden="true">
                <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#38bdf8" stroke-width="4" transform="rotate(30 32 32)"/>
                <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#818cf8" stroke-width="4" transform="rotate(-30 32 32)"/>
                <circle cx="32" cy="32" r="5" fill="#38bdf8"/>
              </svg>
            </div>
            <strong>EngFísica Brasil</strong>
          </div>
          <p class="site-footer-tagline">
            Plataforma de Engenharia Física livre, offline e multiplataforma (Windows, macOS, Linux, iOS, Android e navegador). Sem telemetria.
          </p>
          <div class="site-footer-eq" aria-hidden="true">
            <em>e</em><sup><em>i</em>π</sup> + 1 = 0
          </div>
        </div>

        <nav class="site-footer-col" aria-label="Rodapé: o programa">
          <h4>Programa</h4>
          <ul>
            <li><a href="#downloads">⬇️ Downloads (Win, Mac, Linux)</a></li>
            <li><a href="https://github.com/brunohdmacedo/engfisica/releases" target="_blank" rel="noopener">GitHub Releases</a></li>
            <li><a href="#novidades">Novidades (Datalog)</a></li>
            <li><a href="#autor">Sobre o autor</a></li>
            <li><button type="button" class="footer-link-btn" data-open-install="1">Instalar offline &amp; aviso macOS</button></li>
            <li><button type="button" class="footer-link-btn" data-open-about="credits">Créditos e licença</button></li>
          </ul>
        </nav>

        <nav class="site-footer-col" aria-label="Rodapé: projeto">
          <h4>Projeto</h4>
          <ul>
            <li><a href="https://github.com/brunohdmacedo/engfisica" target="_blank" rel="noopener">Código no GitHub</a></li>
            <li><a href="./novidades.html">Novidades (histórico completo)</a></li>
            <li><button type="button" class="footer-link-btn" data-open-about="datalog">Abrir Datalog no app</button></li>
            <li><a href="./data/changelog.json" target="_blank" rel="noopener">Fonte changelog.json</a></li>
            <li><a href="./privacidade.html">Política de Privacidade</a></li>
            <li><a href="./termos.html">Termos de Serviço</a></li>
            <li><a href="https://www.gnu.org/licenses/agpl-3.0.html" target="_blank" rel="noopener">Licença AGPL-3.0</a></li>
          </ul>
        </nav>

        <nav class="site-footer-col" aria-label="Rodapé: autor e contato">
          <h4>Autor e contato</h4>
          <ul>
            <li><a href="https://brunohdmacedo.tech/" target="_blank" rel="noopener">brunohdmacedo.tech</a></li>
            <li><a href="https://capivatech.github.io/" target="_blank" rel="noopener">capivatech.github.io</a></li>
            <li><a href="mailto:brunohdmacedo@gmail.com">brunohdmacedo@gmail.com</a></li>
            <li>
              <a href="http://lattes.cnpq.br/7842985016416991" target="_blank" rel="noopener">Lattes</a>
              ·
              <a href="https://orcid.org/0000-0002-8152-0950" target="_blank" rel="noopener">ORCID</a>
            </li>
            <li>
              <a href="https://www.youtube.com/@brunohdmacedo" target="_blank" rel="noopener">YouTube</a>
              ·
              <a href="https://www.instagram.com/brunohdmacedo/" target="_blank" rel="noopener">Instagram @brunohdmacedo</a>
            </li>
            <li>
              <a href="https://scholar.google.com/citations?user=zl-LdTMAAAAJ&hl=pt-BR" target="_blank" rel="noopener">Google Scholar</a>
              ·
              <a href="https://bit.ly/47dlUt0" target="_blank" rel="noopener">GitHub</a>
            </li>
          </ul>
        </nav>
      </div>

      <div class="site-footer-legal">
        <span>
          © ${year}
          <a href="https://capivatech.github.io/" target="_blank" rel="noopener">Capivatech</a>
          por
          <a href="https://brunohdmacedo.tech/" target="_blank" rel="noopener">Bruno H. D. Macedo</a>.
          Código livre sob AGPL-3.0.
        </span>
        <span>
          EngFísica Brasil ·
          <a href="./novidades.html">novidades / datalog</a> ·
          <button type="button" class="footer-inline-btn" data-open-about="author">sobre o autor</button> ·
          aplicativo e site
        </span>
      </div>
    </footer>
  `;
}

export function renderAppFooterHtml(latestVersion = "v1.5") {
  const year = new Date().getFullYear();
  return `
    <footer class="app-footer" aria-label="Créditos e informações do aplicativo">
      <div class="app-footer-left">
        <span>
          © ${year}
          <a href="https://capivatech.github.io/" target="_blank" rel="noopener">Capivatech</a>
          por
          <a href="https://brunohdmacedo.tech/" target="_blank" rel="noopener">Bruno H. D. Macedo</a>
          · Código livre sob AGPL-3.0
        </span>
        <span class="app-footer-eq" aria-hidden="true">· <em>e</em><sup><em>i</em>π</sup> + 1 = 0</span>
      </div>
      <div class="app-footer-actions">
        <button type="button" class="app-footer-btn" id="app-footer-datalog">📋 Datalog (${esc(latestVersion)})</button>
        <button type="button" class="app-footer-btn" id="app-footer-author">👤 Sobre o autor</button>
        <button type="button" class="app-footer-btn" id="app-footer-credits">🏆 Créditos</button>
        <button type="button" class="app-footer-btn" id="app-footer-install">⬇️ Downloads (Win · Mac · Linux)</button>
        <a class="app-footer-btn" href="./privacidade.html">🔒 Privacidade</a>
        <a class="app-footer-btn" href="./termos.html">📜 Termos</a>
      </div>
    </footer>
  `;
}

export function openAboutCreditsModal(modalEl, modalBackdrop, { changelog, initialTab = "author", onClose, onOpenInstall }) {
  const entries = changelog?.entries || [];
  let activeTab = initialTab || "author";
  let query = "";
  let scope = "";

  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.classList.add("app-modal-wide");

  const closeClean = () => {
    modalEl.classList.remove("app-modal-wide");
    if (onClose) onClose();
  };

  function draw() {
    modalEl.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
        <div>
          <h3 style="margin:0;">EngFísica Brasil — Sobre, Créditos & Datalog</h3>
          <div class="small muted">Aplicativo offline para Windows, macOS, Linux, mobile e navegador</div>
        </div>
        <button type="button" class="btn btn-icon" id="about-modal-close" aria-label="Fechar">✕</button>
      </div>

      <div class="tabs-bar" role="tablist">
        <button type="button" class="tab-btn ${activeTab === "author" ? "active" : ""}" data-about-tab="author">👤 Sobre o autor</button>
        <button type="button" class="tab-btn ${activeTab === "datalog" ? "active" : ""}" data-about-tab="datalog">📋 Datalog / Novidades</button>
        <button type="button" class="tab-btn ${activeTab === "credits" ? "active" : ""}" data-about-tab="credits">🏆 Créditos & Plataformas</button>
      </div>

      <div id="about-tab-body">
        ${
          activeTab === "author"
            ? renderAuthorSectionHtml()
            : activeTab === "datalog"
            ? `
              <div class="datalog-bar" style="margin-bottom:14px;">
                <input type="search" id="modal-datalog-search" class="input" value="${esc(query)}" placeholder="Buscar no Datalog (Pomodoro, Linux, UNILA...)" />
                <select id="modal-datalog-scope" class="select" style="max-width:170px;">
                  <option value="" ${scope === "" ? "selected" : ""}>Tudo</option>
                  <option value="app" ${scope === "app" ? "selected" : ""}>Aplicativo</option>
                  <option value="site" ${scope === "site" ? "selected" : ""}>Site</option>
                </select>
              </div>
              <div id="modal-datalog-list" class="datalog-timeline" style="max-height:48vh;overflow-y:auto;padding-right:6px;">
                ${renderDatalogEntriesHtml(entries, { query, scope })}
              </div>
              <div style="margin-top:12px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                <span class="small muted">Fonte única: <a href="./data/changelog.json" target="_blank" rel="noopener" class="mono">changelog.json</a></span>
                <a href="./novidades.html" class="btn btn-sm">Abrir página completa de novidades →</a>
              </div>
            `
            : `
              <div style="display:flex;flex-direction:column;gap:12px;">
                <div class="card" style="padding:14px;">
                  <strong>🦫 Capivatech · EngFísica Brasil</strong>
                  <p class="small muted" style="margin:6px 0 0;">
                    Criado e mantido por <strong>Bruno H. D. Macedo</strong> (Engenharia Física e mestrado em Física Aplicada · PPGFISA · UNILA · Foz do Iguaçu, Brasil).
                    Software livre sob licença <strong>AGPL-3.0</strong>, sem telemetria e com armazenamento local/offline-first.
                  </p>
                </div>
                <div class="platform-cards" style="grid-template-columns:repeat(auto-fit,minmax(160px,1fr));">
                  <div class="card" style="padding:12px;">
                    <strong>🪟 Windows 11</strong>
                    <div class="small muted" style="margin-top:4px;">Executável <span class="mono">EngFisicaBrasil.exe</span> com SQLite local em <span class="mono">%APPDATA%</span>.</div>
                  </div>
                  <div class="card" style="padding:12px;">
                    <strong>🍏 macOS</strong>
                    <div class="small muted" style="margin-top:4px;">Bundle <span class="mono">EngFisicaBrasil.app</span> / <span class="mono">.dmg</span> ou <span class="mono">Abrir_EngFisica_macOS.command</span>.</div>
                  </div>
                  <div class="card" style="padding:12px;">
                    <strong>🐧 Linux</strong>
                    <div class="small muted" style="margin-top:4px;">Binário standalone, pacote <span class="mono">.deb</span>, <span class="mono">.tar.gz</span> e <span class="mono">Abrir_EngFisica_Linux.sh</span>.</div>
                  </div>
                </div>
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                  <span class="small muted"><em>e</em><sup><em>i</em>π</sup> + 1 = 0 · <a href="./privacidade.html">Privacidade</a> · <a href="./termos.html">Termos de Serviço</a></span>
                  <button type="button" class="btn btn-primary btn-sm" id="about-open-install-btn">📲 Ver guia de instalação offline</button>
                </div>
              </div>
            `
        }
      </div>
    `;

    bindAuthorAvatarFallbacks(modalEl);
    modalEl.querySelector("#about-modal-close")?.addEventListener("click", closeClean);
    modalEl.querySelectorAll("[data-about-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.aboutTab;
        draw();
      });
    });

    if (activeTab === "datalog") {
      const sInp = modalEl.querySelector("#modal-datalog-search");
      const scSel = modalEl.querySelector("#modal-datalog-scope");
      const listEl = modalEl.querySelector("#modal-datalog-list");
      const updateList = () => {
        query = sInp?.value || "";
        scope = scSel?.value || "";
        if (listEl) listEl.innerHTML = renderDatalogEntriesHtml(entries, { query, scope });
      };
      sInp?.addEventListener("input", updateList);
      scSel?.addEventListener("change", updateList);
    }

    modalEl.querySelector("#about-open-install-btn")?.addEventListener("click", () => {
      modalEl.classList.remove("app-modal-wide");
      if (onOpenInstall) onOpenInstall();
    });
  }

  draw();
}
