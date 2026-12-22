/**
 * EngFísica Brasil — Application entry point, state store, hash router,
 * shell renderer, Google OAuth setup modal, and global notifications.
 */

import { api, isBackendCached } from "./api.js";
import { renderBrazilMapView } from "./brazil-map.js";
import { renderCourseStatsView } from "./course-stats.js";
import { openAboutCreditsModal, renderAppFooterHtml } from "./credits.js";
import { renderDiagramView } from "./diagram.js";
import { renderSubjectDrawer } from "./drawer-subject.js";
import { revokeGisSession, signInWithGooglePublic, syncScheduleWithGis } from "./google-auth.js";
import { buildEnrichedCurriculum, computeMetrics } from "./graph.js";
import { initPhysicsBackground } from "./physics-bg.js";
import { pomodoroEngine, renderFloatingPomodoroBar, renderPomodoroView } from "./pomodoro.js";
import { DAYS_PT, generateClassScheduleForSubjects, hasConflict, toMinutes } from "./scheduler.js";
import {
  renderAuthView,
  renderCurriculumView,
  renderDashboardView,
  renderProfileView,
  renderScheduleView,
  renderUniversitiesView,
} from "./views.js";
import { renderWorldMapView } from "./world-map.js";

const ROUTES = ["dashboard", "grade", "diagrama", "mapa", "mundo", "dados", "pomodoro", "horarios", "universidades", "perfil"];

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

let deferredInstallPrompt = null;
let physicsBg = null;
let livePomodoroUpdater = null;

function getBgModeLabel(mode = physicsBg?.getMode?.()) {
  if (mode === "subtle") return "Sutil";
  if (mode === "off") return "Desligado";
  return "Dinâmico";
}

function cycleBgMode() {
  if (!physicsBg) return;
  const next = physicsBg.cycleMode();
  showToast(`Fundo Engenharia Física: ${getBgModeLabel(next)}`, "info");
  render();
}

const store = {
  catalog: null,
  universities: [],
  brazilMap: { states: [] },
  courseStats: { universities: [] },
  worldMap: { countries: [] },
  worldUniversities: { universities: [] },
  socialFeed: { youtube: { videos: [] }, instagram: { posts: [] } },
  changelog: { entries: [] },
  user: null,
  googleStatus: { configured: false, redirectUri: "", clientIdHint: "" },
  oauthError: "",
  isOffline: typeof navigator !== "undefined" ? !navigator.onLine : false,
  userState: { universityId: "ufscar", progress: {}, schedule: [], customSubjects: [], studySessions: [] },
  route: "dashboard",
  ui: {
    authTab: "login",
    gradeSearch: "",
    gradeStatusFilter: "all",
    gradeAxisFilter: "all",
    gradePeriodFilter: 0,
    diagramSelectedId: null,
    diagramCritical: false,
    diagramColorMode: "status",
    diagramSearch: "",
    diagramTransform: null,
    drawerSubjectId: null,
    drawerTab: "ementa",
    drawerQuadroFilter: "all",
    activeQuadroId: "quadro_1",
    mobileScheduleDay: 1,
    semesterStart: new Date().toISOString().slice(0, 10),
    semesterWeeks: 16,
    univRegionFilter: "all",
    compareA: "ufscar",
    compareB: "usp-eel",
    mapSelectedId: "ufscar",
    mapRegionFilter: "all",
    mapPhotoIdx: 0,
    mapTransform: null,
    worldSelectedId: "ist-lisboa",
    worldContinentFilter: "all",
    worldTransform: null,
    statsUniversityFilter: "all",
    statsEmployerSector: "all",
  },
};

const appEl = document.getElementById("app");
const drawerEl = document.getElementById("subject-drawer");
const drawerBackdrop = document.getElementById("drawer-backdrop");
const modalEl = document.getElementById("app-modal");
const modalBackdrop = document.getElementById("modal-backdrop");
const pomoMiniBar = document.getElementById("pomo-mini-bar");
const toastContainer = document.getElementById("toast-container");

function showToast(msg, type = "info") {
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.textContent = msg;
  toastContainer.appendChild(el);
  setTimeout(() => {
    el.remove();
  }, 4000);
}

function initTheme() {
  const saved = localStorage.getItem("engfisica_theme") || "dark";
  document.documentElement.setAttribute("data-theme", saved);
}

function toggleTheme() {
  const cur = document.documentElement.getAttribute("data-theme") || "dark";
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("engfisica_theme", next);
  physicsBg?.setTheme(next);
}

function activeUniversity() {
  const uid = store.user?.university_id || "ufscar";
  return store.universities.find((u) => u.id === uid) || store.universities[0];
}

