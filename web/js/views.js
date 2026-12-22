/**
 * All main page views:
 * - renderAuthView (with Google OAuth 2.0 + PKCE + Calendar linkage)
 * - renderDashboardView
 * - renderCurriculumView
 * - renderScheduleView (with 1-click server Google Calendar sync)
 * - renderUniversitiesView
 * - renderProfileView (with Google linkage, revocation & session security)
 */

import { buildGoogleCalendarEventUrl, downloadIcsFile } from "./calendar.js";
import { bindAuthorAvatarFallbacks, renderAuthorSectionHtml, renderDatalogEntriesHtml, renderSiteFooterHtml } from "./credits.js";
import { STATUS_LABELS } from "./graph.js";
import { computeStudyStats, formatMinutesHuman } from "./pomodoro.js";
import { DAYS_PT, DAYS_SHORT, suggestFullWeekStudyPlan, toMinutes } from "./scheduler.js";
import { bindSocialCarousels, renderSocialCarouselsHtml } from "./social-carousel.js";

function esc(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escAttr(str) {
  return esc(str).replace(/'/g, "&#39;");
}

const GOOGLE_G_SVG = `
<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
  <path fill="#4285F4" d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"/>
  <path fill="#34A853" d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"/>
  <path fill="#FBBC05" d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"/>
  <path fill="#EA4335" d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"/>
</svg>
`;

/* ============================================================================
   1. AUTH VIEW
============================================================================ */
export function renderAuthView(container, ctx) {
  const { universities, changelog, socialFeed, ui, googleStatus, oauthError, bgModeLabel, onCycleBgMode, onNavigate, onLogin, onRegister, onDemoLogin, onGoogleStart, onOpenGoogleConfig, onInstallPwa, onOpenAboutModal, onOpenVideo, onOpenInstagram, onToggleTheme } = ctx;
  const mode = ui.authTab || "login";
  const gConfigured = Boolean(googleStatus?.configured);
  const changelogEntries = changelog?.entries || [];
  const latestVersion = changelogEntries[0]?.version || "v1.11";

  container.innerHTML = `
    <div class="auth-site-wrap">
    <header class="novidades-topbar site-topbar">
      <div class="novidades-topbar-inner" style="max-width:1360px;">
        <a href="./" class="brand-box" style="padding:0;text-decoration:none;color:inherit;">
          <div class="brand-logo">
            <svg width="22" height="22" viewBox="0 0 64 64" fill="none" aria-hidden="true">
              <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#38bdf8" stroke-width="4" transform="rotate(30 32 32)"/>
              <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#818cf8" stroke-width="4" transform="rotate(-30 32 32)"/>
              <circle cx="32" cy="32" r="5" fill="#38bdf8"/>
            </svg>
          </div>
          <div>
            <div class="brand-title">EngFísica Brasil</div>
            <div class="brand-sub">Plataforma Nacional &amp; Global</div>
          </div>
        </a>
        <button type="button" class="btn btn-sm mobile-menu-toggle" id="auth-menu-btn" aria-expanded="false" aria-controls="auth-site-nav" aria-label="Abrir menu de navegação">☰ Menu</button>
        <nav class="novidades-nav" id="auth-site-nav" aria-label="Navegação principal do site">
          <button type="button" class="btn btn-sm" id="top-open-map">🗺️ Brasil</button>
          <button type="button" class="btn btn-sm" id="top-open-world">🌍 Mundo</button>
          <button type="button" class="btn btn-sm" id="top-open-stats">📈 Dados</button>
          <a href="#downloads" class="btn btn-sm btn-primary">⬇️ Downloads</a>
          <a href="./novidades.html" class="btn btn-sm">📋 Datalog</a>
          <a href="#autor" class="btn btn-sm">👤 Autor</a>
          <a href="./privacidade.html" class="btn btn-sm">🔒 Privacidade</a>
          <a href="./termos.html" class="btn btn-sm">📜 Termos</a>
          <a href="https://brunohdmacedo.tech/" class="btn btn-sm" target="_blank" rel="noopener">🏠 Site do autor</a>
          <a href="https://brunohdmacedo.tech/brumare/" class="btn btn-sm" target="_blank" rel="noopener">🐙 BrUMaRe</a>
          <a href="https://brunohdmacedo.tech/capivatex/" class="btn btn-sm" target="_blank" rel="noopener">✒️ CapivaTeX</a>
          <button type="button" class="btn btn-sm" id="auth-bg-btn" title="Alternar fundo dinâmico de Engenharia Física">⚛️ ${esc(bgModeLabel || "Dinâmico")}</button>
          <button type="button" class="btn btn-sm" id="auth-theme-btn">🌓 Tema</button>
        </nav>
      </div>
    </header>
    <div class="auth-page">
      <section class="auth-hero">
        <div>
          <span class="badge badge-in_progress" style="margin-bottom:10px;">Windows · macOS · Linux · Web/PWA Offline · 11 Universidades</span>
          <h1>Grade, pré-requisitos, Pomodoro de estudos e Google Agenda para Engenharia Física.</h1>
          <p class="muted" style="font-size:1rem;margin-top:10px;max-width:560px;">
            Organize as disciplinas já cursadas, em andamento e pendentes, registre seu tempo real de estudo no Pomodoro integrado, navegue pelo diagrama dinâmico e use 100% offline no Windows, macOS, Linux, iPhone e Android.
          </p>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px;">
            <button type="button" class="btn btn-primary btn-sm" id="auth-open-map">🗺️ Mapa do Brasil</button>
            <button type="button" class="btn btn-sm" id="auth-open-world">🌍 Mapa Mundi</button>
            <button type="button" class="btn btn-sm" id="auth-open-stats">📈 Dados &amp; Egressos</button>
            <a href="#downloads" class="btn btn-sm">⬇️ Baixar App (Win · Mac · Linux)</a>
          </div>
        </div>

        <div class="auth-hero-highlights">
          <div class="auth-feature">
            <strong>🏛️ Grades do Brasil Todo</strong>
            <span class="small muted">UFSCar, USP EEL, UNICAMP, UFRGS, UNILA (matriz oficial + 5 Quadros), UFLA, UFVJM, UFG, UFMS, UEMS e UFOPA.</span>
          </div>
          <div class="auth-feature">
            <strong>⏱️ Pomodoro & Tempo de Estudo</strong>
            <span class="small muted">Cronômetro por disciplina, alertas offline, registro automático/manual e estatísticas semanais.</span>
          </div>
          <div class="auth-feature">
            <strong>💻 Windows, macOS & Linux</strong>
            <span class="small muted">Aplicativo desktop nativo offline (.exe, .app/.dmg, .deb/.tar.gz) e PWA instalável sem telemetria.</span>
          </div>
          <div class="auth-feature">
            <strong>🕸️ Diagrama & Google Agenda</strong>
            <span class="small muted">Grafo interativo com caminho crítico, login seguro OAuth 2.0 + PKCE e exportação .ics offline.</span>
          </div>
        </div>
      </section>

      <section class="auth-panel-wrap">
        <div class="auth-card">
          ${
            oauthError
              ? `<div class="oauth-alert">⚠️ Autenticação Google não concluída: <strong>${esc(oauthError)}</strong>. Tente novamente ou use e-mail e senha.</div>`
              : ""
          }

          <!-- Login Unificado com Google + Vinculação Automática -->
          <div class="google-auth-box">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;">
              <strong style="font-size:0.9rem;">Acesso Rápido e Vinculado</strong>
              <span class="badge ${gConfigured ? "badge-completed" : "badge-available"}" style="font-size:0.7rem;">
                ${gConfigured ? "🔒 OAuth 2.0 + PKCE Ativo" : "⚙️ Requer Client ID/Secret"}
              </span>
            </div>

            <button type="button" id="btn-google-login" class="btn btn-google">
              ${GOOGLE_G_SVG}
              <span>Continuar com Google</span>
            </button>

            <label class="google-cal-toggle">
              <input type="checkbox" id="chk-google-cal" checked />
              <span>Já vincular meu <strong>Google Agenda</strong> para sincronizar aulas e horários de estudo em 1 clique</span>
            </label>

            <div class="security-chips">
              <span class="security-chip">✓ PKCE S256</span>
              <span class="security-chip">✓ Cookie HttpOnly</span>
              <span class="security-chip">✓ Token Criptografado</span>
              <span class="security-chip">✓ Revogável</span>
            </div>

            <div style="margin-top:10px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;">
              <span class="small muted">${gConfigured ? `ID ativo: <span class="mono">${esc(googleStatus.clientIdHint)}</span>` : "Configure suas credenciais OAuth locais em 2 minutos"}</span>
              <button type="button" class="btn btn-sm" id="btn-google-setup">${gConfigured ? "⚙️ Credenciais" : "⚙️ Configurar Google OAuth"}</button>
            </div>
          </div>

          <div class="auth-divider">ou entre com e-mail e senha</div>

          <div class="auth-tabs">
            <button class="auth-tab ${mode === "login" ? "active" : ""}" data-auth-tab="login">Entrar</button>
            <button class="auth-tab ${mode === "register" ? "active" : ""}" data-auth-tab="register">Criar Conta</button>
          </div>

          ${
            mode === "login"
              ? `
            <form id="login-form" class="form-grid">
              <div class="field">
                <label for="login-email">E-mail acadêmico ou pessoal</label>
                <input id="login-email" type="email" class="input" required placeholder="voce@universidade.br" autocomplete="email" />
              </div>
              <div class="field">
                <label for="login-password">Senha</label>
                <input id="login-password" type="password" class="input" required placeholder="Sua senha" autocomplete="current-password" />
              </div>
              <div id="auth-error" class="small" style="color:var(--danger);display:none;"></div>
              <button type="submit" class="btn btn-primary" style="width:100%;margin-top:4px;">Entrar na Plataforma</button>
            </form>
          `
              : `
            <form id="register-form" class="form-grid">
              <div class="field">
                <label for="reg-name">Nome completo</label>
                <input id="reg-name" type="text" class="input" required placeholder="Ex: Lucas Oliveira" autocomplete="name" />
              </div>
              <div class="field">
                <label for="reg-email">E-mail</label>
                <input id="reg-email" type="email" class="input" required placeholder="lucas@ufscar.br" autocomplete="email" />
              </div>
              <div class="field">
                <label for="reg-password">Senha (mínimo 8 caracteres)</label>
                <input id="reg-password" type="password" class="input" required minlength="8" placeholder="Crie uma senha forte" autocomplete="new-password" />
                <div class="pw-meter"><div id="pw-meter-fill" class="pw-meter-fill" style="width:0%;background:var(--danger);"></div></div>
                <div id="pw-meter-label" class="small muted" style="font-size:0.74rem;margin-top:3px;">Use letras, números e símbolos</div>
              </div>
              <div class="field">
                <label for="reg-univ">Sua Universidade</label>
                <select id="reg-univ" class="select">
                  ${universities.map((u) => `<option value="${u.id}">${esc(u.acronym)} — ${esc(u.city)}/${esc(u.state)}</option>`).join("")}
                </select>
              </div>
              <div class="form-row-2">
                <div class="field">
                  <label for="reg-period">Período atual</label>
                  <select id="reg-period" class="select">
                    ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}">${i + 1}º Período</option>`).join("")}
                  </select>
                </div>
                <div class="field">
                  <label for="reg-emphasis">Ênfase / Interesse</label>
                  <input id="reg-emphasis" type="text" class="input" value="Materiais / Instrumentação" />
                </div>
              </div>
              <div id="auth-error" class="small" style="color:var(--danger);display:none;"></div>
              <button type="submit" class="btn btn-primary" style="width:100%;margin-top:4px;">Criar Conta Segura</button>
            </form>
          `
          }

          <div class="demo-box">
            <div class="small muted" style="margin-bottom:8px;">Quer explorar agora sem configurar nada?</div>
            <button id="btn-demo-login" class="btn" style="width:100%;">
              🚀 Entrar com Conta Demo (UFSCar · 5º Período)
            </button>
            <div class="small muted" style="margin-top:6px;text-align:center;">
              Login demo: <span class="mono">demo@engfisica.br</span> / <span class="mono">engfisica2026</span>
            </div>
            <button type="button" id="btn-auth-install-pwa" class="btn btn-sm" style="width:100%;margin-top:10px;">
              📲 Como Instalar Offline (Windows, macOS, Linux, iPhone, Android)
            </button>
          </div>
        </div>
      </section>
    </div>

    <div class="site-sections">
      <section class="site-section" id="downloads">
        <span id="plataformas" aria-hidden="true"></span>
        <div class="section-head" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;">
          <div>
            <h2 class="section-heading">⬇️ Downloads — Windows, macOS, Linux, Android &amp; iOS <span class="badge badge-completed" style="vertical-align:middle;margin-left:6px;">${esc(latestVersion)}</span></h2>
            <p class="muted" style="margin:6px 0 0;">Aplicativo livre (AGPL-3.0), 100% offline-first e sem telemetria. A versão da Release acompanha automaticamente o Datalog (<span class="mono">${esc(latestVersion)}</span>):</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">📦 Baixar Release ${esc(latestVersion)}</a>
            <a href="https://github.com/brunohdmacedo/engfisica/releases" target="_blank" rel="noopener" class="btn btn-sm">📚 Todas as Versões</a>
            <a href="https://github.com/brunohdmacedo/engfisica/actions/workflows/build-desktop.yml" target="_blank" rel="noopener" class="btn btn-sm">⚙️ Builds (Actions)</a>
          </div>
        </div>

        <div class="platform-cards">
          <article class="card platform-card download-card">
            <div class="platform-icon">🪟</div>
            <h3>Windows 11 / 10 (64-bit)</h3>
            <p class="small muted">Executável independente <span class="mono">EngFisicaBrasil.exe</span> e pacote <span class="mono">EngFisicaBrasil-${esc(latestVersion)}-Windows-x64.zip</span> com SQLite local em <span class="mono">%APPDATA%\EngFisicaBrasil</span>.</p>
            <div class="small muted" style="margin-top:6px;">Se o Windows SmartScreen exibir aviso por ser software livre sem certificado pago, clique em <strong>Mais informações → Executar assim mesmo</strong>.</div>
            <div class="download-actions">
              <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⬇️ Baixar .exe / .zip</a>
              <a href="https://github.com/brunohdmacedo/engfisica/actions/workflows/build-desktop.yml" target="_blank" rel="noopener" class="btn btn-sm">⚙️ Actions</a>
            </div>
          </article>

          <article class="card platform-card download-card">
            <div class="platform-icon">🍏</div>
            <h3>macOS (Apple Silicon &amp; Intel)</h3>
            <p class="small muted">Instalador <span class="mono">EngFisicaBrasil-${esc(latestVersion)}-macOS.dmg</span>, pacote <span class="mono">.zip</span> (<span class="mono">EngFisicaBrasil.app</span>) ou <span class="mono">Abrir_EngFisica_macOS.command</span>.</p>
            <div class="download-actions">
              <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⬇️ Baixar .dmg / .zip</a>
              <a href="https://github.com/brunohdmacedo/engfisica/actions/workflows/build-desktop.yml" target="_blank" rel="noopener" class="btn btn-sm">⚙️ Actions</a>
            </div>
          </article>

          <article class="card platform-card download-card">
            <div class="platform-icon">🐧</div>
            <h3>Linux (x64 · .deb &amp; .tar.gz)</h3>
            <p class="small muted">Pacote <span class="mono">EngFisicaBrasil-${esc(latestVersion)}-Linux-x64.deb</span> (Ubuntu/Debian), <span class="mono">.tar.gz</span> com atalho <span class="mono">.desktop</span> e <span class="mono">Abrir_EngFisica_Linux.sh</span>.</p>
            <div class="cmd-copy-row" style="margin-top:8px;">
              <code class="cmd-code">sudo dpkg -i EngFisicaBrasil-${esc(latestVersion)}-Linux-x64.deb</code>
              <button type="button" class="btn btn-sm" data-copy-cmd="sudo dpkg -i EngFisicaBrasil-${escAttr(latestVersion)}-Linux-x64.deb">📋 Copiar</button>
            </div>
            <div class="download-actions">
              <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⬇️ Baixar .deb / .tar.gz</a>
              <a href="https://github.com/brunohdmacedo/engfisica/actions/workflows/build-desktop.yml" target="_blank" rel="noopener" class="btn btn-sm">⚙️ Actions</a>
            </div>
          </article>

          <article class="card platform-card download-card">
            <div class="platform-icon">🤖</div>
            <h3>Android (.apk Offline)</h3>
            <p class="small muted">Aplicativo nativo <span class="mono">EngFisicaBrasil-${esc(latestVersion)}-Android.apk</span> (Capacitor, 100% offline). Baixe no celular e toque para instalar ativando <em>Instalar apps desconhecidos</em> (ou instale como PWA pelo Chrome).</p>
            <div class="download-actions">
              <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⬇️ Baixar .apk</a>
              <button type="button" class="btn btn-sm" data-open-install="1">📲 Instalar PWA</button>
            </div>
          </article>

          <article class="card platform-card download-card">
            <div class="platform-icon">🍎</div>
            <h3>iPhone &amp; iPad (iOS · .ipa / PWA)</h3>
            <p class="small muted"><strong>Opção rápida (1 toque):</strong> abra no Safari → Compartilhar (□↑) → <strong>Adicionar à Tela de Início</strong> (100% offline). <strong>Nativo:</strong> <span class="mono">EngFisicaBrasil-${esc(latestVersion)}-iOS-unsigned.ipa</span> (AltStore / Sideloadly) ou <span class="mono">iOS-Xcode.zip</span>.</p>
            <div class="download-actions">
              <a href="https://github.com/brunohdmacedo/engfisica/releases/latest" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⬇️ Baixar .ipa / Xcode</a>
              <button type="button" class="btn btn-sm" data-open-install="1">📲 Guia Safari</button>
            </div>
          </article>
        </div>

        <!-- Aviso obrigatório e comando pronto para erro de assinatura / Gatekeeper no macOS -->
        <div class="card macos-notice-box" role="note" aria-label="Aviso para usuários de macOS">
          <div style="display:flex;align-items:flex-start;gap:12px;">
            <div style="font-size:1.5rem;line-height:1;">⚠️</div>
            <div style="min-width:0;flex:1;">
              <strong style="font-size:0.96rem;">Aviso importante para macOS — Como resolver o erro de assinatura ("app danificado" ou "desenvolvedor não verificado")</strong>
              <p class="small muted" style="margin:6px 0 8px;">
                Como o <strong>EngFísica Brasil</strong> é um software livre e gratuito sem certificado pago de desenvolvedor da Apple, o macOS (Gatekeeper) pode bloquear a primeira abertura do aplicativo. Para liberar com segurança, arraste <strong>EngFisicaBrasil.app</strong> para a pasta <strong>Aplicativos</strong> (<span class="mono">/Applications</span>), abra o <strong>Terminal</strong> e execute o comando abaixo:
              </p>
              <div class="cmd-copy-row">
                <code class="cmd-code">xattr -cr /Applications/EngFisicaBrasil.app</code>
                <button type="button" class="btn btn-primary btn-sm" data-copy-cmd="xattr -cr /Applications/EngFisicaBrasil.app">📋 Copiar comando</button>
              </div>
              <p class="small muted" style="margin:8px 0 0;">
                Se você extraiu o app na pasta <strong>Downloads</strong> sem mover para Aplicativos, use <span class="mono">xattr -cr ~/Downloads/EngFisicaBrasil.app</span> (ou substitua pelo caminho/nome exato do aplicativo). Em seguida, abra normalmente!
              </p>
            </div>
          </div>
        </div>

        <!-- Celular (iOS/Android PWA) e Código-Fonte -->
        <div class="card" style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
          <div style="min-width:240px;flex:1;">
            <strong>📱 iPhone (iOS), Android &amp; Código-Fonte (AGPL-3.0)</strong>
            <div class="small muted" style="margin-top:4px;">
              No celular, instale como aplicativo offline (PWA) direto do navegador sem loja. Ou baixe o código-fonte completo em <span class="mono">.zip</span>.
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <button type="button" class="btn btn-sm" data-open-install="1">📲 Instalar no iPhone / Android</button>
            <a href="https://github.com/brunohdmacedo/engfisica/archive/refs/heads/main.zip" target="_blank" rel="noopener" class="btn btn-sm">🧩 Código-Fonte (.zip)</a>
            <a href="https://github.com/brunohdmacedo/engfisica" target="_blank" rel="noopener" class="btn btn-sm">🐙 Repositório GitHub</a>
          </div>
        </div>
      </section>

      <section class="site-section" id="novidades">
        <div class="section-head" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;">
          <div>
            <h2 class="section-heading">Novidades · Datalog</h2>
            <p class="muted" style="margin:6px 0 0;">Últimas atualizações do aplicativo e do site (fonte única <span class="mono">changelog.json</span>).</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn btn-sm" id="site-open-datalog-modal">📋 Abrir Datalog completo</button>
            <a href="./novidades.html" class="btn btn-sm btn-primary">Ver todas as atualizações →</a>
          </div>
        </div>
        <div class="datalog-timeline">
          ${renderDatalogEntriesHtml(changelogEntries, { limit: 3 })}
        </div>
      </section>

      <section class="site-section" id="autor">
        <div class="section-head">
          <h2 class="section-heading">Sobre o autor</h2>
          <p class="muted" style="margin:6px 0 0;">Quem faz e mantém o EngFísica Brasil.</p>
        </div>
        ${renderAuthorSectionHtml()}
      </section>

      ${renderSocialCarouselsHtml(socialFeed)}
    </div>

    ${renderSiteFooterHtml()}
    </div>
  `;

  bindAuthorAvatarFallbacks(container);
  bindSocialCarousels(container, { socialFeed, onOpenVideo, onOpenInstagram });
  const authMenuBtn = container.querySelector("#auth-menu-btn");
  const authSiteNav = container.querySelector("#auth-site-nav");
  if (authMenuBtn && authSiteNav) {
    authMenuBtn.addEventListener("click", () => {
      const open = authSiteNav.classList.toggle("is-open");
      authMenuBtn.setAttribute("aria-expanded", String(open));
    });
  }
  container.querySelector("#auth-theme-btn").addEventListener("click", onToggleTheme);
  container.querySelector("#auth-bg-btn")?.addEventListener("click", () => onCycleBgMode && onCycleBgMode());
  container.querySelector("#top-open-map")?.addEventListener("click", () => onNavigate && onNavigate("mapa"));
  container.querySelector("#top-open-world")?.addEventListener("click", () => onNavigate && onNavigate("mundo"));
  container.querySelector("#top-open-stats")?.addEventListener("click", () => onNavigate && onNavigate("dados"));
  container.querySelector("#auth-open-map")?.addEventListener("click", () => onNavigate && onNavigate("mapa"));
  container.querySelector("#auth-open-world")?.addEventListener("click", () => onNavigate && onNavigate("mundo"));
  container.querySelector("#auth-open-stats")?.addEventListener("click", () => onNavigate && onNavigate("dados"));
  container.querySelector("#btn-auth-install-pwa").addEventListener("click", () => onInstallPwa && onInstallPwa());
  container.querySelector("#site-open-datalog-modal")?.addEventListener("click", () => onOpenAboutModal && onOpenAboutModal("datalog"));
  container.querySelectorAll("[data-open-about]").forEach((btn) => {
    btn.addEventListener("click", () => onOpenAboutModal && onOpenAboutModal(btn.dataset.openAbout));
  });
  container.querySelectorAll("[data-open-install]").forEach((btn) => {
    btn.addEventListener("click", () => onInstallPwa && onInstallPwa());
  });
  container.querySelectorAll("[data-copy-cmd]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const cmd = btn.dataset.copyCmd || "";
      const orig = btn.textContent;
      try {
        await navigator.clipboard.writeText(cmd);
        btn.textContent = "✓ Copiado!";
      } catch {
        window.prompt("Copie o comando abaixo:", cmd);
      }
      setTimeout(() => {
        btn.textContent = orig;
      }, 2200);
    });
  });
  container.querySelector("#btn-google-login").addEventListener("click", () => {
    const includeCal = container.querySelector("#chk-google-cal").checked;
    onGoogleStart({ calendar: includeCal, mode: "login", next: "dashboard" });
  });
  container.querySelector("#btn-google-setup").addEventListener("click", onOpenGoogleConfig);

  container.querySelectorAll("[data-auth-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.authTab = btn.dataset.authTab;
      ctx.rerender();
    });
  });

  const errEl = container.querySelector("#auth-error");
  const showErr = (msg) => {
    errEl.textContent = msg;
    errEl.style.display = "block";
  };

  const loginForm = container.querySelector("#login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await onLogin(
          container.querySelector("#login-email").value,
          container.querySelector("#login-password").value
        );
      } catch (err) {
        showErr(err.message);
      }
    });
  }

  const regForm = container.querySelector("#register-form");
  if (regForm) {
    const pwInp = container.querySelector("#reg-password");
    const meterFill = container.querySelector("#pw-meter-fill");
    const meterLbl = container.querySelector("#pw-meter-label");
    pwInp.addEventListener("input", () => {
      const v = pwInp.value;
      let score = 0;
      if (v.length >= 8) score += 35;
      if (/[A-Z]/.test(v) && /[a-z]/.test(v)) score += 25;
      if (/\d/.test(v)) score += 20;
      if (/[^A-Za-z0-9]/.test(v)) score += 20;
      meterFill.style.width = `${Math.min(100, score)}%`;
      if (score < 40) {
        meterFill.style.background = "var(--danger)";
        meterLbl.textContent = "Senha fraca (mínimo 8 caracteres)";
      } else if (score < 75) {
        meterFill.style.background = "var(--available)";
        meterLbl.textContent = "Senha média — adicione símbolos ou maiúsculas";
      } else {
        meterFill.style.background = "var(--completed)";
        meterLbl.textContent = "Senha forte";
      }
    });

    regForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await onRegister({
          name: container.querySelector("#reg-name").value,
          email: container.querySelector("#reg-email").value,
          password: pwInp.value,
          university_id: container.querySelector("#reg-univ").value,
          current_period: Number(container.querySelector("#reg-period").value),
          emphasis: container.querySelector("#reg-emphasis").value,
        });
      } catch (err) {
        showErr(err.message);
      }
    });
  }

  container.querySelector("#btn-demo-login").addEventListener("click", async () => {
    try {
      await onDemoLogin();
    } catch (err) {
      showErr(err.message);
    }
  });
}