function parseHashRoute() {
  const hash = (window.location.hash || "").replace(/^#/, "");
  return ROUTES.includes(hash) ? hash : "dashboard";
}

function navigate(route) {
  store.route = ROUTES.includes(route) ? route : "dashboard";
  window.location.hash = `#${store.route}`;
  render();
}

async function loadCurrentUniversityState() {
  if (!store.user) return;
  const uid = store.user.university_id || "ufscar";
  store.userState = await api.getState(store.user.id, uid);
}

async function startGoogleOAuth({ calendar = true, mode = "login", next = "dashboard" } = {}) {
  if (store.isOffline || (typeof navigator !== "undefined" && navigator.onLine === false)) {
    showToast("Você está offline. Conecte-se à internet para entrar com o Google (ou use conta local offline).", "info");
    return;
  }

  if (store.googleStatus?.serverConfigured && isBackendCached()) {
    const params = new URLSearchParams({
      calendar: calendar ? "1" : "0",
      mode,
      next,
    });
    window.location.href = `/api/auth/google/start?${params.toString()}`;
    return;
  }

  if (store.googleStatus?.publicClientId) {
    try {
      showToast("Abrindo autorização segura do Google...", "info");
      const res = await signInWithGooglePublic({
        clientId: store.googleStatus.publicClientId,
        includeCalendar: calendar,
      });
      store.user = await api.loginOrLinkGoogleLocal(res.profile, {
        includeCalendar: res.hasCalendarScope,
        currentUser: mode === "link" ? store.user : null,
        universities: store.universities,
      });
      store.oauthError = "";
      await loadCurrentUniversityState();
      if (mode === "login") {
        store.route = ROUTES.includes(next) ? next : "dashboard";
        window.location.hash = `#${store.route}`;
      }
      showToast(
        res.hasCalendarScope
          ? `Conta Google (${store.user.name.split(" ")[0]}) e Google Agenda conectados!`
          : `Conectado com Google (${store.user.name.split(" ")[0]})!`,
        "success"
      );
      render();
    } catch (err) {
      showToast(err.message || "Falha ao autenticar com o Google.", "error");
    }
    return;
  }

  openGoogleConfigModal({ autoContinueAfterSave: { calendar, mode, next } });
}

async function runServerGoogleSync(semesterStart, weeks) {
  const univ = activeUniversity();
  try {
    showToast("Sincronizando grade com seu Google Agenda...", "info");
    if (store.googleStatus?.serverConfigured && isBackendCached()) {
      const res = await api.syncGoogleCalendarServer({
        universityId: univ.id,
        semesterStart,
        weeks,
      });
      showToast(`Google Agenda atualizado: ${res.created} criado(s), ${res.updated} atualizado(s)!`, "success");
      return;
    }
    if (store.googleStatus?.publicClientId) {
      const res = await syncScheduleWithGis({
        clientId: store.googleStatus.publicClientId,
        schedule: store.userState.schedule || [],
        universityId: univ.id,
        universityName: univ.acronym,
        semesterStart,
        weeks,
      });
      showToast(`Google Agenda atualizado: ${res.created} criado(s), ${res.updated} atualizado(s)!`, "success");
      return;
    }
    throw new Error("Conecte sua conta Google antes de sincronizar.");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function revokeGoogleAccess() {
  try {
    revokeGisSession();
    const res = await api.revokeGoogle(store.user?.id);
    if (res.user) store.user = res.user;
    showToast("Conta Google desvinculada e tokens revogados com segurança.", "info");
    render();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function logoutOtherSessions() {
  try {
    await api.logoutAllSessions();
    showToast("Todas as outras sessões foram encerradas.", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

function getDerivedContext() {
  const university = activeUniversity();
  const curriculum = buildEnrichedCurriculum(university, store.catalog, store.userState);
  const metrics = computeMetrics(curriculum.subjects, curriculum.axes);
  return {
    user: store.user,
    universities: store.universities,
    university,
    curriculum,
    metrics,
    schedule: store.userState.schedule || [],
    studySessions: store.userState.studySessions || [],
    focusTracker: store.userState.focusTracker || null,
    brazilMap: store.brazilMap,
    courseStats: store.courseStats,
    worldMap: store.worldMap,
    worldUniversities: store.worldUniversities,
    changelog: store.changelog,
    isAuthenticated: Boolean(store.user),
    ui: store.ui,
    googleStatus: store.googleStatus,
    rerender: render,
    onNavigate: navigate,
    onToggleTheme: toggleTheme,
    onOpenDetail: openSubjectDrawer,
    onCycleStatus: cycleSubjectStatus,
    onSwitchUniversity: switchUniversity,
    onOpenOnboardingModal: openOnboardingModal,
    onOpenCustomSubjectModal: openCustomSubjectModal,
    onMarkPeriodCompleted: markPeriodCompleted,
    onOpenAddScheduleModal: openScheduleModal,
    onEditScheduleItem: (id) => {
      const item = (store.userState.schedule || []).find((s) => s.id === id);
      if (item) openScheduleModal(item);
    },
    onDeleteScheduleItem: deleteScheduleItem,
    onAutoSuggestWeek: openAutoSuggestModal,
    onOpenClearScheduleModal: openClearScheduleModal,
    onSyncPeriod: (period) => syncToPeriod(period, { markNext: true, updateSchedule: true }),
    onGoogleStart: startGoogleOAuth,
    onOpenGoogleConfig: () => openGoogleConfigModal(),
    onServerGoogleSync: runServerGoogleSync,
    onRevokeGoogle: revokeGoogleAccess,
    onLogoutAll: logoutOtherSessions,
    onInstallPwa: handleInstallPwa,
    onExportBackup: exportUserBackup,
    onImportBackup: importUserBackup,
    isOffline: store.isOffline,
    isLocalBackend: isBackendCached(),
    canInstallPwa: Boolean(deferredInstallPrompt),
    bgModeLabel: getBgModeLabel(),
    onCycleBgMode: cycleBgMode,
    onAddStudySession: addStudySession,
    onUpdateStudySession: updateStudySession,
    onDeleteStudySession: deleteStudySession,
    onClearStudySessions: clearStudySessions,
    onSaveFocusTracker: saveFocusTracker,
    onOpenAboutModal: openAboutModal,
    onOpenPhotoLightbox: openPhotoLightbox,
    onSaveProfile: saveProfile,
    onLogout: handleLogout,
  };
}

async function handleInstallPwa() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    const choice = await deferredInstallPrompt.userChoice.catch(() => ({ outcome: "dismissed" }));
    if (choice.outcome === "accepted") {
      deferredInstallPrompt = null;
      showToast("EngFísica Brasil instalado para uso offline!", "success");
      render();
      return;
    }
  }
  openPwaInstallModal();
}

function exportUserBackup() {
  if (!store.user) return;
  const univ = activeUniversity();
  api.exportBackup(store.user, univ.id, store.userState);
  showToast(`Backup exportado (${univ.acronym})! Guarde o .json para restaurar em outro aparelho.`, "success");
}

async function importUserBackup(file) {
  if (!file || !store.user) return;
  try {
    const text = await file.text();
    const parsed = JSON.parse(text);
    const targetUniv = await api.importBackup(store.user.id, activeUniversity().id, parsed);
    store.user = await api.restoreSession(store.universities) || { ...store.user, university_id: targetUniv };
    store.user.university_id = targetUniv;
    await loadCurrentUniversityState();
    showToast("Backup restaurado com sucesso neste dispositivo!", "success");
    render();
  } catch (err) {
    showToast(err.message || "Falha ao importar backup.", "error");
  }
}

async function addStudySession(payload) {
  if (!store.user) return;
  const univ = activeUniversity();
  try {
    const created = await api.addStudySession(store.user.id, univ.id, payload);
    store.userState.studySessions = [created, ...(store.userState.studySessions || [])];
    const icon = payload.mode === "manual" ? "✍️" : payload.mode === "stopwatch" ? "⏱️" : "🍅";
    showToast(`${icon} ${created.durationMinutes} min anotados em ${created.subjectName}!`, "success");
    render();
  } catch (err) {
    showToast(err.message || "Não foi possível salvar a sessão de estudo.", "error");
  }
}

async function updateStudySession(id, patch) {
  if (!store.user) return;
  const univ = activeUniversity();
  try {
    const updated = await api.updateStudySession(store.user.id, univ.id, id, patch);
    if (updated) {
      store.userState.studySessions = (store.userState.studySessions || []).map((s) =>
        String(s.id) === String(id) ? updated : s
      );
    }
    showToast("Registro de tempo atualizado!", "success");
    render();
  } catch (err) {
    showToast(err.message || "Não foi possível atualizar o registro.", "error");
  }
}

async function saveFocusTracker(nextTracker) {
  if (!store.user) return;
  const univ = activeUniversity();
  try {
    const saved = await api.saveFocusTracker(store.user.id, univ.id, nextTracker);
    store.userState.focusTracker = saved;
    showToast("Preferências de foco, metas e tarefas salvas!", "success");
    render();
  } catch (err) {
    showToast(err.message || "Não foi possível salvar metas e tarefas.", "error");
  }
}

async function deleteStudySession(id) {
  if (!store.user) return;
  const univ = activeUniversity();
  await api.deleteStudySession(store.user.id, univ.id, id);
  store.userState.studySessions = (store.userState.studySessions || []).filter((s) => s.id !== id);
  showToast("Registro de estudo removido.", "info");
  render();
}

async function clearStudySessions() {
  if (!store.user) return;
  const univ = activeUniversity();
  const res = await api.clearStudySessions(store.user.id, univ.id);
  store.userState.studySessions = [];
  showToast(`${res.deleted ?? 0} registro(s) de estudo removidos.`, "info");
  render();
}

function openAboutModal(initialTab = "author") {
  openAboutCreditsModal(modalEl, modalBackdrop, {
    changelog: store.changelog,
    initialTab,
    onClose: closeModal,
    onOpenInstall: () => openPwaInstallModal(),
  });
}

function openPhotoLightbox(photo) {
  if (!photo) return;
  const isLogo = Boolean(photo.isLogo) || /-logo\./i.test(photo.src || "");
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.classList.add("app-modal-wide");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
      <div>
        <h3 style="margin:0;">${esc(photo.university || "Campus")}</h3>
        <div class="small muted">${esc(photo.caption || "")} · ${esc(photo.credit || "")}</div>
      </div>
      <button type="button" class="btn btn-icon" id="lightbox-close" aria-label="Fechar">✕</button>
    </div>
    <div style="text-align:center;">
      <img class="${isLogo ? "photo-is-logo" : ""}" src="${escAttr(photo.src)}" alt="${escAttr(photo.caption || "")}" style="max-width:100%;max-height:70vh;border-radius:12px;border:1px solid var(--border);" />
    </div>
  `;
  modalEl.querySelector("#lightbox-close").onclick = () => {
    modalEl.classList.remove("app-modal-wide");
    closeModal();
  };
}

function openVideoModal(video) {
  if (!video || !video.id) return;
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.classList.add("app-modal-wide");
  const isOffline = store.isOffline || (typeof navigator !== "undefined" && navigator.onLine === false);
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
      <div style="min-width:0;">
        <h3 style="margin:0;font-size:1rem;">📺 ${esc(video.title)}</h3>
        <div class="small muted">Bruno Macedo (@brunohdmacedo) · YouTube</div>
      </div>
      <button type="button" class="btn btn-icon" id="video-modal-close" aria-label="Fechar">✕</button>
    </div>
    ${
      isOffline
        ? `<div class="card" style="padding:18px;text-align:center;">
            <p class="small muted" style="margin:0 0 10px;">Você está offline no momento. Conecte-se à internet para reproduzir o vídeo do YouTube.</p>
            <a href="${escAttr(video.url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Abrir no YouTube ↗</a>
          </div>`
        : `<div class="social-video-embed-wrap">
            <iframe
              src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(video.id)}?autoplay=1"
              title="${escAttr(video.title)}"
              frameborder="0"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          </div>
          <div style="margin-top:10px;display:flex;justify-content:flex-end;gap:8px;">
            <a href="${escAttr(video.url)}" target="_blank" rel="noopener" class="btn btn-sm">Abrir no YouTube ↗</a>
            <button type="button" class="btn btn-primary btn-sm" id="video-modal-ok">Fechar</button>
          </div>`
    }
  `;
  const closeClean = () => {
    modalEl.classList.remove("app-modal-wide");
    closeModal();
  };
  modalEl.querySelector("#video-modal-close").onclick = closeClean;
  modalEl.querySelector("#video-modal-ok")?.addEventListener("click", closeClean);
}

function openInstagramModal(post) {
  if (!post) return;
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.classList.add("app-modal-wide");
  const isOffline = store.isOffline || (typeof navigator !== "undefined" && navigator.onLine === false);
  const embedSrc = post.embedUrl || `https://www.instagram.com/${post.kind || "p"}/${encodeURIComponent(post.code || "")}/embed/captioned/`;
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
      <div style="min-width:0;">
        <h3 style="margin:0;font-size:1rem;">📸 Instagram · @brunohdmacedo</h3>
        <div class="small muted">${esc(post.kind === "reel" ? "Reel oficial" : "Publicação oficial")}</div>
      </div>
      <button type="button" class="btn btn-icon" id="ig-modal-close" aria-label="Fechar">✕</button>
    </div>
    ${
      isOffline
        ? `<div class="card" style="padding:14px;text-align:center;">
            <img src="${escAttr(post.image)}" alt="${escAttr(post.title)}" style="max-width:100%;max-height:52vh;border-radius:10px;margin-bottom:10px;" />
            <p class="small muted" style="margin:0 0 10px;">${esc(post.caption)}</p>
            <a href="${escAttr(post.url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Abrir no Instagram ↗</a>
          </div>`
        : `<div class="social-ig-embed-wrap">
            <iframe
              src="${escAttr(embedSrc)}"
              title="${escAttr(post.title || "Post Instagram @brunohdmacedo")}"
              frameborder="0"
              scrolling="yes"
              allowtransparency="true"
            ></iframe>
          </div>
          <div style="margin-top:10px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="small muted">Embed oficial do Instagram (carregado sob demanda)</span>
            <div style="display:flex;gap:8px;">
              <a href="${escAttr(post.url)}" target="_blank" rel="noopener" class="btn btn-sm">Abrir no Instagram ↗</a>
              <button type="button" class="btn btn-primary btn-sm" id="ig-modal-ok">Fechar</button>
            </div>
          </div>`
    }
  `;
  const closeClean = () => {
    modalEl.classList.remove("app-modal-wide");
    closeModal();
  };
  modalEl.querySelector("#ig-modal-close").onclick = closeClean;
  modalEl.querySelector("#ig-modal-ok")?.addEventListener("click", closeClean);
}

function openPwaInstallModal() {
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.classList.add("app-modal-wide");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <h3 style="margin:0;">⬇️ Downloads &amp; Instalação Offline (Windows, macOS, Linux e Celular)</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <p class="small muted" style="margin-top:0;">
      O aplicativo armazena todas as grades, ementas, bibliografias, diagramas, Pomodoro e seus dados no próprio dispositivo, funcionando 100% sem internet:
    </p>
    <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
      <a href="https://github.com/brunohdmacedo/engfisica/releases" target="_blank" rel="noopener" class="btn btn-primary btn-sm">📦 Baixar em GitHub Releases</a>
      <a href="https://github.com/brunohdmacedo/engfisica/actions/workflows/build-desktop.yml" target="_blank" rel="noopener" class="btn btn-sm">⚙️ Últimos Builds (Win · Mac · Linux)</a>
      <a href="https://github.com/brunohdmacedo/engfisica/archive/refs/heads/main.zip" target="_blank" rel="noopener" class="btn btn-sm">🧩 Código-Fonte (.zip)</a>
    </div>
    <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:14px;">
      <div class="card" style="padding:11px;">
        <strong>🪟 Windows 11 / 10 (Offline nativo .exe)</strong>
        <div class="small muted">• Baixe <span class="mono">EngFisicaBrasil.exe</span> ou <span class="mono">EngFisicaBrasil-Windows-x64.zip</span> — dados salvos em <span class="mono">%APPDATA%\\EngFisicaBrasil</span>.<br>• Se o SmartScreen avisar, clique em <strong>Mais informações → Executar assim mesmo</strong>.</div>
      </div>
      <div class="card" style="padding:11px;border-color:var(--available);">
        <strong>🍏 macOS (Offline nativo .app / .dmg / .command)</strong>
        <div class="small muted">• Baixe <span class="mono">EngFisicaBrasil-macOS.dmg</span> ou <span class="mono">.zip</span> e mova <strong>EngFisicaBrasil.app</strong> para <span class="mono">/Applications</span> (ou use <span class="mono">Abrir_EngFisica_macOS.command</span>).</div>
        <div class="macos-notice-inline">
          <div class="small"><strong>⚠️ Erro de assinatura / Gatekeeper no macOS?</strong> Abra o <strong>Terminal</strong> e execute:</div>
          <div class="cmd-copy-row" style="margin-top:6px;">
            <code class="cmd-code">xattr -cr /Applications/EngFisicaBrasil.app</code>
            <button type="button" class="btn btn-primary btn-sm" id="modal-copy-xattr">📋 Copiar</button>
          </div>
        </div>
      </div>
      <div class="card" style="padding:11px;">
        <strong>🐧 Linux (Offline nativo binário / .deb / .tar.gz / .sh)</strong>
        <div class="small muted">• Instale <span class="mono">EngFisicaBrasil-Linux-x64.deb</span> (<span class="mono">sudo dpkg -i EngFisicaBrasil-Linux-x64.deb</span>), extraia o <span class="mono">.tar.gz</span> ou execute <span class="mono">./Abrir_EngFisica_Linux.sh</span>.</div>
      </div>
      <div class="card" style="padding:11px;${isIOS ? "border-color:var(--primary);" : ""}">
        <strong>🤖 Android (.apk) &amp; 🍎 iPhone / iPad (iOS .ipa / PWA)</strong>
        <div class="small muted">• <strong>Android Nativo:</strong> baixe <span class="mono">EngFisicaBrasil-*-Android.apk</span> em GitHub Releases e toque para instalar (ou instale via Chrome → <strong>⋮ → Instalar aplicativo</strong>).<br>• <strong>iOS (iPhone/iPad):</strong> instale em 1 toque no Safari (<strong>Compartilhar □↑ → Adicionar à Tela de Início</strong>) ou baixe <span class="mono">iOS-unsigned.ipa</span> (AltStore/Sideloadly) / <span class="mono">iOS-Xcode.zip</span> em Releases.</div>
      </div>
    </div>
    <div style="text-align:right;">
      <button class="btn btn-primary" id="pwa-ok-close">Entendi</button>
    </div>
  `;
  const closeClean = () => {
    modalEl.classList.remove("app-modal-wide");
    closeModal();
  };
  modalEl.querySelector("#modal-close").onclick = closeClean;
  modalEl.querySelector("#pwa-ok-close").onclick = closeClean;
  modalEl.querySelector("#modal-copy-xattr")?.addEventListener("click", async () => {
    const cmd = "xattr -cr /Applications/EngFisicaBrasil.app";
    try {
      await navigator.clipboard.writeText(cmd);
      showToast("Comando macOS copiado para a área de transferência!", "success");
    } catch {
      window.prompt("Copie o comando abaixo:", cmd);
    }
  });
}

function render() {
  if (!store.catalog || !store.universities.length) return;

  if (!store.user) {
    livePomodoroUpdater = null;
    pomoMiniBar?.classList.add("hidden");
    closeDrawer();

    if (store.route === "mapa" || store.route === "dados" || store.route === "mundo") {
      const latestVersion = store.changelog?.entries?.[0]?.version || "v1.9";
      appEl.innerHTML = `
        <div class="public-explorer-shell">
          <header class="novidades-topbar">
            <div class="novidades-topbar-inner" style="max-width:1420px;">
              <a href="./" class="brand-box" id="pub-brand-home" style="padding:0;text-decoration:none;color:inherit;">
                <div class="brand-logo">
                  <svg width="22" height="22" viewBox="0 0 64 64" fill="none" aria-hidden="true">
                    <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#38bdf8" stroke-width="4" transform="rotate(30 32 32)"/>
                    <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#818cf8" stroke-width="4" transform="rotate(-30 32 32)"/>
                    <circle cx="32" cy="32" r="5" fill="#38bdf8"/>
                  </svg>
                </div>
                <div>
                  <div class="brand-title">EngFísica Brasil</div>
                  <div class="brand-sub">Exploração Pública</div>
                </div>
              </a>
              <button type="button" class="btn btn-sm mobile-menu-toggle" id="pub-menu-btn" aria-expanded="false" aria-controls="pub-site-nav" aria-label="Abrir menu de navegação">☰ Menu</button>
              <nav class="novidades-nav" id="pub-site-nav" aria-label="Navegação pública">
                <button type="button" class="btn btn-sm" id="pub-back-auth">🏠 Início / Login</button>
                <button type="button" class="btn btn-sm ${store.route === "mapa" ? "btn-primary" : ""}" id="pub-nav-mapa">🗺️ Brasil</button>
                <button type="button" class="btn btn-sm ${store.route === "mundo" ? "btn-primary" : ""}" id="pub-nav-mundo">🌍 Mundo</button>
                <button type="button" class="btn btn-sm ${store.route === "dados" ? "btn-primary" : ""}" id="pub-nav-dados">📈 Dados &amp; Censo</button>
                <a href="./novidades.html" class="btn btn-sm">📋 Datalog</a>
                <a href="./privacidade.html" class="btn btn-sm">🔒 Privacidade</a>
                <a href="./termos.html" class="btn btn-sm">📜 Termos</a>
                <button type="button" class="btn btn-sm" id="pub-theme-btn">🌓 Tema</button>
              </nav>
            </div>
          </header>
          <main class="page-content" id="pub-page-content"></main>
          ${renderAppFooterHtml(latestVersion)}
        </div>
      `;
      const pubMenuBtn = appEl.querySelector("#pub-menu-btn");
      const pubSiteNav = appEl.querySelector("#pub-site-nav");
      if (pubMenuBtn && pubSiteNav) {
        pubMenuBtn.addEventListener("click", () => {
          const open = pubSiteNav.classList.toggle("is-open");
          pubMenuBtn.setAttribute("aria-expanded", String(open));
        });
      }
      appEl.querySelector("#pub-brand-home")?.addEventListener("click", (e) => {
        e.preventDefault();
        store.route = "dashboard";
        window.location.hash = "";
        render();
      });
      appEl.querySelector("#pub-nav-mapa").addEventListener("click", () => navigate("mapa"));
      appEl.querySelector("#pub-nav-mundo").addEventListener("click", () => navigate("mundo"));
      appEl.querySelector("#pub-nav-dados").addEventListener("click", () => navigate("dados"));
      appEl.querySelector("#pub-theme-btn").addEventListener("click", toggleTheme);
      appEl.querySelector("#pub-back-auth").addEventListener("click", () => {
        store.route = "dashboard";
        window.location.hash = "";
        render();
      });
      appEl.querySelector("#app-footer-datalog")?.addEventListener("click", () => openAboutModal("datalog"));
      appEl.querySelector("#app-footer-author")?.addEventListener("click", () => openAboutModal("author"));
      appEl.querySelector("#app-footer-credits")?.addEventListener("click", () => openAboutModal("credits"));
      appEl.querySelector("#app-footer-install")?.addEventListener("click", handleInstallPwa);

      const pubCtx = {
        university: store.universities[0],
        brazilMap: store.brazilMap,
        courseStats: store.courseStats,
        worldMap: store.worldMap,
        worldUniversities: store.worldUniversities,
        ui: store.ui,
        isAuthenticated: false,
        rerender: render,
        onNavigate: navigate,
        onOpenPhotoLightbox: openPhotoLightbox,
      };
      const pubEl = document.getElementById("pub-page-content");
      if (store.route === "mapa") renderBrazilMapView(pubEl, pubCtx);
      else if (store.route === "mundo") renderWorldMapView(pubEl, pubCtx);
      else renderCourseStatsView(pubEl, pubCtx);
      return;
    }

    renderAuthView(appEl, {
      universities: store.universities,
      changelog: store.changelog,
      socialFeed: store.socialFeed,
      ui: store.ui,
      googleStatus: store.googleStatus,
      oauthError: store.oauthError,
      rerender: render,
      onNavigate: navigate,
      onToggleTheme: toggleTheme,
      bgModeLabel: getBgModeLabel(),
      onCycleBgMode: cycleBgMode,
      onGoogleStart: startGoogleOAuth,
      onOpenGoogleConfig: () => openGoogleConfigModal(),
      onInstallPwa: handleInstallPwa,
      onOpenAboutModal: openAboutModal,
      onOpenVideo: openVideoModal,
      onOpenInstagram: openInstagramModal,
      onLogin: async (email, password) => {
        store.user = await api.login(email, password, store.universities);
        store.oauthError = "";
        await loadCurrentUniversityState();
        store.route = "dashboard";
        window.location.hash = "#dashboard";
        showToast(`Bem-vindo(a), ${store.user.name.split(" ")[0]}!`, "success");
        render();
      },
      onRegister: async (payload) => {
        store.user = await api.register(payload, store.universities);
        store.oauthError = "";
        await loadCurrentUniversityState();
        store.route = "dashboard";
        window.location.hash = "#dashboard";
        showToast("Conta criada com sucesso! Marque seus períodos já cursados.", "success");
        render();
      },
      onDemoLogin: async () => {
        store.user = await api.login("demo@engfisica.br", "engfisica2026", store.universities);
        store.oauthError = "";
        await loadCurrentUniversityState();
        store.route = "dashboard";
        window.location.hash = "#dashboard";
        showToast("Conectado à conta demo da UFSCar (5º período)!", "success");
        render();
      },
    });
    const rawHash = (window.location.hash || "").replace(/^#/, "");
    if (["downloads", "plataformas", "novidades", "autor", "comunidade"].includes(rawHash)) {
      requestAnimationFrame(() => {
        document.getElementById(rawHash)?.scrollIntoView({ behavior: "smooth" });
      });
    }
    return;
  }

  const ctx = getDerivedContext();
  const initials = (store.user.name || "EF")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((n) => n[0].toUpperCase())
    .join("");

  const navItems = [
    ["dashboard", "📊", "Painel Geral"],
    ["grade", "📚", "Grade & Ementas"],
    ["diagrama", "🕸️", "Diagrama"],
    ["mapa", "🗺️", "Mapa do Brasil"],
    ["mundo", "🌍", "No Mundo"],
    ["dados", "📈", "Dados & Censo"],
    ["pomodoro", "⏱️", "Foco & Metas"],
    ["horarios", "🗓️", "Horários & Agenda"],
    ["universidades", "🏛️", "Universidades"],
    ["perfil", "⚙️", "Perfil & Segurança"],
  ];

  const mobileBottomNavItems = [
    ["dashboard", "📊", "Painel"],
    ["grade", "📚", "Grade"],
    ["mapa", "🗺️", "Brasil"],
    ["mundo", "🌍", "Mundo"],
  ];

  const latestVersion = store.changelog?.entries?.[0]?.version || "v1.9";

  const avatarHtml = store.user.avatar_url
    ? `<img class="avatar-img" src="${escAttr(store.user.avatar_url)}" alt="${escAttr(store.user.name)}" />`
    : `<div class="avatar-circle">${esc(initials)}</div>`;

  appEl.innerHTML = `
    <aside class="sidebar">
      <div class="brand-box">
        <div class="brand-logo">
          <svg width="22" height="22" viewBox="0 0 64 64" fill="none">
            <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#38bdf8" stroke-width="4" transform="rotate(30 32 32)"/>
            <ellipse cx="32" cy="32" rx="22" ry="9" stroke="#818cf8" stroke-width="4" transform="rotate(-30 32 32)"/>
            <circle cx="32" cy="32" r="5" fill="#38bdf8"/>
          </svg>
        </div>
        <div>
          <div class="brand-title">EngFísica Brasil</div>
          <div class="brand-sub">Matriz & Planejamento</div>
        </div>
      </div>

      <div class="univ-pill-card" id="sidebar-univ-pill" title="Trocar ou explorar universidades">
        <div class="univ-pill-label">Universidade Ativa</div>
        <div class="univ-pill-main">
          <span style="display:flex;align-items:center;gap:7px;">
            <span class="univ-dot" style="background:${ctx.university.accentColor}"></span>
            <span>${esc(ctx.university.acronym)}</span>
          </span>
          <span class="small muted">${ctx.metrics.pct}%</span>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Navegação principal">
        ${navItems
          .map(
            ([key, icon, label]) => `
          <button class="nav-btn ${store.route === key ? "active" : ""}" data-nav="${key}">
            <span class="nav-icon">${icon}</span>
            <span>${label}</span>
          </button>
        `
          )
          .join("")}
      </nav>

      <div class="sidebar-footer">
        <div style="display:flex;gap:6px;">
          <button class="btn btn-sm" id="sidebar-theme-btn" style="flex:1;">🌓 Tema</button>
          <button class="btn btn-sm" id="sidebar-bg-btn" style="flex:1;" title="Alternar fundo dinâmico de Engenharia Física">⚛️ ${esc(getBgModeLabel())}</button>
        </div>
        <button class="btn btn-sm" id="sidebar-about-btn" style="width:100%;">📋 Créditos, Datalog &amp; Autor</button>
        <div class="sidebar-quick-links">
          <a href="./novidades.html">Datalog</a>
          <span>·</span>
          <a href="./privacidade.html">Privacidade</a>
          <span>·</span>
          <a href="./termos.html">Termos</a>
        </div>
        <div class="user-mini-card">
          ${avatarHtml}
          <div style="min-width:0;flex:1;">
            <div style="font-weight:600;font-size:0.86rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(store.user.name)}</div>
            <div class="small muted" style="font-size:0.74rem;">${store.user.current_period}º Período ${store.user.google_connected ? "· Google ✓" : ""}</div>
          </div>
          <button class="btn btn-sm" id="sidebar-logout-btn" title="Sair">⎋</button>
        </div>
      </div>
    </aside>

    <!-- Mobile / Tablet Full Navigation Drawer -->
    <div id="mobile-nav-backdrop" class="mobile-nav-backdrop hidden" aria-hidden="true"></div>
    <aside id="mobile-nav-drawer" class="mobile-nav-drawer hidden" role="dialog" aria-modal="true" aria-label="Menu completo de navegação">
      <div class="mobile-nav-head">
        <div style="display:flex;align-items:center;gap:8px;min-width:0;">
          <span class="univ-dot" style="background:${ctx.university.accentColor}"></span>
          <div style="min-width:0;">
            <div style="font-weight:700;font-size:0.95rem;">EngFísica Brasil</div>
            <div class="small muted">${esc(ctx.university.acronym)} · ${ctx.metrics.pct}% concluído</div>
          </div>
        </div>
        <button type="button" class="btn btn-icon" id="mobile-nav-close" aria-label="Fechar menu">✕</button>
      </div>
      <nav class="mobile-nav-list" aria-label="Todas as páginas do aplicativo">
        ${navItems
          .map(
            ([key, icon, label]) => `
          <button type="button" class="nav-btn ${store.route === key ? "active" : ""}" data-mobile-nav="${key}">
            <span class="nav-icon">${icon}</span>
            <span>${label}</span>
          </button>
        `
          )
          .join("")}
      </nav>
      <div class="mobile-nav-section-title">Páginas, Sistema &amp; Legal</div>
      <div class="mobile-nav-extra">
        <a href="./novidades.html" class="btn btn-sm">📋 Datalog / Novidades</a>
        <a href="./privacidade.html" class="btn btn-sm">🔒 Privacidade</a>
        <a href="./termos.html" class="btn btn-sm">📜 Termos de Serviço</a>
        <button type="button" class="btn btn-sm" id="mobile-drawer-install">📲 Instalar Offline</button>
        <button type="button" class="btn btn-sm" id="mobile-drawer-about">👤 Autor &amp; Créditos</button>
        <button type="button" class="btn btn-sm" id="mobile-theme-btn">🌓 Alternar Tema</button>
        <button type="button" class="btn btn-sm" id="mobile-bg-btn">⚛️ Fundo: ${esc(getBgModeLabel())}</button>
        <button type="button" class="btn btn-sm btn-danger" id="mobile-drawer-logout">⎋ Sair da Conta</button>
      </div>
    </aside>

    <div class="main-area">
      <header class="mobile-topbar">
        <div style="display:flex;align-items:center;gap:8px;min-width:0;">
          <button type="button" class="btn btn-sm" id="mobile-topbar-menu-btn" aria-label="Abrir menu completo">☰</button>
          <span class="univ-dot" style="background:${ctx.university.accentColor}"></span>
          <strong style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">EngFísica · ${esc(ctx.university.acronym)}</strong>
        </div>
        <div style="display:flex;gap:5px;align-items:center;">
          <span class="badge badge-completed">${ctx.metrics.pct}%</span>
          <button type="button" class="btn btn-sm" data-nav="dados" title="Dados &amp; Censo">📈</button>
          <button type="button" class="btn btn-sm" data-nav="pomodoro" title="Pomodoro">⏱️</button>
          <button type="button" class="btn btn-sm" data-nav="perfil" title="Perfil">⚙️</button>
        </div>
      </header>

      <main class="page-content" id="page-content"></main>

      ${renderAppFooterHtml(latestVersion)}

      <nav class="mobile-bottomnav" aria-label="Navegação móvel">
        ${mobileBottomNavItems
          .map(
            ([key, icon, label]) => `
          <button class="bottom-nav-btn ${store.route === key ? "active" : ""}" data-nav="${key}">
            <span style="font-size:1.1rem;">${icon}</span>
            <span>${label}</span>
          </button>
        `
          )
          .join("")}
        <button type="button" class="bottom-nav-btn" id="mobile-bottom-menu-btn" aria-label="Abrir menu completo">
          <span style="font-size:1.1rem;">☰</span>
          <span>Menu</span>
        </button>
      </nav>
    </div>
  `;

  const mobileDrawer = appEl.querySelector("#mobile-nav-drawer");
  const mobileBackdrop = appEl.querySelector("#mobile-nav-backdrop");
  const openMobileDrawer = () => {
    mobileDrawer?.classList.remove("hidden");
    mobileBackdrop?.classList.remove("hidden");
  };
  const closeMobileDrawer = () => {
    mobileDrawer?.classList.add("hidden");
    mobileBackdrop?.classList.add("hidden");
  };

  appEl.querySelector("#mobile-topbar-menu-btn")?.addEventListener("click", openMobileDrawer);
  appEl.querySelector("#mobile-bottom-menu-btn")?.addEventListener("click", openMobileDrawer);
  appEl.querySelector("#mobile-nav-close")?.addEventListener("click", closeMobileDrawer);
  mobileBackdrop?.addEventListener("click", closeMobileDrawer);
  appEl.querySelectorAll("[data-mobile-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      closeMobileDrawer();
      navigate(btn.dataset.mobileNav);
    });
  });
  appEl.querySelector("#mobile-drawer-install")?.addEventListener("click", () => {
    closeMobileDrawer();
    handleInstallPwa();
  });
  appEl.querySelector("#mobile-drawer-about")?.addEventListener("click", () => {
    closeMobileDrawer();
    openAboutModal("author");
  });
  appEl.querySelector("#mobile-drawer-logout")?.addEventListener("click", () => {
    closeMobileDrawer();
    handleLogout();
  });

  appEl.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.nav));
  });
  appEl.querySelector("#sidebar-univ-pill").addEventListener("click", () => navigate("universidades"));
  appEl.querySelector("#sidebar-theme-btn").addEventListener("click", toggleTheme);
  appEl.querySelector("#sidebar-bg-btn").addEventListener("click", cycleBgMode);
  appEl.querySelector("#sidebar-about-btn").addEventListener("click", () => openAboutModal("author"));
  appEl.querySelector("#mobile-theme-btn")?.addEventListener("click", toggleTheme);
  appEl.querySelector("#mobile-bg-btn")?.addEventListener("click", cycleBgMode);
  appEl.querySelector("#sidebar-logout-btn").addEventListener("click", handleLogout);
  appEl.querySelector("#app-footer-datalog")?.addEventListener("click", () => openAboutModal("datalog"));
  appEl.querySelector("#app-footer-author")?.addEventListener("click", () => openAboutModal("author"));
  appEl.querySelector("#app-footer-credits")?.addEventListener("click", () => openAboutModal("credits"));
  appEl.querySelector("#app-footer-install")?.addEventListener("click", handleInstallPwa);

  livePomodoroUpdater = null;
  const pageEl = document.getElementById("page-content");
  if (store.route === "dashboard") renderDashboardView(pageEl, ctx);
  else if (store.route === "grade") renderCurriculumView(pageEl, ctx);
  else if (store.route === "diagrama") {
    renderDiagramView(pageEl, {
      ...ctx,
      onSelectSubject: (id) => {
        store.ui.diagramSelectedId = id;
        render();
      },
    });
  } else if (store.route === "mapa") {
    renderBrazilMapView(pageEl, ctx);
  } else if (store.route === "mundo") {
    renderWorldMapView(pageEl, ctx);
  } else if (store.route === "dados") {
    renderCourseStatsView(pageEl, ctx);
  } else if (store.route === "pomodoro") {
    livePomodoroUpdater = renderPomodoroView(pageEl, ctx);
  } else if (store.route === "horarios") renderScheduleView(pageEl, ctx);
  else if (store.route === "universidades") renderUniversitiesView(pageEl, ctx);
  else if (store.route === "perfil") renderProfileView(pageEl, ctx);

  renderFloatingPomodoroBar(pomoMiniBar, {
    currentRoute: store.route,
    onOpenPomodoro: () => navigate("pomodoro"),
  });

  if (store.ui.drawerSubjectId) {
    const subj = ctx.curriculum.allById.get(store.ui.drawerSubjectId);
    if (subj) {
      renderSubjectDrawer(drawerEl, drawerBackdrop, {
        subject: subj,
        byId: ctx.curriculum.byId,
        allById: ctx.curriculum.allById,
        electiveGroups: ctx.curriculum.electiveGroups || [],
        university: ctx.university,
        schedule: ctx.schedule,
        user: ctx.user,
        activeTab: store.ui.drawerTab,
        drawerQuadroFilter: store.ui.drawerQuadroFilter,
        onQuadroFilterChange: (f) => {
          store.ui.drawerQuadroFilter = f;
          render();
        },
        onClose: closeDrawer,
        onTabChange: (tab) => {
          store.ui.drawerTab = tab;
          render();
        },
        onUpdateProgress: updateSubjectProgress,
        onOpenSubject: openSubjectDrawer,
        onUseElectiveInSchedule: useElectiveInSchedule,
        onAddStudySlot: async (subject, slot) => {
          const item = {
            subjectId: subject.id,
            title: `Estudo: ${subject.name}`,
            kind: "study",
            dayOfWeek: slot.dayOfWeek,
            startTime: slot.startTime,
            endTime: slot.endTime,
            location: "Plano de Estudo",
            professor: "",
            color: subject.axisColor || "#38bdf8",
          };
          const created = await api.addScheduleItem(store.user.id, ctx.university.id, item);
          store.userState.schedule.push(created);
          showToast(`Adicionado: ${DAYS_PT[slot.dayOfWeek]} ${slot.startTime}–${slot.endTime}`, "success");
          render();
        },
        onDeleteCustomSubject: async (sid) => {
          await api.deleteCustomSubject(store.user.id, ctx.university.id, sid);
          store.userState.customSubjects = store.userState.customSubjects.filter((c) => c.id !== sid);
          delete store.userState.progress[sid];
          closeDrawer();
          showToast("Disciplina personalizada removida.", "info");
          render();
        },
      });
    } else {
      closeDrawer();
    }
  }
}

/* ============================================================================
   ACTIONS & MODALS
============================================================================ */
function openSubjectDrawer(subjectId) {
  const ctx = getDerivedContext();
  const subj = ctx.curriculum.allById.get(subjectId);
  store.ui.drawerSubjectId = subjectId;
  store.ui.drawerQuadroFilter = "all";
  store.ui.drawerTab = subj?.electiveGroupId ? "quadro" : "ementa";
  render();
}

async function useElectiveInSchedule(electiveId, parentSlotId) {
  const ctx = getDerivedContext();
  const univ = ctx.university;
  const el = ctx.curriculum.allById.get(electiveId);
  if (!el) return;

  // Mark elective as in_progress if currently pending
  if (el.rawStatus === "pending") {
    const prev = store.userState.progress[el.id] || { status: "pending", grade: null, checkedTopics: [], notes: "" };
    const next = { ...prev, status: "in_progress", subjectId: el.id };
    store.userState.progress[el.id] = next;
    await api.saveProgress(store.user.id, univ.id, next);
  }

  // If schedule already has blocks for the parent Optativa Quadro slot, replace them with this elective
  const matchingBlocks = (store.userState.schedule || []).filter((ev) => ev.subjectId === parentSlotId);
  if (matchingBlocks.length > 0) {
    for (const blk of matchingBlocks) {
      const updated = { ...blk, subjectId: el.id, title: el.name, color: el.axisColor || blk.color };
      await api.updateScheduleItem(store.user.id, univ.id, blk.id, updated);
      store.userState.schedule = store.userState.schedule.map((s) => (s.id === blk.id ? updated : s));
    }
    closeDrawer();
    showToast(`Horário atualizado para "${el.name}" (${matchingBlocks.length} bloco(s))!`, "success");
    navigate("horarios");
    return;
  }

  // Otherwise open Add Schedule modal prefilled with this elective
  closeDrawer();
  openScheduleModal({
    subjectId: el.id,
    title: el.name,
    kind: "class",
    startTime: "08:00",
    endTime: "10:00",
    location: "Sala a definir",
  });
}