/* ============================================================================
   2. DASHBOARD VIEW
============================================================================ */
export function renderDashboardView(container, ctx) {
  const { user, university, metrics, curriculum, schedule, studySessions, onNavigate, onOpenDetail, onOpenOnboardingModal, onGoogleStart } = ctx;
  const activeSubjects = curriculum.subjects.filter((s) => s.effectiveStatus === "in_progress");
  const availableSubjects = curriculum.subjects.filter((s) => s.effectiveStatus === "available").slice(0, 6);
  const studyStats = computeStudyStats(studySessions || []);
  const weeklyGoalMin = Math.max(60, (Number(user.weekly_study_goal) || 20) * 60);
  const weeklyStudyPct = Math.min(100, Math.round((studyStats.weekMin / weeklyGoalMin) * 100));

  const r = 62;
  const circ = 2 * Math.PI * r;
  const offset = circ - (metrics.pct / 100) * circ;

  const jsDay = new Date().getDay();
  const todayIso = jsDay === 0 ? 1 : jsDay;
  const todayEvents = schedule
    .filter((ev) => Number(ev.dayOfWeek) === todayIso)
    .sort((a, b) => toMinutes(a.startTime) - toMinutes(b.startTime));

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Olá, ${esc(user.name.split(" ")[0])} 👋</h1>
        <p class="page-subtitle">${esc(university.name)} (${esc(university.acronym)}) · ${user.current_period}º Período · Ênfase: ${esc(user.emphasis)}</p>
      </div>
      <div class="header-actions">
        ${
          user.google_connected
            ? `<span class="badge badge-completed" style="padding:7px 12px;">✓ Conta Google Vinculada</span>`
            : `<button class="btn" id="dash-link-google-btn">🔗 Vincular Google + Agenda</button>`
        }
        <button class="btn" id="dash-onboard-btn">⚡ Atualizar Períodos em Lote</button>
        <button class="btn" id="dash-pomo-btn">⏱️ Pomodoro (${formatMinutesHuman(studyStats.weekMin)} / 7d)</button>
        <button class="btn btn-primary" id="dash-diagram-btn">🕸️ Abrir Diagrama Interativo</button>
      </div>
    </div>

    <div class="dashboard-top-grid">
      <div class="card progress-ring-card">
        <div class="ring-wrap">
          <svg width="158" height="158" viewBox="0 0 158 158">
            <circle cx="79" cy="79" r="${r}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="12" />
            <circle cx="79" cy="79" r="${r}" fill="none" stroke="url(#progGrad)" stroke-width="12"
              stroke-linecap="round" stroke-dasharray="${circ.toFixed(2)}" stroke-dashoffset="${offset.toFixed(2)}"
              transform="rotate(-90 79 79)" />
            <defs>
              <linearGradient id="progGrad" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#10b981"/>
                <stop offset="100%" stop-color="#38bdf8"/>
              </linearGradient>
            </defs>
          </svg>
          <div class="ring-center">
            <span class="ring-pct">${metrics.pct}%</span>
            <span class="small muted">concluído</span>
          </div>
        </div>
        <div>
          <strong>${metrics.completedHours}h de ${metrics.totalHours}h</strong>
          <div class="small muted">${metrics.completedCredits} / ${metrics.totalCredits} créditos integralizados</div>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <span class="small muted">Disciplinas Concluídas</span>
          <div class="kpi-value" style="color:var(--completed);">${metrics.counts.completed} <span class="small muted">/ ${metrics.totalSubjects}</span></div>
          <span class="small muted">Média geral registrada: <strong>${metrics.avgGrade}</strong></span>
        </div>
        <div class="kpi-card">
          <span class="small muted">Cursando Neste Semestre</span>
          <div class="kpi-value" style="color:var(--in-progress);">${metrics.counts.in_progress}</div>
          <span class="small muted">${metrics.inProgressHours}h em andamento</span>
        </div>
        <div class="kpi-card">
          <span class="small muted">Disponíveis p/ Matrícula</span>
          <div class="kpi-value" style="color:var(--available);">${metrics.counts.available}</div>
          <span class="small muted">${metrics.counts.locked} bloqueadas por pré-requisito</span>
        </div>
        <div class="kpi-card">
          <span class="small muted">Tempo de Estudo (7 dias · Pomodoro)</span>
          <div class="kpi-value" style="color:var(--accent);">${formatMinutesHuman(studyStats.weekMin)} <span class="small muted">/ ${user.weekly_study_goal}h</span></div>
          <div class="bar-track" style="margin:6px 0;"><div class="bar-fill" style="width:${weeklyStudyPct}%;background:var(--accent);"></div></div>
          <span class="small muted">Hoje: ${formatMinutesHuman(studyStats.todayMin)} · ${metrics.estSemestersLeft} sem. p/ concluir</span>
        </div>
      </div>
    </div>

    <div class="dashboard-mid-grid">
      <div class="card">
        <h3 class="card-title">
          <span>Progresso por Período Ideal (1º ao 10º)</span>
          <span class="small muted">Clique para filtrar</span>
        </h3>
        <div class="period-bars">
          ${metrics.byPeriod
            .map((p) => {
              const doneH = p.total ? Math.round((p.completed / p.total) * 100) : 0;
              const progH = p.total ? Math.round((p.in_progress / p.total) * 100) : 0;
              return `
              <button class="period-col-btn" data-dash-period="${p.period}" title="${p.period}º Período: ${p.completed} concluídas, ${p.in_progress} cursando de ${p.total}">
                <span class="small mono muted">${p.completed}/${p.total}</span>
                <div class="period-col-track">
                  <div class="period-col-prog" style="height:${progH}%"></div>
                  <div class="period-col-done" style="height:${doneH}%"></div>
                </div>
                <span class="small">${p.period}º</span>
              </button>
            `;
            })
            .join("")}
        </div>
      </div>

      <div class="card">
        <h3 class="card-title">Progresso por Eixo Temático</h3>
        <div>
          ${metrics.byAxis
            .map((ax) => {
              const pct = ax.total ? Math.round((ax.completed / ax.total) * 100) : 0;
              return `
              <div class="bar-row">
                <div class="bar-head">
                  <span>${esc(ax.label)}</span>
                  <span class="mono small muted">${ax.completed}/${ax.total} (${pct}%)</span>
                </div>
                <div class="bar-track">
                  <div class="bar-fill" style="width:${pct}%;background:${ax.color};"></div>
                </div>
              </div>
            `;
            })
            .join("")}
        </div>
      </div>
    </div>

    <div class="dashboard-mid-grid">
      <div class="card">
        <h3 class="card-title">
          <span>Disciplinas em Andamento (${activeSubjects.length})</span>
          <button class="btn btn-sm" id="dash-go-grade">Ver Grade Completa →</button>
        </h3>
        ${
          activeSubjects.length
            ? `<div style="display:flex;flex-direction:column;gap:8px;">
                ${activeSubjects
                  .map(
                    (s) => `
                  <div class="subject-card status-in_progress" data-dash-open="${s.id}" style="padding:10px 12px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
                      <div>
                        <span class="subject-code">${esc(s.code)}</span>
                        <strong style="margin-left:6px;">${esc(s.name)}</strong>
                      </div>
                      <span class="small muted">${s.recommendedStudyHoursPerWeek}h/sem estudo</span>
                    </div>
                  </div>
                `
                  )
                  .join("")}
              </div>`
            : `<p class="muted small">Nenhuma disciplina marcada como "Cursando". Marque suas matérias atuais na Grade ou use "Atualizar Períodos em Lote".</p>`
        }
      </div>

      <div class="card">
        <h3 class="card-title">
          <span>Agenda de ${DAYS_PT[todayIso]}</span>
          <button class="btn btn-sm" id="dash-go-sched">Gerenciar Horários →</button>
        </h3>
        ${
          todayEvents.length
            ? `<div style="display:flex;flex-direction:column;gap:8px;">
                ${todayEvents
                  .map(
                    (ev) => `
                  <div style="padding:9px 12px;border-radius:10px;background:var(--bg-elevated);border:1px solid var(--border);border-left:3px solid ${ev.color || "var(--primary)"};display:flex;justify-content:space-between;gap:8px;">
                    <div>
                      <strong>${esc(ev.title)}</strong>
                      <div class="small muted">${ev.kind === "class" ? "Aula" : "Bloco de Estudo"}${ev.location ? ` · ${esc(ev.location)}` : ""}</div>
                    </div>
                    <span class="mono small">${ev.startTime}–${ev.endTime}</span>
                  </div>
                `
                  )
                  .join("")}
              </div>`
            : `<p class="muted small">Sem aulas ou blocos cadastrados para ${DAYS_PT[todayIso]}. Cadastre seus horários na aba Horários & Agenda.</p>`
        }

        ${
          availableSubjects.length
            ? `<div style="margin-top:14px;padding-top:12px;border-top:1px solid var(--border);">
                <div class="small muted" style="margin-bottom:6px;">Próximas disciplinas desbloqueadas para você:</div>
                <div style="display:flex;flex-wrap:wrap;gap:6px;">
                  ${availableSubjects
                    .map((s) => `<button class="chip" data-dash-open="${s.id}" style="font-size:0.76rem;">+ ${esc(s.name)}</button>`)
                    .join("")}
                </div>
               </div>`
            : ""
        }
      </div>
    </div>
  `;

  const linkGoogleBtn = container.querySelector("#dash-link-google-btn");
  if (linkGoogleBtn) {
    linkGoogleBtn.addEventListener("click", () => onGoogleStart({ calendar: true, mode: "link", next: "dashboard" }));
  }

  container.querySelector("#dash-onboard-btn").addEventListener("click", onOpenOnboardingModal);
  container.querySelector("#dash-pomo-btn").addEventListener("click", () => onNavigate("pomodoro"));
  container.querySelector("#dash-diagram-btn").addEventListener("click", () => onNavigate("diagrama"));
  container.querySelector("#dash-go-grade").addEventListener("click", () => onNavigate("grade"));
  container.querySelector("#dash-go-sched").addEventListener("click", () => onNavigate("horarios"));

  container.querySelectorAll("[data-dash-period]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ctx.ui.gradePeriodFilter = Number(btn.dataset.dashPeriod);
      onNavigate("grade");
    });
  });

  container.querySelectorAll("[data-dash-open]").forEach((el) => {
    el.addEventListener("click", () => onOpenDetail(el.dataset.dashOpen));
  });
}

/* ============================================================================
   3. CURRICULUM GRID & SYLLABUS VIEW
============================================================================ */
export function renderCurriculumView(container, ctx) {
  const { universities, university, curriculum, ui, onSwitchUniversity, onCycleStatus, onOpenDetail, onOpenCustomSubjectModal, onOpenOnboardingModal, onMarkPeriodCompleted } = ctx;
  const { subjects, byId, allById, electiveGroups = [], axes } = curriculum;
  const lookupMap = allById || byId;

  const q = (ui.gradeSearch || "").trim().toLowerCase();
  const statusFilter = ui.gradeStatusFilter || "all";
  const axisFilter = ui.gradeAxisFilter || "all";
  const periodFilter = ui.gradePeriodFilter || 0;

  const filtered = subjects.filter((s) => {
    if (statusFilter !== "all" && s.effectiveStatus !== statusFilter) return false;
    if (axisFilter !== "all" && s.axis !== axisFilter) return false;
    if (periodFilter && s.period !== periodFilter) return false;
    if (q && !s.name.toLowerCase().includes(q) && !s.code.toLowerCase().includes(q) && !s.summary.toLowerCase().includes(q)) {
      return false;
    }
    return true;
  });

  const periodsToShow = periodFilter ? [periodFilter] : Array.from({ length: 10 }, (_, i) => i + 1);

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Grade Curricular & Ementas</h1>
        <p class="page-subtitle">Hierarquia por período e pré-requisitos. Clique em qualquer disciplina para ver ementa, livros, cronograma de estudo e horários.</p>
      </div>
      <div class="header-actions">
        ${
          electiveGroups.length
            ? `<button class="btn" id="grade-jump-quadros">📋 Quadros de Optativas (${electiveGroups.length})</button>`
            : ""
        }
        <button class="btn" id="grade-onboard-btn">⚡ Marcar Períodos Anteriores</button>
        <button class="btn btn-primary" id="grade-add-custom-btn">+ Nova Optativa / Disciplina</button>
      </div>
    </div>

    <div class="card" style="padding:14px;margin-bottom:16px;">
      <div class="filter-toolbar" style="margin-bottom:10px;">
        <div class="field" style="min-width:240px;">
          <label for="grade-univ-select">Universidade (Engenharia Física)</label>
          <select id="grade-univ-select" class="select">
            ${universities
              .map(
                (u) => `<option value="${u.id}" ${u.id === university.id ? "selected" : ""}>${esc(u.acronym)} — ${esc(u.name)} (${u.state})</option>`
              )
              .join("")}
          </select>
        </div>
        <div class="field search-box">
          <label for="grade-search">Buscar disciplina, código ou assunto</label>
          <input id="grade-search" type="search" class="input" placeholder="Ex: Mecânica Quântica, Griffiths, Cálculo..." value="${escAttr(ui.gradeSearch || "")}" />
        </div>
        <div class="field" style="min-width:170px;">
          <label for="grade-axis-select">Eixo Temático</label>
          <select id="grade-axis-select" class="select">
            <option value="all">Todos os eixos</option>
            ${Object.entries(axes)
              .map(([k, ax]) => `<option value="${k}" ${axisFilter === k ? "selected" : ""}>${esc(ax.label)}</option>`)
              .join("")}
          </select>
        </div>
        <div class="field" style="min-width:140px;">
          <label for="grade-period-select">Período</label>
          <select id="grade-period-select" class="select">
            <option value="0">Todos (1º ao 10º)</option>
            ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}" ${periodFilter === i + 1 ? "selected" : ""}>${i + 1}º Período</option>`).join("")}
          </select>
        </div>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        <span class="small muted" style="margin-right:4px;">Filtrar situação:</span>
        ${[
          ["all", `Todas (${subjects.length})`],
          ["completed", "✓ Concluídas"],
          ["in_progress", "● Cursando"],
          ["available", "★ Disponíveis"],
          ["locked", "🔒 Bloqueadas"],
        ]
          .map(
            ([val, label]) =>
              `<button class="chip ${statusFilter === val ? "active" : ""}" data-status-filter="${val}">${label}</button>`
          )
          .join("")}
      </div>
    </div>

    ${
      filtered.length === 0
        ? `<div class="card" style="text-align:center;padding:34px;">
            <p class="muted">Nenhuma disciplina encontrada com os filtros atuais.</p>
            <button class="btn" id="grade-reset-filters">Limpar Filtros</button>
           </div>`
        : periodsToShow
            .map((p) => {
              const items = filtered.filter((s) => s.period === p);
              if (!items.length) return "";
              const allPeriod = subjects.filter((s) => s.period === p);
              const doneInPeriod = allPeriod.filter((s) => s.effectiveStatus === "completed").length;
              return `
              <section class="period-section">
                <div class="period-header">
                  <div>
                    <strong>${p}º Período</strong>
                    <span class="small muted" style="margin-left:8px;">${doneInPeriod}/${allPeriod.length} concluídas</span>
                  </div>
                  <div style="display:flex;gap:6px;">
                    <button class="btn btn-sm" data-complete-period="${p}">✓ Concluir ${p}º Período</button>
                  </div>
                </div>
                <div class="subjects-grid">
                  ${items.map((s) => renderSubjectCard(s, lookupMap, electiveGroups)).join("")}
                </div>
              </section>
            `;
            })
            .join("")
    }

    ${renderElectiveQuadrosSection(electiveGroups, lookupMap, ui)}
  `;

  const jumpQuadrosBtn = container.querySelector("#grade-jump-quadros");
  if (jumpQuadrosBtn) {
    jumpQuadrosBtn.addEventListener("click", () => {
      container.querySelector("#quadros-optativas-section")?.scrollIntoView({ behavior: "smooth" });
    });
  }
  container.querySelectorAll("[data-quadro-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.activeQuadroId = btn.dataset.quadroTab;
      ctx.rerender();
    });
  });

  container.querySelector("#grade-univ-select").addEventListener("change", (e) => onSwitchUniversity(e.target.value));
  container.querySelector("#grade-add-custom-btn").addEventListener("click", onOpenCustomSubjectModal);
  container.querySelector("#grade-onboard-btn").addEventListener("click", onOpenOnboardingModal);

  container.querySelector("#grade-search").addEventListener("input", (e) => {
    ui.gradeSearch = e.target.value;
    ctx.rerender();
    const inp = container.querySelector("#grade-search");
    if (inp) {
      inp.focus();
      inp.setSelectionRange(inp.value.length, inp.value.length);
    }
  });

  container.querySelector("#grade-axis-select").addEventListener("change", (e) => {
    ui.gradeAxisFilter = e.target.value;
    ctx.rerender();
  });

  container.querySelector("#grade-period-select").addEventListener("change", (e) => {
    ui.gradePeriodFilter = Number(e.target.value);
    ctx.rerender();
  });

  container.querySelectorAll("[data-status-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.gradeStatusFilter = btn.dataset.statusFilter;
      ctx.rerender();
    });
  });

  const resetBtn = container.querySelector("#grade-reset-filters");
  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      ui.gradeSearch = "";
      ui.gradeStatusFilter = "all";
      ui.gradeAxisFilter = "all";
      ui.gradePeriodFilter = 0;
      ctx.rerender();
    });
  }

  container.querySelectorAll("[data-complete-period]").forEach((btn) => {
    btn.addEventListener("click", () => onMarkPeriodCompleted(Number(btn.dataset.completePeriod)));
  });

  container.querySelectorAll("[data-card-id]").forEach((card) => {
    card.addEventListener("click", (e) => {
      const cycleBtn = e.target.closest("[data-cycle-card]");
      if (cycleBtn) {
        e.stopPropagation();
        onCycleStatus(cycleBtn.dataset.cycleCard);
        return;
      }
      onOpenDetail(card.dataset.cardId);
    });
  });
}

function renderSubjectCard(s, byId, electiveGroups = []) {
  const missingNames = s.missingPrereqs.slice(0, 2).map((id) => byId.get(id)?.name || byId.get(id)?.code || id);
  let prereqHint =
    s.missingPrereqs.length > 0
      ? `Requer: ${missingNames.join(", ")}${s.missingPrereqs.length > 2 ? "…" : ""}`
      : s.prereqs.length > 0
      ? `${s.prereqs.length} pré-req. cumprido(s)`
      : (s.coreqs && s.coreqs.length > 0)
      ? `Correq.: ${s.coreqs.map((id) => byId.get(id)?.name || id).join(", ")}`
      : "Sem pré-requisitos";

  let actionLabel = "Ementa & Estudo →";
  if (s.electiveGroupId) {
    const grp = electiveGroups.find((g) => g.id === s.electiveGroupId);
    const optCount = s.electiveGroupId === "qualquer_quadro"
      ? electiveGroups.reduce((acc, g) => acc + g.subjects.length, 0)
      : (grp?.subjects.length || 0);
    prereqHint = `${optCount} opções oficiais`;
    actionLabel = "📋 Ver Quadro →";
  }

  return `
    <article class="subject-card status-${s.effectiveStatus}" data-card-id="${s.id}">
      <div class="subject-card-top">
        <span class="subject-code">${esc(s.code)}</span>
        <button class="badge badge-${s.effectiveStatus}" data-cycle-card="${s.id}" style="cursor:pointer;" title="Clique para alternar: Concluída / Cursando / Pendente">
          ${STATUS_LABELS[s.effectiveStatus]}
        </button>
      </div>
      <div class="subject-name">${esc(s.name)}</div>
      <div class="subject-meta">
        <span><span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:${s.axisColor};margin-right:4px;"></span>${esc(s.axisLabel)}</span>
        ${s.credits ? `<span>· ${s.credits} créd.</span>` : ""}
      </div>
      <div class="subject-card-actions">
        <span class="small muted">${s.hours}h · ${esc(prereqHint)}</span>
        <span class="small" style="color:var(--primary);font-weight:600;">${actionLabel}</span>
      </div>
    </article>
  `;
}

function renderElectiveQuadrosSection(electiveGroups, lookupMap, ui) {
  if (!electiveGroups || !electiveGroups.length) return "";
  const activeId = electiveGroups.some((g) => g.id === ui.activeQuadroId) ? ui.activeQuadroId : electiveGroups[0].id;
  const activeGroup = electiveGroups.find((g) => g.id === activeId) || electiveGroups[0];
  const totalElectives = electiveGroups.reduce((acc, g) => acc + g.subjects.length, 0);

  return `
    <section id="quadros-optativas-section" class="card" style="margin-top:22px;">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
        <div>
          <h2 style="margin:0;font-size:1.18rem;">📋 Quadros Oficiais de Disciplinas Optativas (${totalElectives} opções)</h2>
          <p class="small muted" style="margin:3px 0 0;">Explore todos os quadros da matriz, confira pré-requisitos/correquisitos e clique em qualquer optativa para ver ementa, livros e estudo.</p>
        </div>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px;">
        ${electiveGroups
          .map(
            (g) => `<button class="chip ${g.id === activeGroup.id ? "active" : ""}" data-quadro-tab="${g.id}">${esc(g.title)} (${g.subjects.length})</button>`
          )
          .join("")}
      </div>

      <div class="small muted" style="margin-bottom:12px;">
        <strong>${esc(activeGroup.title)}:</strong> ${esc(activeGroup.subtitle)}
      </div>

      <div class="subjects-grid">
        ${activeGroup.subjects.map((el) => renderSubjectCard(el, lookupMap, electiveGroups)).join("")}
      </div>
    </section>
  `;
}

/* ============================================================================
   4. SCHEDULE & GOOGLE CALENDAR VIEW
============================================================================ */
export function renderScheduleView(container, ctx) {
  const { university, curriculum, schedule, user, ui, onOpenAddScheduleModal, onEditScheduleItem, onDeleteScheduleItem, onAutoSuggestWeek, onOpenClearScheduleModal, onSyncPeriod, onOpenDetail, onGoogleStart, onServerGoogleSync } = ctx;
  const inProgressSubjects = curriculum.subjects.filter((s) => s.effectiveStatus === "in_progress");
  const electiveGroups = curriculum.electiveGroups || [];

  const slotMap = new Map();
  for (const s of inProgressSubjects) {
    if (s.electiveGroupId) slotMap.set(s.id, s);
  }
  for (const ev of schedule) {
    const subj = ev.subjectId ? curriculum.byId.get(ev.subjectId) : null;
    if (subj?.electiveGroupId) slotMap.set(subj.id, subj);
  }
  const optativaSlotsInPeriod = Array.from(slotMap.values());

  const classHours = schedule
    .filter((ev) => ev.kind === "class")
    .reduce((acc, ev) => acc + (toMinutes(ev.endTime) - toMinutes(ev.startTime)) / 60, 0);
  const studyHours = schedule
    .filter((ev) => ev.kind === "study")
    .reduce((acc, ev) => acc + (toMinutes(ev.endTime) - toMinutes(ev.startTime)) / 60, 0);

  const activeMobileDay = ui.mobileScheduleDay || 1;
  const semesterStart = ui.semesterStart || new Date().toISOString().slice(0, 10);
  const isGoogleLinked = Boolean(user.google_connected && user.google_calendar_scope);
  const selectedPeriod = Number(user.current_period) || 1;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Horários de Aula, Estudo & Google Agenda</h1>
        <p class="page-subtitle">Cadastre os horários das suas aulas na ${esc(university.acronym)}, gere blocos de estudo nos horários livres e sincronize com seu Google Agenda.</p>
      </div>
      <div class="header-actions">
        <button class="btn" id="sched-clear-btn" ${schedule.length === 0 ? "disabled" : ""}>🗑️ Limpar Horários</button>
        <button class="btn" id="sched-auto-study-btn">✨ Sugerir Estudos Automáticos</button>
        <button class="btn btn-primary" id="sched-add-btn">+ Adicionar Horário</button>
      </div>
    </div>

    <!-- Atualização Automática de Horários por Período -->
    <div class="card" style="padding:14px;margin-bottom:16px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
      <div style="min-width:220px;flex:1;">
        <strong style="font-size:0.94rem;">🎓 Atualizar Horários pelo Período Atual</strong>
        <div class="small muted">Ao selecionar seu período, as disciplinas anteriores são concluídas, seus horários antigos são removidos e a grade do período escolhido é montada.</div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
        <select id="sched-period-select" class="select" style="width:auto;min-width:155px;" aria-label="Selecionar período atual">
          ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}" ${selectedPeriod === i + 1 ? "selected" : ""}>${i + 1}º Período</option>`).join("")}
        </select>
        <button class="btn btn-primary" id="sched-sync-period-btn">🔄 Atualizar Horários p/ Período</button>
      </div>
    </div>

    <div class="kpi-grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr));margin-bottom:16px;">
      <div class="kpi-card">
        <span class="small muted">Carga Semanal em Aula</span>
        <div class="kpi-value" style="color:var(--in-progress);">${classHours.toFixed(1)}h</div>
      </div>
      <div class="kpi-card">
        <span class="small muted">Estudo Planejado</span>
        <div class="kpi-value" style="color:var(--completed);">${studyHours.toFixed(1)}h <span class="small muted">/ meta ${user.weekly_study_goal}h</span></div>
      </div>
      <div class="kpi-card">
        <span class="small muted">Disciplinas Cursando</span>
        <div class="kpi-value">${inProgressSubjects.length}</div>
      </div>
    </div>

    ${
      electiveGroups.length && optativaSlotsInPeriod.length
        ? `<div class="card" style="padding:13px 14px;margin-bottom:16px;border-left:4px solid var(--accent);">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
              <div>
                <strong>📋 Quadros de Optativas deste Período</strong>
                <div class="small muted">Clique em qualquer Quadro abaixo ou no bloco correspondente da grade para ver e escolher as disciplinas optativas oficiais.</div>
              </div>
              <div style="display:flex;flex-wrap:wrap;gap:6px;">
                ${optativaSlotsInPeriod
                  .map(
                    (sl) => `<button class="chip active" data-sched-open-quadro="${sl.id}">📋 ${esc(sl.name)} (${sl.credits} créd.)</button>`
                  )
                  .join("")}
              </div>
            </div>
           </div>`
        : ""
    }

    <!-- Desktop Timetable (Mon-Sat, 07:00-21:00) -->
    <div class="timetable-wrap" style="margin-bottom:18px;">
      <div class="timetable-grid">
        <div class="tt-head">Hora</div>
        ${[1, 2, 3, 4, 5, 6].map((d) => `<div class="tt-head">${DAYS_PT[d]}</div>`).join("")}

        <div class="tt-time-col">
          ${Array.from({ length: 14 }, (_, i) => {
            const hr = 7 + i;
            return `<div class="tt-hour-label" style="top:${i * 60}px;">${String(hr).padStart(2, "0")}:00</div>`;
          }).join("")}
        </div>

        ${[1, 2, 3, 4, 5, 6]
          .map((day) => {
            const dayEvents = schedule.filter((ev) => Number(ev.dayOfWeek) === day);
            return `
            <div class="tt-day-col">
              ${dayEvents
                .map((ev) => {
                  const top = Math.max(0, toMinutes(ev.startTime) - 7 * 60);
                  const height = Math.max(34, toMinutes(ev.endTime) - toMinutes(ev.startTime));
                  const bg = ev.kind === "class" ? "rgba(56,189,248,0.16)" : "rgba(16,185,129,0.15)";
                  const isQuadroSlot = Boolean(ev.subjectId && curriculum.byId.get(ev.subjectId)?.electiveGroupId);
                  return `
                  <div class="tt-event kind-${ev.kind}" data-edit-sched="${ev.id}" style="top:${top}px;height:${height}px;border-left-color:${ev.color || "#38bdf8"};background:${bg};">
                    <div style="font-weight:600;line-height:1.15;">${isQuadroSlot ? "📋" : ev.kind === "class" ? "📘" : "📝"} ${esc(ev.title)}</div>
                    <div class="mono" style="font-size:0.68rem;color:var(--text-muted);">${ev.startTime}–${ev.endTime}</div>
                    ${
                      isQuadroSlot
                        ? `<div style="font-size:0.67rem;color:var(--primary);font-weight:600;">Clique p/ ver opções do Quadro</div>`
                        : ev.location
                        ? `<div style="font-size:0.68rem;color:var(--text-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(ev.location)}</div>`
                        : ""
                    }
                  </div>
                `;
                })
                .join("")}
            </div>
          `;
          })
          .join("")}
      </div>
    </div>

    <!-- Mobile Schedule Day Selector -->
    <div class="mobile-schedule-list" style="margin-bottom:18px;">
      <div style="display:flex;gap:6px;overflow-x:auto;padding-bottom:4px;">
        ${[1, 2, 3, 4, 5, 6]
          .map(
            (d) => `<button class="chip ${activeMobileDay === d ? "active" : ""}" data-mob-day="${d}">${DAYS_SHORT[d]}</button>`
          )
          .join("")}
      </div>
      <div class="card">
        <h3 class="card-title">${DAYS_PT[activeMobileDay]}</h3>
        ${
          schedule
            .filter((ev) => Number(ev.dayOfWeek) === activeMobileDay)
            .sort((a, b) => toMinutes(a.startTime) - toMinutes(b.startTime))
            .map(
              (ev) => `
            <div style="padding:10px;border-radius:10px;background:var(--bg-elevated);border:1px solid var(--border);border-left:4px solid ${ev.color || "#38bdf8"};margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
              <div>
                <div style="font-weight:600;">${esc(ev.title)}</div>
                <div class="small muted">${ev.startTime}–${ev.endTime} · ${ev.kind === "class" ? "Aula" : "Estudo"}${ev.location ? ` · ${esc(ev.location)}` : ""}</div>
              </div>
              <button class="btn btn-sm" data-edit-sched="${ev.id}">Editar</button>
            </div>
          `
            )
            .join("") || `<p class="small muted">Nenhum evento neste dia.</p>`
        }
      </div>
    </div>

    <!-- Integração Google Agenda Segura -->
    <div class="card">
      <h3 class="card-title">
        <span>🗓️ Vincular com Google Agenda (Google Calendar)</span>
        <span class="badge ${isGoogleLinked ? "badge-completed" : "badge-available"}">
          ${isGoogleLinked ? "✓ Google Agenda Vinculado" : "Não vinculado ainda"}
        </span>
      </h3>

      <div style="padding:13px;border-radius:12px;background:var(--bg-elevated);border:1px solid var(--border);margin-bottom:14px;">
        ${
          isGoogleLinked
            ? `
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
            <div>
              <strong>Sincronização Segura Server-Side Ativa</strong>
              <div class="small muted">Sua conta Google está conectada com tokens criptografados no servidor. Atualize toda a sua grade sem popups.</div>
            </div>
            <button class="btn btn-primary" id="btn-google-sync-now">🔄 Sincronizar Toda a Grade no Google Agenda Agora (${schedule.length})</button>
          </div>
        `
            : `
          <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
            <div>
              <strong>Conecte sua conta Google com 1 clique</strong>
              <div class="small muted">Autorize via OAuth 2.0 + PKCE e sincronize automaticamente todas as suas aulas e estudos semanais.</div>
            </div>
            <button class="btn btn-google" id="btn-google-connect-sched" style="width:auto;">
              ${GOOGLE_G_SVG}
              <span>Conectar com Google e Vincular Agenda</span>
            </button>
          </div>
        `
        }
      </div>

      <div class="form-row-2" style="margin-bottom:12px;">
        <div class="field">
          <label for="gcal-sem-start">Início do Semestre Letivo</label>
          <input id="gcal-sem-start" type="date" class="input" value="${escAttr(semesterStart)}" />
        </div>
        <div class="field">
          <label for="gcal-weeks">Duração do Semestre (semanas)</label>
          <input id="gcal-weeks" type="number" min="1" max="30" class="input" value="${ui.semesterWeeks || 16}" />
        </div>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
        <button class="btn" id="btn-export-ics-all">⬇️ Baixar .ics Completo (Aulas + Estudos)</button>
        <button class="btn" id="btn-export-ics-classes">⬇️ Baixar Apenas Aulas (.ics)</button>
      </div>

      ${
        schedule.length
          ? `<details>
              <summary class="small" style="cursor:pointer;font-weight:600;">Ver links individuais de 1 clique para o Google Agenda (${schedule.length} eventos)</summary>
              <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:8px;margin-top:10px;">
                ${schedule
                  .map(
                    (ev) => `
                  <div style="padding:9px 11px;border-radius:10px;background:var(--bg-elevated);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:8px;">
                    <div style="min-width:0;">
                      <div style="font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(ev.title)}</div>
                      <div class="small muted">${DAYS_SHORT[ev.dayOfWeek]} ${ev.startTime}–${ev.endTime}</div>
                    </div>
                    <div style="display:flex;gap:4px;flex-shrink:0;">
                      <a class="btn btn-sm" target="_blank" rel="noopener" href="${buildGoogleCalendarEventUrl(ev, university.acronym, semesterStart, ui.semesterWeeks || 16)}">Abrir ↗</a>
                      <button class="btn btn-sm btn-danger" data-del-sched="${ev.id}" title="Remover horário">✕</button>
                    </div>
                  </div>
                `
                  )
                  .join("")}
              </div>
            </details>`
          : ""
      }
    </div>
  `;

  container.querySelector("#sched-add-btn").addEventListener("click", () => onOpenAddScheduleModal());
  container.querySelector("#sched-clear-btn").addEventListener("click", onOpenClearScheduleModal);
  container.querySelector("#sched-sync-period-btn").addEventListener("click", () => {
    const p = Number(container.querySelector("#sched-period-select").value) || 1;
    onSyncPeriod(p);
  });
  container.querySelector("#sched-auto-study-btn").addEventListener("click", () => {
    const suggested = suggestFullWeekStudyPlan(inProgressSubjects, schedule, user.preferred_slots);
    onAutoSuggestWeek(suggested);
  });

  container.querySelectorAll("[data-sched-open-quadro]").forEach((btn) => {
    btn.addEventListener("click", () => onOpenDetail(btn.dataset.schedOpenQuadro));
  });

  container.querySelectorAll("[data-edit-sched]").forEach((el) => {
    el.addEventListener("click", () => onEditScheduleItem(Number(el.dataset.editSched)));
  });

  container.querySelectorAll("[data-del-sched]").forEach((el) => {
    el.addEventListener("click", () => onDeleteScheduleItem(Number(el.dataset.delSched)));
  });

  container.querySelectorAll("[data-mob-day]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.mobileScheduleDay = Number(btn.dataset.mobDay);
      ctx.rerender();
    });
  });

  const startInp = container.querySelector("#gcal-sem-start");
  const weeksInp = container.querySelector("#gcal-weeks");
  startInp.addEventListener("change", () => (ui.semesterStart = startInp.value));
  weeksInp.addEventListener("change", () => (ui.semesterWeeks = Number(weeksInp.value) || 16));

  const syncNowBtn = container.querySelector("#btn-google-sync-now");
  if (syncNowBtn) {
    syncNowBtn.addEventListener("click", () => onServerGoogleSync(startInp.value, Number(weeksInp.value) || 16));
  }

  const connectBtn = container.querySelector("#btn-google-connect-sched");
  if (connectBtn) {
    connectBtn.addEventListener("click", () => onGoogleStart({ calendar: true, mode: "link", next: "horarios" }));
  }

  container.querySelector("#btn-export-ics-all").addEventListener("click", () =>
    downloadIcsFile({
      universityId: university.id,
      universityName: university.acronym,
      schedule,
      semesterStart: startInp.value,
      weeks: Number(weeksInp.value) || 16,
      include: "all",
    })
  );

  container.querySelector("#btn-export-ics-classes").addEventListener("click", () =>
    downloadIcsFile({
      universityId: university.id,
      universityName: university.acronym,
      schedule,
      semesterStart: startInp.value,
      weeks: Number(weeksInp.value) || 16,
      include: "class",
    })
  );
}

/* ============================================================================
   5. UNIVERSITIES EXPLORER & COMPARATOR VIEW
============================================================================ */
export function renderUniversitiesView(container, ctx) {
  const { universities, university, ui, onSwitchUniversity } = ctx;
  const regionFilter = ui.univRegionFilter || "all";
  const cmpAId = ui.compareA || "ufscar";
  const cmpBId = ui.compareB || "usp-eel";

  const filtered = universities.filter((u) => regionFilter === "all" || u.region === regionFilter);
  const cmpA = universities.find((u) => u.id === cmpAId) || universities[0];
  const cmpB = universities.find((u) => u.id === cmpBId) || universities[1];

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Engenharia Física no Brasil (11 Universidades Públicas)</h1>
        <p class="page-subtitle">Explore as instituições que oferecem graduação em Engenharia Física no país, compare ênfases e ative qualquer matriz no seu perfil.</p>
      </div>
    </div>

    <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px;">
      ${["all", "Sudeste", "Sul", "Centro-Oeste", "Norte"]
        .map(
          (reg) => `<button class="chip ${regionFilter === reg ? "active" : ""}" data-reg-filter="${reg}">${reg === "all" ? "Todas as Regiões (11)" : reg}</button>`
        )
        .join("")}
    </div>

    <div class="univ-cards-grid" style="margin-bottom:22px;">
      ${filtered
        .map((u) => {
          const isActive = u.id === university.id;
          return `
          <article class="card" style="display:flex;flex-direction:column;gap:10px;border-top:4px solid ${u.accentColor};">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
              <div>
                <div class="small muted">${esc(u.city)} / ${esc(u.state)} · ${esc(u.region)}</div>
                <h3 style="margin:2px 0 0;font-size:1.08rem;">${esc(u.acronym)} — ${esc(u.name)}</h3>
              </div>
              ${isActive ? `<span class="badge badge-completed">Ativa</span>` : ""}
            </div>
            <div class="small muted">${esc(u.institute)} · Fundado em ${u.foundedYear}</div>
            <p class="small" style="margin:0;">${esc(u.description)}</p>
            <div style="display:flex;flex-wrap:wrap;gap:5px;">
              ${u.emphases.map((em) => `<span class="subject-code">${esc(em)}</span>`).join("")}
            </div>
            <div style="margin-top:auto;padding-top:10px;border-top:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;">
              <span class="small muted">${u.subjects.length} disciplinas · ~${u.totalHours}h</span>
              <button class="btn btn-sm ${isActive ? "" : "btn-primary"}" data-activate-univ="${u.id}">
                ${isActive ? "Ver Grade Atual" : "Ativar esta Grade"}
              </button>
            </div>
          </article>
        `;
        })
        .join("")}
    </div>

    <div class="card">
      <h3 class="card-title">⚖️ Comparador de Matrizes Curriculares</h3>
      <div class="form-row-2" style="margin-bottom:14px;">
        <div class="field">
          <label for="cmp-a">Universidade A</label>
          <select id="cmp-a" class="select">
            ${universities.map((u) => `<option value="${u.id}" ${u.id === cmpA.id ? "selected" : ""}>${esc(u.acronym)} (${u.state})</option>`).join("")}
          </select>
        </div>
        <div class="field">
          <label for="cmp-b">Universidade B</label>
          <select id="cmp-b" class="select">
            ${universities.map((u) => `<option value="${u.id}" ${u.id === cmpB.id ? "selected" : ""}>${esc(u.acronym)} (${u.state})</option>`).join("")}
          </select>
        </div>
      </div>

      <div class="compare-grid">
        ${[cmpA, cmpB]
          .map(
            (u) => `
          <div style="padding:14px;border-radius:12px;background:var(--bg-elevated);border:1px solid var(--border);">
            <h4 style="margin:0 0 6px;">${esc(u.acronym)} — ${esc(u.city)}/${esc(u.state)}</h4>
            <div class="small muted" style="margin-bottom:8px;">${esc(u.institute)}</div>
            <div class="small"><strong>Disciplinas:</strong> ${u.subjects.length} · <strong>Carga:</strong> ~${u.totalHours}h</div>
            <div class="small" style="margin-top:6px;"><strong>Ênfases:</strong> ${u.emphases.map(esc).join(" · ")}</div>
            <div class="small" style="margin-top:8px;"><strong>Diferenciais do 8º–10º período:</strong></div>
            <ul class="small muted" style="margin:4px 0 0;padding-left:18px;">
              ${u.subjects
                .filter((s) => s.period >= 8)
                .slice(0, 6)
                .map((s) => `<li>${esc(s.code)} — ${esc(s.name)}</li>`)
                .join("")}
            </ul>
          </div>
        `
          )
          .join("")}
      </div>
    </div>
  `;

  container.querySelectorAll("[data-reg-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.univRegionFilter = btn.dataset.regFilter;
      ctx.rerender();
    });
  });

  container.querySelectorAll("[data-activate-univ]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await onSwitchUniversity(btn.dataset.activateUniv);
      ctx.onNavigate("grade");
    });
  });

  container.querySelector("#cmp-a").addEventListener("change", (e) => {
    ui.compareA = e.target.value;
    ctx.rerender();
  });
  container.querySelector("#cmp-b").addEventListener("change", (e) => {
    ui.compareB = e.target.value;
    ctx.rerender();
  });
}