function closeDrawer() {
  store.ui.drawerSubjectId = null;
  drawerEl.classList.add("hidden");
  drawerBackdrop.classList.add("hidden");
  drawerEl.innerHTML = "";
}

function closeModal() {
  modalEl.classList.add("hidden");
  modalBackdrop.classList.add("hidden");
  modalEl.innerHTML = "";
}

async function updateSubjectProgress(subjectId, patch) {
  const uid = activeUniversity().id;
  const prev = store.userState.progress[subjectId] || { status: "pending", grade: null, checkedTopics: [], notes: "" };
  const next = { ...prev, ...patch, subjectId };
  store.userState.progress[subjectId] = next;
  const res = await api.saveProgress(store.user.id, uid, next);
  if (next.status === "completed") {
    const before = store.userState.schedule.length;
    store.userState.schedule = store.userState.schedule.filter((s) => s.subjectId !== subjectId);
    const removed = res?.removedScheduleCount ?? (before - store.userState.schedule.length);
    if (removed > 0) {
      showToast(`${removed} horário(s) dessa disciplina já cursada foram removidos da agenda.`, "info");
    }
  }
  render();
}

async function cycleSubjectStatus(subjectId) {
  const prev = store.userState.progress[subjectId]?.status || "pending";
  const order = { pending: "in_progress", in_progress: "completed", completed: "pending" };
  const nextStatus = order[prev] || "in_progress";
  await updateSubjectProgress(subjectId, { status: nextStatus });
  const label = nextStatus === "completed" ? "Concluída" : nextStatus === "in_progress" ? "Cursando" : "Pendente";
  showToast(`Status atualizado para: ${label}`, "success");
}

async function markPeriodCompleted(period) {
  const univ = activeUniversity();
  const items = [...univ.subjects, ...(store.userState.customSubjects || [])]
    .filter((s) => s.period === period)
    .map((s) => ({
      ...(store.userState.progress[s.id] || {}),
      subjectId: s.id,
      status: "completed",
    }));
  const completedSet = new Set(items.map((it) => it.subjectId));
  for (const it of items) store.userState.progress[it.subjectId] = it;
  const res = await api.saveProgress(store.user.id, univ.id, items);
  const before = store.userState.schedule.length;
  store.userState.schedule = store.userState.schedule.filter((s) => !completedSet.has(s.subjectId));
  const removed = res?.removedScheduleCount ?? (before - store.userState.schedule.length);
  showToast(
    removed > 0
      ? `${period}º período concluído e ${removed} horário(s) antigos removidos!`
      : `${period}º período marcado como concluído!`,
    "success"
  );
  render();
}

async function syncToPeriod(targetPeriod, { markNext = true, updateSchedule = true } = {}) {
  const period = Math.max(1, Math.min(10, Number(targetPeriod) || 1));
  const until = period - 1;
  const univ = activeUniversity();
  const allSubs = [...univ.subjects, ...(store.userState.customSubjects || [])];
  const items = [];
  for (const s of allSubs) {
    let status = "pending";
    if (s.period <= until) status = "completed";
    else if (markNext && s.period === period) status = "in_progress";
    const prev = store.userState.progress[s.id] || {};
    const next = { ...prev, subjectId: s.id, status };
    store.userState.progress[s.id] = next;
    items.push(next);
  }
  const progRes = await api.saveProgress(store.user.id, univ.id, items);
  store.user = await api.updateProfile(store.user.id, { current_period: period });

  let removedCount = progRes?.removedScheduleCount || 0;
  let addedCount = 0;
  if (updateSchedule) {
    const clearRes = await api.clearSchedule(store.user.id, univ.id, "non_in_progress");
    removedCount += clearRes?.deleted || 0;
    const inProgressIds = new Set(items.filter((i) => i.status === "in_progress").map((i) => i.subjectId));
    store.userState.schedule = store.userState.schedule.filter(
      (ev) => !ev.subjectId || inProgressIds.has(ev.subjectId)
    );

    const enriched = buildEnrichedCurriculum(univ, store.catalog, store.userState);
    const activeSubjs = enriched.subjects.filter((s) => s.effectiveStatus === "in_progress");
    const newClasses = generateClassScheduleForSubjects(activeSubjs, store.userState.schedule);
    if (newClasses.length > 0) {
      const created = await api.addScheduleBulk(store.user.id, univ.id, newClasses);
      store.userState.schedule.push(...created);
      addedCount = created.length;
    }
  }

  if (updateSchedule) {
    showToast(
      `${period}º período ativado! ${removedCount} horário(s) antigos removidos e ${addedCount} aula(s) geradas.`,
      "success"
    );
  } else {
    showToast(`Grade atualizada para o ${period}º período!`, "success");
  }
  render();
}