/* ============================================================================
   6. PROFILE & SECURITY VIEW
============================================================================ */
export function renderProfileView(container, ctx) {
  const { user, universities, onSaveProfile, onLogout, onLogoutAll, onGoogleStart, onRevokeGoogle, onOpenGoogleConfig, onInstallPwa, onExportBackup, onImportBackup, isOffline, isLocalBackend, canInstallPwa, onToggleTheme } = ctx;
  const prefs = new Set(user.preferred_slots || []);

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Perfil Acadêmico & Segurança</h1>
        <p class="page-subtitle">Personalize sua universidade, turnos preferidos, vinculação com Google e controles de sessão.</p>
      </div>
      <div class="header-actions">
        <button class="btn" id="prof-theme-btn">🌓 Alternar Tema</button>
        <button class="btn btn-danger" id="prof-logout-btn">Sair da Conta</button>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;">
      <div class="card">
        <h3 class="card-title">Dados Acadêmicos</h3>
        <form id="profile-form" class="form-grid">
          <div class="form-row-2">
            <div class="field">
              <label for="prof-name">Nome completo</label>
              <input id="prof-name" type="text" class="input" value="${escAttr(user.name)}" required />
            </div>
            <div class="field">
              <label for="prof-email">E-mail (identificador)</label>
              <input id="prof-email" type="email" class="input" value="${escAttr(user.email)}" disabled />
            </div>
          </div>

          <div class="form-row-2">
            <div class="field">
              <label for="prof-univ">Universidade Principal</label>
              <select id="prof-univ" class="select">
                ${universities
                  .map(
                    (u) => `<option value="${u.id}" ${u.id === user.university_id ? "selected" : ""}>${esc(u.acronym)} — ${esc(u.name)}</option>`
                  )
                  .join("")}
              </select>
            </div>
            <div class="field">
              <label for="prof-period">Período Atual</label>
              <select id="prof-period" class="select">
                ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}" ${Number(user.current_period) === i + 1 ? "selected" : ""}>${i + 1}º Período</option>`).join("")}
              </select>
            </div>
          </div>

          <div class="form-row-2">
            <div class="field">
              <label for="prof-emphasis">Ênfase / Área de Concentração</label>
              <input id="prof-emphasis" type="text" class="input" value="${escAttr(user.emphasis || "")}" />
            </div>
            <div class="field">
              <label for="prof-goal">Meta Semanal de Estudo (horas)</label>
              <input id="prof-goal" type="number" min="2" max="60" class="input" value="${user.weekly_study_goal || 20}" />
            </div>
          </div>

          <div class="field">
            <label>Turnos Preferidos para Sugestão de Estudos</label>
            <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:4px;">
              ${[
                ["manha", "☀️ Manhã (08h–12h)"],
                ["tarde", "🌤️ Tarde (14h–18h)"],
                ["noite", "🌙 Noite (19h–22h)"],
                ["sabado", "📅 Sábado (09h–17h)"],
              ]
                .map(
                  ([val, label]) => `
                <label class="chip" style="padding:7px 12px;">
                  <input type="checkbox" name="pref-slot" value="${val}" ${prefs.has(val) ? "checked" : ""} />
                  <span>${label}</span>
                </label>
              `
                )
                .join("")}
            </div>
          </div>

          <div class="field">
            <label style="display:flex;align-items:flex-start;gap:8px;cursor:pointer;color:var(--text);">
              <input type="checkbox" id="prof-sync-period-sched" checked style="margin-top:3px;accent-color:var(--primary);" />
              <span>Ao mudar de período, concluir períodos anteriores, remover horários de matérias já cursadas e atualizar a agenda para o período escolhido</span>
            </label>
          </div>

          <div style="display:flex;justify-content:flex-end;gap:10px;margin-top:6px;">
            <button type="submit" class="btn btn-primary">Salvar Preferências</button>
          </div>
        </form>
      </div>

      <div class="card" style="display:flex;flex-direction:column;gap:14px;">
        <h3 class="card-title">
          <span>🔒 Segurança & Conta Google</span>
          <span class="badge ${user.google_connected ? "badge-completed" : "badge-available"}">
            ${user.google_connected ? "Vinculada" : "Não vinculada"}
          </span>
        </h3>

        <div style="display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;background:var(--bg-elevated);border:1px solid var(--border);">
          ${
            user.avatar_url
              ? `<img class="avatar-img" src="${escAttr(user.avatar_url)}" alt="${escAttr(user.name)}" />`
              : `<div class="avatar-circle">${esc((user.name || "EF").slice(0, 2).toUpperCase())}</div>`
          }
          <div style="min-width:0;flex:1;">
            <strong>${esc(user.name)}</strong>
            <div class="small muted">${esc(user.email)}</div>
            <div class="small muted">Provedor: <strong>${user.auth_provider === "google" ? "Google OAuth 2.0" : "E-mail/Senha"}</strong> · Agenda: <strong>${user.google_calendar_scope ? "Autorizada" : "Não autorizada"}</strong></div>
          </div>
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:8px;">
          ${
            user.google_connected
              ? `
            <button class="btn" id="prof-relink-google">🔄 Reautorizar Google + Agenda</button>
            <button class="btn btn-danger" id="prof-revoke-google">Desvincular e Revogar Google</button>
          `
              : `
            <button class="btn btn-google" id="prof-link-google" style="width:auto;">
              ${GOOGLE_G_SVG}
              <span>Vincular Conta Google + Agenda</span>
            </button>
          `
          }
          <button class="btn" id="prof-oauth-cfg">⚙️ Credenciais OAuth</button>
        </div>

        <div style="padding-top:12px;border-top:1px solid var(--border);">
          <div class="small" style="font-weight:600;margin-bottom:6px;">Proteções Ativas Nesta Conta</div>
          <ul class="small muted" style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:4px;">
            <li>Sessão autenticada por cookie <strong>HttpOnly + SameSite=Lax</strong> (sem tokens no localStorage)</li>
            <li>Proteção contra <strong>CSRF</strong> via token de dupla submissão (<span class="mono">X-CSRF-Token</span>)</li>
            <li>Fluxo Google protegido com <strong>PKCE (SHA-256)</strong> e <span class="mono">state</span> de uso único</li>
            <li>Tokens de acesso/refresh do Google armazenados <strong>criptografados no servidor</strong></li>
          </ul>
          <div style="margin-top:12px;">
            <button class="btn btn-sm" id="prof-logout-all">🛡️ Encerrar Outras Sessões Ativas</button>
          </div>
        </div>
      </div>

      <div class="card" style="display:flex;flex-direction:column;gap:12px;">
        <h3 class="card-title">
          <span>📲 App Offline & Backup entre Dispositivos</span>
          <span class="badge ${isOffline ? "badge-available" : "badge-completed"}">
            ${isOffline ? "Sem Internet (Offline)" : isLocalBackend ? "Servidor Local SQLite" : "PWA Offline no Dispositivo"}
          </span>
        </h3>
        <p class="small muted" style="margin:0;">
          Funciona 100% offline no <strong>macOS</strong>, <strong>Windows 11</strong>, <strong>iPhone</strong> e <strong>Android</strong>. Exporte seu backup <code>.json</code> para transferir sua grade, progresso e horários entre aparelhos sem depender da nuvem.
        </p>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
          <button class="btn btn-primary" id="prof-install-pwa">
            ${canInstallPwa ? "📲 Instalar App Offline Agora" : "📲 Instalar no Celular / PC (Offline)"}
          </button>
          <button class="btn" id="prof-export-backup">⬇️ Exportar Backup (.json)</button>
          <label class="btn" style="cursor:pointer;">
            ⬆️ Importar Backup (.json)
            <input id="prof-import-backup" type="file" accept=".json,application/json" style="display:none;" />
          </label>
        </div>
      </div>
    </div>
  `;

  container.querySelector("#prof-theme-btn").addEventListener("click", onToggleTheme);
  container.querySelector("#prof-logout-btn").addEventListener("click", onLogout);
  container.querySelector("#prof-oauth-cfg").addEventListener("click", onOpenGoogleConfig);
  container.querySelector("#prof-logout-all").addEventListener("click", onLogoutAll);
  container.querySelector("#prof-install-pwa").addEventListener("click", () => onInstallPwa && onInstallPwa());
  container.querySelector("#prof-export-backup").addEventListener("click", () => onExportBackup && onExportBackup());
  container.querySelector("#prof-import-backup").addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (file && onImportBackup) onImportBackup(file);
    e.target.value = "";
  });

  const linkBtn = container.querySelector("#prof-link-google") || container.querySelector("#prof-relink-google");
  if (linkBtn) {
    linkBtn.addEventListener("click", () => onGoogleStart({ calendar: true, mode: "link", next: "perfil" }));
  }

  const revokeBtn = container.querySelector("#prof-revoke-google");
  if (revokeBtn) {
    revokeBtn.addEventListener("click", onRevokeGoogle);
  }

  container.querySelector("#profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const selectedSlots = Array.from(container.querySelectorAll('input[name="pref-slot"]:checked')).map((c) => c.value);
    const syncSched = Boolean(container.querySelector("#prof-sync-period-sched")?.checked);
    await onSaveProfile({
      name: container.querySelector("#prof-name").value,
      university_id: container.querySelector("#prof-univ").value,
      current_period: Number(container.querySelector("#prof-period").value),
      emphasis: container.querySelector("#prof-emphasis").value,
      weekly_study_goal: Number(container.querySelector("#prof-goal").value) || 20,
      preferred_slots: selectedSlots.length ? selectedSlots : ["tarde", "noite"],
      syncScheduleWithPeriod: syncSched,
    });
  });
}