async function switchUniversity(newUnivId, opts = {}) {
  if (!store.user) return;
  store.user = await api.updateProfile(store.user.id, { university_id: newUnivId });
  store.ui.diagramSelectedId = null;
  store.ui.diagramTransform = null;
  store.ui.gradePeriodFilter = 0;
  await loadCurrentUniversityState();
  showToast(`Matriz alterada para ${activeUniversity().acronym}.`, "success");
  if (opts.goGrade) {
    navigate("grade");
    return;
  }
  render();
}

async function saveProfile(patch) {
  const prevUniv = store.user.university_id;
  const prevPeriod = Number(store.user.current_period);
  const { syncScheduleWithPeriod, ...profilePatch } = patch;
  store.user = await api.updateProfile(store.user.id, profilePatch);
  if (profilePatch.university_id && profilePatch.university_id !== prevUniv) {
    store.ui.diagramTransform = null;
    await loadCurrentUniversityState();
  }
  if (syncScheduleWithPeriod && Number(profilePatch.current_period) !== prevPeriod) {
    await syncToPeriod(profilePatch.current_period, { markNext: true, updateSchedule: true });
    return;
  }
  showToast("Preferências salvas com sucesso!", "success");
  render();
}

async function handleLogout() {
  await api.logout();
  store.user = null;
  store.ui.drawerSubjectId = null;
  render();
}

async function deleteScheduleItem(id) {
  const univ = activeUniversity();
  await api.deleteScheduleItem(store.user.id, univ.id, id);
  store.userState.schedule = store.userState.schedule.filter((s) => s.id !== id);
  showToast("Horário removido.", "info");
  render();
}

function openGoogleConfigModal(opts = {}) {
  const redirectUri = store.googleStatus?.redirectUri || `${window.location.origin}/api/auth/google/callback`;
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <h3 style="margin:0;">⚙️ Configurar Login Google + Agenda (OAuth 2.0)</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <p class="small muted" style="margin-top:0;">
      Por segurança, o Google exige credenciais OAuth próprias da sua instância local. Suas chaves ficam salvas apenas no servidor (<span class="mono">data/oauth_config.json</span>, permissão <span class="mono">0600</span>) e nunca são expostas ao navegador.
    </p>
    <ol class="small muted" style="padding-left:18px;display:flex;flex-direction:column;gap:5px;margin-bottom:14px;">
      <li>Acesse <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noopener">Google Cloud Console → Credenciais</a> e ative a <strong>Google Calendar API</strong>.</li>
      <li>Crie um <strong>ID do cliente OAuth → Aplicativo da Web</strong>.</li>
      <li>Adicione exatamente este <strong>URI de redirecionamento autorizado</strong>:
        <div style="display:flex;gap:6px;margin-top:4px;align-items:center;">
          <input id="gcfg-redirect" type="text" class="input mono" readonly value="${escAttr(redirectUri)}" style="font-size:0.78rem;padding:6px 8px;" />
          <button type="button" class="btn btn-sm" id="gcfg-copy-uri">Copiar</button>
        </div>
      </li>
    </ol>
    <form id="gcfg-form" class="form-grid">
      <div class="field">
        <label for="gcfg-cid">Google Client ID</label>
        <input id="gcfg-cid" type="text" class="input mono" required placeholder="1234567890-xxx.apps.googleusercontent.com" />
      </div>
      <div class="field">
        <label for="gcfg-secret">Google Client Secret</label>
        <input id="gcfg-secret" type="password" class="input mono" required placeholder="Sua chave secreta OAuth do Google" />
      </div>
      <div id="gcfg-err" class="small" style="color:var(--danger);display:none;"></div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:4px;">
        <button type="button" class="btn" id="gcfg-cancel">Cancelar</button>
        <button type="submit" class="btn btn-primary">${opts.autoContinueAfterSave ? "Salvar e Continuar com Google" : "Salvar Credenciais"}</button>
      </div>
    </form>
  `;

  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#gcfg-cancel").onclick = closeModal;
  modalEl.querySelector("#gcfg-copy-uri").onclick = async () => {
    try {
      await navigator.clipboard.writeText(redirectUri);
      showToast("URI de redirecionamento copiado!", "success");
    } catch {
      modalEl.querySelector("#gcfg-redirect").select();
    }
  };
  modalEl.querySelector("#gcfg-form").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = modalEl.querySelector("#gcfg-err");
    try {
      await api.saveGoogleConfig(
        modalEl.querySelector("#gcfg-cid").value.trim(),
        modalEl.querySelector("#gcfg-secret").value.trim()
      );
      store.googleStatus = await api.getGoogleStatus();
      closeModal();
      showToast("Google OAuth configurado com segurança!", "success");
      if (opts.autoContinueAfterSave) {
        startGoogleOAuth(opts.autoContinueAfterSave);
      } else {
        render();
      }
    } catch (err) {
      errEl.textContent = err.message;
      errEl.style.display = "block";
    }
  };
}

function openClearScheduleModal() {
  const univ = activeUniversity();
  const schedule = store.userState.schedule || [];
  const studyCount = schedule.filter((s) => s.kind === "study").length;
  const completedCount = schedule.filter((s) => store.userState.progress[s.subjectId]?.status === "completed").length;

  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="margin:0;">🗑️ Limpar Horários da Agenda</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <p class="small muted" style="margin-top:0;">Escolha o que deseja limpar na sua grade semanal da <strong>${esc(univ.acronym)}</strong>:</p>
    <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:14px;">
      <button class="btn" id="clr-study" ${studyCount === 0 ? "disabled" : ""} style="justify-content:space-between;">
        <span>📝 Limpar apenas blocos de estudo</span>
        <span class="badge badge-in_progress">${studyCount}</span>
      </button>
      <button class="btn" id="clr-completed" ${completedCount === 0 ? "disabled" : ""} style="justify-content:space-between;">
        <span>✓ Remover horários de disciplinas já cursadas</span>
        <span class="badge badge-completed">${completedCount}</span>
      </button>
      <button class="btn btn-danger" id="clr-all" ${schedule.length === 0 ? "disabled" : ""} style="justify-content:space-between;">
        <span>⚠️ Limpar toda a grade de horários (aulas + estudos)</span>
        <span class="badge badge-locked">${schedule.length}</span>
      </button>
    </div>
    <div style="text-align:right;">
      <button class="btn" id="clr-cancel">Cancelar</button>
    </div>
  `;

  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#clr-cancel").onclick = closeModal;

  const runClear = async (scope, label) => {
    const res = await api.clearSchedule(store.user.id, univ.id, scope);
    if (scope === "study") {
      store.userState.schedule = store.userState.schedule.filter((s) => s.kind !== "study");
    } else if (scope === "completed") {
      store.userState.schedule = store.userState.schedule.filter(
        (s) => store.userState.progress[s.subjectId]?.status !== "completed"
      );
    } else {
      store.userState.schedule = [];
    }
    closeModal();
    showToast(`${res?.deleted ?? 0} ${label} removido(s).`, "info");
    render();
  };

  modalEl.querySelector("#clr-study").onclick = () => runClear("study", "bloco(s) de estudo");
  modalEl.querySelector("#clr-completed").onclick = () => runClear("completed", "horário(s) de matérias concluídas");
  modalEl.querySelector("#clr-all").onclick = () => runClear("all", "horário(s)");
}

function openOnboardingModal() {
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="margin:0;">⚡ Atualização Rápida por Período</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <p class="small muted">Marque rapidamente todos os períodos anteriores como <strong>Concluídos</strong>, o período atual como <strong>Cursando</strong> e sincronize os horários.</p>
    <form id="onboard-form" class="form-grid">
      <div class="field">
        <label for="onb-completed-until">Concluí todas as disciplinas até o período:</label>
        <select id="onb-completed-until" class="select">
          <option value="0">Nenhum (estou no 1º período)</option>
          ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}" ${(store.user.current_period - 1) === i + 1 ? "selected" : ""}>Até o ${i + 1}º Período</option>`).join("")}
        </select>
      </div>
      <div class="field">
        <label><input type="checkbox" id="onb-mark-next" checked /> Marcar o período seguinte como "Cursando"</label>
      </div>
      <div class="field">
        <label><input type="checkbox" id="onb-sync-sched" checked /> Atualizar horários de aula para o novo período (removendo os já cursados)</label>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:8px;">
        <button type="button" class="btn" id="onb-cancel">Cancelar</button>
        <button type="submit" class="btn btn-primary">Aplicar na Grade</button>
      </div>
    </form>
  `;
  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#onb-cancel").onclick = closeModal;
  modalEl.querySelector("#onboard-form").onsubmit = async (e) => {
    e.preventDefault();
    const until = Number(modalEl.querySelector("#onb-completed-until").value);
    const markNext = modalEl.querySelector("#onb-mark-next").checked;
    const updateSchedule = modalEl.querySelector("#onb-sync-sched").checked;
    closeModal();
    await syncToPeriod(Math.min(10, until + 1), { markNext, updateSchedule });
  };
}

function openCustomSubjectModal() {
  const univ = activeUniversity();
  const axes = store.catalog.axes || {};
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="margin:0;">+ Adicionar Disciplina / Optativa</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <form id="custom-subj-form" class="form-grid">
      <div class="form-row-2">
        <div class="field">
          <label for="cs-code">Código</label>
          <input id="cs-code" type="text" class="input" required placeholder="Ex: OPT-401" />
        </div>
        <div class="field">
          <label for="cs-period">Período</label>
          <select id="cs-period" class="select">
            ${Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}" ${i + 1 === 9 ? "selected" : ""}>${i + 1}º Período</option>`).join("")}
          </select>
        </div>
      </div>
      <div class="field">
        <label for="cs-name">Nome da Disciplina</label>
        <input id="cs-name" type="text" class="input" required placeholder="Ex: Computação Quântica Aplicada" />
      </div>
      <div class="form-row-2">
        <div class="field">
          <label for="cs-axis">Eixo Temático</label>
          <select id="cs-axis" class="select">
            ${Object.entries(axes).map(([k, ax]) => `<option value="${k}">${esc(ax.label)}</option>`).join("")}
          </select>
        </div>
        <div class="field">
          <label for="cs-hours">Carga Horária (h)</label>
          <input id="cs-hours" type="number" class="input" value="60" min="15" max="360" />
        </div>
      </div>
      <div class="field">
        <label for="cs-summary">Ementa Resumida</label>
        <textarea id="cs-summary" rows="3" class="textarea" placeholder="Qubits, portas lógicas quânticas, algoritmos de Deutsch-Jozsa e Shor..."></textarea>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:6px;">
        <button type="button" class="btn" id="cs-cancel">Cancelar</button>
        <button type="submit" class="btn btn-primary">Salvar na Grade</button>
      </div>
    </form>
  `;
  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#cs-cancel").onclick = closeModal;
  modalEl.querySelector("#custom-subj-form").onsubmit = async (e) => {
    e.preventDefault();
    const hours = Number(modalEl.querySelector("#cs-hours").value) || 60;
    const subj = await api.addCustomSubject(store.user.id, univ.id, {
      code: modalEl.querySelector("#cs-code").value,
      name: modalEl.querySelector("#cs-name").value,
      period: Number(modalEl.querySelector("#cs-period").value),
      axis: modalEl.querySelector("#cs-axis").value,
      hours,
      credits: Math.max(1, Math.round(hours / 15)),
      summary: modalEl.querySelector("#cs-summary").value,
    });
    store.userState.customSubjects.push(subj);
    closeModal();
    showToast(`Disciplina "${subj.name}" adicionada!`, "success");
    render();
  };
}

function openScheduleModal(existing = null) {
  const ctx = getDerivedContext();
  const univ = ctx.university;
  const allSubjects = [...univ.subjects, ...(store.userState.customSubjects || [])].sort((a, b) => a.period - b.period);
  const electiveGroups = ctx.curriculum.electiveGroups || [];
  const allElectives = electiveGroups.flatMap((g) => g.subjects);
  const isEdit = Boolean(existing && existing.id);

  function renderQuadroPickerHtml(selectedSubjId) {
    const slotSubj = ctx.curriculum.byId.get(selectedSubjId);
    if (!slotSubj?.electiveGroupId || !electiveGroups.length) return "";
    const groups = slotSubj.electiveGroupId === "qualquer_quadro"
      ? electiveGroups
      : electiveGroups.filter((g) => g.id === slotSubj.electiveGroupId);
    const opts = groups.flatMap((g) => g.subjects);
    if (!opts.length) return "";
    return `
      <div class="card" style="padding:11px;margin-bottom:4px;border-left:3px solid var(--accent);background:var(--bg-elevated);">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:7px;flex-wrap:wrap;">
          <strong class="small">📋 Opções de ${esc(slotSubj.name)} (${opts.length})</strong>
          <button type="button" class="btn btn-sm" id="sf-open-quadro-drawer">Ver Ementas no Quadro →</button>
        </div>
        <div style="max-height:165px;overflow-y:auto;display:flex;flex-direction:column;gap:5px;">
          ${opts
            .map(
              (el) => `
            <button type="button" class="btn btn-sm" data-pick-elective="${el.id}" style="justify-content:space-between;text-align:left;width:100%;">
              <span>${esc(el.name)} <span class="small muted">(${el.credits} cr · ${el.hours}h)</span></span>
              <span class="badge badge-${el.effectiveStatus}" style="font-size:0.65rem;">Selecionar</span>
            </button>
          `
            )
            .join("")}
        </div>
      </div>
    `;
  }

  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");
  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="margin:0;">${isEdit ? "Editar Horário" : "+ Cadastrar Aula ou Bloco de Estudo"}</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <form id="sched-form" class="form-grid">
      <div class="form-row-2">
        <div class="field">
          <label for="sf-kind">Tipo</label>
          <select id="sf-kind" class="select">
            <option value="class" ${existing?.kind === "study" ? "" : "selected"}>📘 Aula Regular</option>
            <option value="study" ${existing?.kind === "study" ? "selected" : ""}>📝 Bloco de Estudo</option>
          </select>
        </div>
        <div class="field">
          <label for="sf-subject">Vincular à Disciplina</label>
          <select id="sf-subject" class="select">
            <option value="">Outra atividade / Livre</option>
            ${allSubjects
              .map(
                (s) => `<option value="${s.id}" ${existing?.subjectId === s.id ? "selected" : ""}>${s.period}º P · ${esc(s.name)}</option>`
              )
              .join("")}
            ${
              electiveGroups.length
                ? electiveGroups
                    .map(
                      (g) => `<optgroup label="${escAttr(g.title)} (Optativas)">
                        ${g.subjects
                          .map((el) => `<option value="${el.id}" ${existing?.subjectId === el.id ? "selected" : ""}>${esc(g.title)} · ${esc(el.name)}</option>`)
                          .join("")}
                      </optgroup>`
                    )
                    .join("")
                : ""
            }
          </select>
        </div>
      </div>

      <div id="sf-quadro-picker">${renderQuadroPickerHtml(existing?.subjectId)}</div>

      <div class="field">
        <label for="sf-title">Título do Evento</label>
        <input id="sf-title" type="text" class="input" required value="${escAttr(existing?.title || "")}" placeholder="Ex: Mecânica Quântica — Teórica" />
      </div>

      ${
        isEdit
          ? `
        <div class="field">
          <label for="sf-day">Dia da Semana</label>
          <select id="sf-day" class="select">
            ${[1, 2, 3, 4, 5, 6].map((d) => `<option value="${d}" ${Number(existing.dayOfWeek) === d ? "selected" : ""}>${DAYS_PT[d]}</option>`).join("")}
          </select>
        </div>
      `
          : `
        <div class="field">
          <label>Dias da Semana (selecione 1 ou mais)</label>
          <div style="display:flex;flex-wrap:wrap;gap:6px;">
            ${[1, 2, 3, 4, 5, 6]
              .map(
                (d) => `
              <label class="chip">
                <input type="checkbox" name="sf-days" value="${d}" ${d === 1 ? "checked" : ""} />
                <span>${DAYS_PT[d]}</span>
              </label>
            `
              )
              .join("")}
          </div>
        </div>
      `
      }

      <div class="form-row-2">
        <div class="field">
          <label for="sf-start">Início</label>
          <input id="sf-start" type="time" class="input" value="${escAttr(existing?.startTime || "08:00")}" required />
        </div>
        <div class="field">
          <label for="sf-end">Término</label>
          <input id="sf-end" type="time" class="input" value="${escAttr(existing?.endTime || "10:00")}" required />
        </div>
      </div>

      <div class="form-row-2">
        <div class="field">
          <label for="sf-loc">Sala / Local</label>
          <input id="sf-loc" type="text" class="input" value="${escAttr(existing?.location || "")}" placeholder="Ex: AT-7 · Sala 112" />
        </div>
        <div class="field">
          <label for="sf-prof">Professor (opcional)</label>
          <input id="sf-prof" type="text" class="input" value="${escAttr(existing?.professor || "")}" placeholder="Ex: Prof. Silva" />
        </div>
      </div>

      <div id="sf-conflict-warn" class="small" style="color:var(--available);display:none;"></div>

      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:6px;">
        ${isEdit ? `<button type="button" class="btn btn-danger" id="sf-delete">Excluir</button>` : `<span></span>`}
        <div style="display:flex;gap:8px;">
          <button type="button" class="btn" id="sf-cancel">Cancelar</button>
          <button type="submit" class="btn btn-primary">${isEdit ? "Salvar Alterações" : "Adicionar Horário"}</button>
        </div>
      </div>
    </form>
  `;

  const subjSelect = modalEl.querySelector("#sf-subject");
  const titleInput = modalEl.querySelector("#sf-title");
  const kindSelect = modalEl.querySelector("#sf-kind");
  const quadroPickerEl = modalEl.querySelector("#sf-quadro-picker");

  function bindQuadroPickerEvents() {
    const openDrawerBtn = modalEl.querySelector("#sf-open-quadro-drawer");
    if (openDrawerBtn) {
      openDrawerBtn.onclick = () => {
        const sid = subjSelect.value;
        closeModal();
        openSubjectDrawer(sid);
      };
    }
    modalEl.querySelectorAll("[data-pick-elective]").forEach((btn) => {
      btn.onclick = () => {
        const el = allElectives.find((x) => x.id === btn.dataset.pickElective);
        if (!el) return;
        subjSelect.value = el.id;
        titleInput.value = kindSelect.value === "study" ? `Estudo: ${el.name}` : el.name;
        quadroPickerEl.innerHTML = "";
        showToast(`"${el.name}" selecionada — clique em Salvar para confirmar.`, "info");
      };
    });
  }

  bindQuadroPickerEvents();

  subjSelect.addEventListener("change", () => {
    const s = allSubjects.find((x) => x.id === subjSelect.value) || allElectives.find((x) => x.id === subjSelect.value);
    if (s && !isEdit) {
      titleInput.value = kindSelect.value === "study" ? `Estudo: ${s.name}` : s.name;
    }
    quadroPickerEl.innerHTML = renderQuadroPickerHtml(subjSelect.value);
    bindQuadroPickerEvents();
  });

  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#sf-cancel").onclick = closeModal;

  if (isEdit) {
    modalEl.querySelector("#sf-delete").onclick = async () => {
      await deleteScheduleItem(existing.id);
      closeModal();
    };
  }

  modalEl.querySelector("#sched-form").onsubmit = async (e) => {
    e.preventDefault();
    const startTime = modalEl.querySelector("#sf-start").value;
    const endTime = modalEl.querySelector("#sf-end").value;
    const startMin = toMinutes(startTime);
    const endMin = toMinutes(endTime);
    const warn = modalEl.querySelector("#sf-conflict-warn");

    if (endMin <= startMin) {
      warn.textContent = "O horário de término deve ser posterior ao início.";
      warn.style.display = "block";
      return;
    }

    const subjObj = ctx.curriculum.allById.get(subjSelect.value);
    const axisColor = subjObj ? store.catalog.axes[subjObj.axis]?.color || "#38bdf8" : "#38bdf8";

    const basePayload = {
      subjectId: subjSelect.value || null,
      title: titleInput.value.trim(),
      kind: kindSelect.value,
      startTime,
      endTime,
      location: modalEl.querySelector("#sf-loc").value.trim(),
      professor: modalEl.querySelector("#sf-prof").value.trim(),
      color: axisColor,
    };

    if (isEdit) {
      const dayOfWeek = Number(modalEl.querySelector("#sf-day").value);
      if (hasConflict(store.userState.schedule, dayOfWeek, startMin, endMin, existing.id)) {
        warn.textContent = `Atenção: existe sobreposição em ${DAYS_PT[dayOfWeek]} nesse horário.`;
        warn.style.display = "block";
      }
      await api.updateScheduleItem(store.user.id, univ.id, existing.id, { ...basePayload, dayOfWeek });
      store.userState.schedule = store.userState.schedule.map((s) => (s.id === existing.id ? { ...s, ...basePayload, dayOfWeek } : s));
      closeModal();
      showToast("Horário atualizado!", "success");
      render();
      return;
    }

    const days = Array.from(modalEl.querySelectorAll('input[name="sf-days"]:checked')).map((c) => Number(c.value));
    if (!days.length) {
      warn.textContent = "Selecione pelo menos um dia da semana.";
      warn.style.display = "block";
      return;
    }

    const created = await api.addScheduleBulk(
      store.user.id,
      univ.id,
      days.map((d) => ({ ...basePayload, dayOfWeek: d }))
    );
    store.userState.schedule.push(...created);
    closeModal();
    showToast(`${created.length} horário(s) adicionado(s) à agenda!`, "success");
    render();
  };
}

function openAutoSuggestModal(suggestions) {
  const univ = activeUniversity();
  modalBackdrop.classList.remove("hidden");
  modalEl.classList.remove("hidden");

  if (!suggestions.length) {
    modalEl.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <h3 style="margin:0;">✨ Plano Automático de Estudos</h3>
        <button class="btn btn-icon" id="modal-close">✕</button>
      </div>
      <p class="muted">Todas as suas disciplinas marcadas como <strong>Cursando</strong> já possuem blocos de estudo equivalentes à carga recomendada (ou não há disciplinas em andamento).</p>
      <div style="text-align:right;"><button class="btn btn-primary" id="ok-close">Entendi</button></div>
    `;
    modalEl.querySelector("#modal-close").onclick = closeModal;
    modalEl.querySelector("#ok-close").onclick = closeModal;
    return;
  }

  modalEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="margin:0;">✨ Horários Livres Sugeridos (${suggestions.length} blocos)</h3>
      <button class="btn btn-icon" id="modal-close">✕</button>
    </div>
    <p class="small muted">Baseado nas disciplinas que você está cursando, nas suas aulas já cadastradas e nos turnos preferidos do seu perfil.</p>
    <div style="display:flex;flex-direction:column;gap:8px;max-height:340px;overflow-y:auto;margin-bottom:14px;">
      ${suggestions
        .map(
          (s, idx) => `
        <label style="display:flex;align-items:flex-start;gap:10px;padding:10px;border-radius:10px;background:var(--surface);border:1px solid var(--border);cursor:pointer;">
          <input type="checkbox" name="auto-sug" value="${idx}" checked style="margin-top:4px;" />
          <div>
            <strong>${esc(s.title)}</strong>
            <div class="small muted">${DAYS_PT[s.dayOfWeek]} · <span class="mono">${s.startTime}–${s.endTime}</span> · ${esc(s.reason)}</div>
          </div>
        </label>
      `
        )
        .join("")}
    </div>
    <div style="display:flex;justify-content:flex-end;gap:8px;">
      <button class="btn" id="auto-cancel">Cancelar</button>
      <button class="btn btn-primary" id="auto-apply">Adicionar Selecionados</button>
    </div>
  `;

  modalEl.querySelector("#modal-close").onclick = closeModal;
  modalEl.querySelector("#auto-cancel").onclick = closeModal;
  modalEl.querySelector("#auto-apply").onclick = async () => {
    const selected = Array.from(modalEl.querySelectorAll('input[name="auto-sug"]:checked')).map((c) => suggestions[Number(c.value)]);
    if (!selected.length) return closeModal();
    const created = await api.addScheduleBulk(store.user.id, univ.id, selected);
    store.userState.schedule.push(...created);
    closeModal();
    showToast(`${created.length} blocos de estudo adicionados!`, "success");
    render();
  };
}

/* ============================================================================
   BOOT
============================================================================ */
/* Pop-up quando a versão instalada não é a mais nova (uma vez por versão e sessão). */
function showUpdatePopup(current, latest, abrir) {
  const key = `engfisica.popup.${latest}`;
  try { if (sessionStorage.getItem(key)) return; } catch (e) { /* sem sessionStorage */ }
  if (document.getElementById("update-popup")) return;
  const d = document.createElement("dialog");
  d.id = "update-popup";
  d.className = "update-popup";
  const h = document.createElement("b");
  h.textContent = "Nova versão do EngFísica Brasil disponível";
  const p = document.createElement("p");
  p.textContent = `Versão instalada: ${current} · nova versão: ${latest}`;
  const row = document.createElement("div");
  row.className = "update-popup-row";
  const later = document.createElement("button");
  later.type = "button";
  later.textContent = "Agora não";
  later.onclick = () => d.close();
  const go = document.createElement("button");
  go.type = "button";
  go.className = "primary";
  go.textContent = "Baixar";
  go.onclick = () => { d.close(); abrir(); };
  row.append(later, go);
  d.append(h, p, row);
  d.addEventListener("close", () => { try { sessionStorage.setItem(key, "1"); } catch (e) { /* ok */ } d.remove(); });
  document.body.appendChild(d);
  if (d.showModal) d.showModal();
}

/* Indicador de versão (canto inferior esquerdo): verde = atualizado, vermelho = há versão nova.
   No aplicativo de computador (servidor local) consulta o último Release no GitHub; na web só mostra a versão. */
async function checkAppUpdate() {
  let chip = document.getElementById("version-chip");
  if (!chip) {
    chip = document.createElement("div");
    chip.id = "version-chip";
    chip.className = "version-chip";
    document.body.appendChild(chip);
  }
  const render = (state, label, onClick) => {
    chip.dataset.state = state;
    chip.textContent = "";
    const main = document.createElement(onClick ? "button" : "span");
    main.className = "version-chip-main";
    main.textContent = label;
    if (onClick) { main.type = "button"; main.onclick = onClick; }
    chip.appendChild(main);
    if (state !== "checking" && state !== "busy") {
      const again = document.createElement("button");
      again.type = "button";
      again.className = "version-chip-again";
      again.title = "Verificar de novo";
      again.setAttribute("aria-label", "Verificar de novo");
      again.textContent = "↻";
      again.onclick = () => checkAppUpdate();
      chip.appendChild(again);
    }
  };
  let current = "";
  try {
    const log = await (await fetch("./data/changelog.json")).json();
    current = String((log.entries && log.entries[0] && log.entries[0].version) || "");
  } catch (e) { /* offline */ }
  const isLocal = /^(127\.0\.0\.1|localhost)$/.test(location.hostname);
  render("checking", `${current} · verificando…`);
  if (!isLocal) return render("ok", `${current} · atualizado`);
  try {
    const r = await fetch("/api/update");
    const data = r.ok ? await r.json() : {};
    current = data.current || current;
    const u = data.update;
    if (!u) return render("ok", `${current} · atualizado`);
    const abrir = () => window.open(u.url || u.page, "_blank", "noopener");
    render("new", `${current} → nova versão ${u.version} · ${u.url ? "baixar" : "ver download"}`, abrir);
    showUpdatePopup(current, u.version, abrir);
  } catch (e) {
    render("ok", `${current} · atualizado`); // sem internet: mostra só a versão instalada
  }
}

async function boot() {
  initTheme();
  physicsBg = initPhysicsBackground(document.getElementById("physics-bg-canvas"));

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
  setTimeout(checkAppUpdate, 1200);
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    render();
  });
  window.addEventListener("appinstalled", () => {
    deferredInstallPrompt = null;
    render();
  });
  window.addEventListener("online", () => {
    store.isOffline = false;
    render();
  });
  window.addEventListener("offline", () => {
    store.isOffline = true;
    showToast("Você está offline — usando dados salvos localmente.", "info");
    render();
  });

  drawerBackdrop.addEventListener("click", closeDrawer);
  modalBackdrop.addEventListener("click", closeModal);
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!modalEl.classList.contains("hidden")) closeModal();
      else if (!drawerEl.classList.contains("hidden")) closeDrawer();
    }
  });
  window.addEventListener("hashchange", () => {
    store.route = parseHashRoute();
    render();
  });

  const qs = new URLSearchParams(window.location.search);
  const linkedFlag = qs.get("google_linked") === "1";
  const oauthErr = qs.get("oauth_error") || "";
  if (oauthErr) store.oauthError = oauthErr;

  try {
    const [{ catalog, universities }, googleStatus, changelog, { brazilMap, courseStats }, { worldMap, worldUniversities }, socialFeed] = await Promise.all([
      api.loadDatasets(),
      api.getGoogleStatus().catch(() => ({ configured: false, redirectUri: "", clientIdHint: "" })),
      api.loadChangelog(),
      api.loadMapAndStats(),
      api.loadWorldMapData(),
      api.loadSocialFeed(),
    ]);
    store.catalog = catalog;
    store.universities = universities;
    store.googleStatus = googleStatus;
    store.changelog = changelog || { entries: [] };
    store.brazilMap = brazilMap || { states: [] };
    store.courseStats = courseStats || { universities: [] };
    store.worldMap = worldMap || { countries: [] };
    store.worldUniversities = worldUniversities || { universities: [] };
    store.socialFeed = socialFeed || { youtube: { videos: [] }, instagram: { posts: [] } };

    pomodoroEngine.setOnFocusComplete((sessionPayload) => {
      addStudySession(sessionPayload);
    });
    pomodoroEngine.subscribe(() => {
      if (livePomodoroUpdater) livePomodoroUpdater();
      if (store.user) {
        renderFloatingPomodoroBar(pomoMiniBar, {
          currentRoute: store.route,
          onOpenPomodoro: () => navigate("pomodoro"),
        });
      }
    });
    store.route = parseHashRoute();
    store.user = await api.restoreSession(universities);
    if (store.user) {
      await loadCurrentUniversityState();
    }
    if (linkedFlag || oauthErr) {
      const cleanUrl = `${window.location.pathname}${window.location.hash || ""}`;
      window.history.replaceState({}, "", cleanUrl);
    }
    render();
    if (linkedFlag && store.user) {
      showToast("Conta Google e Google Agenda vinculados com segurança!", "success");
    }
  } catch (err) {
    appEl.innerHTML = `
      <div class="boot-loader">
        <h2>Erro ao inicializar EngFísica Brasil</h2>
        <p class="muted">${esc(err.message)}</p>
        <button class="btn btn-primary" onclick="location.reload()">Tentar novamente</button>
      </div>
    `;
  }
}

boot();
