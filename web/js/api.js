/**
 * Dual-mode API client:
 * - Server Mode: uses HttpOnly session cookie (credentials: "same-origin") + X-CSRF-Token
 *   header (double-submit from engfisica_csrf cookie). Never stores server tokens in localStorage.
 * - Static Mode fallback: localStorage when /api/health is unreachable.
 */

import { loadPublicGoogleConfig, maskClientId } from "./google-auth.js";

const LOCAL_TOKEN_KEY = "engfisica_local_token";
const LOCAL_USERS_KEY = "engfisica_local_users_v1";
const LOCAL_STATE_PREFIX = "engfisica_local_state_v1_";

let backendAvailable = null;

export async function checkBackend(forceRefresh = false) {
  if (backendAvailable !== null && !forceRefresh) return backendAvailable;
  const host = window.location.hostname;
  const isLocalHost = host === "127.0.0.1" || host === "localhost" || host === "::1";
  if (navigator.onLine === false && !isLocalHost) {
    backendAvailable = false;
    return false;
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 1200);
  try {
    const res = await fetch("/api/health", {
      cache: "no-store",
      credentials: "same-origin",
      signal: controller.signal,
    });
    backendAvailable = res.ok;
  } catch {
    backendAvailable = false;
  } finally {
    clearTimeout(timer);
  }
  return backendAvailable;
}

export function isBackendCached() {
  return Boolean(backendAvailable);
}

export function getToken() {
  return localStorage.getItem(LOCAL_TOKEN_KEY) || "";
}

export function setToken(token) {
  if (token) localStorage.setItem(LOCAL_TOKEN_KEY, token);
  else localStorage.removeItem(LOCAL_TOKEN_KEY);
}

function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : "";
}

async function apiFetch(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = getCookie("engfisica_csrf");
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }

  const res = await fetch(path, {
    ...options,
    method,
    credentials: "same-origin",
    headers,
  });
  const text = await res.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    throw new Error(data.error || `Erro HTTP ${res.status}`);
  }
  return data;
}

async function sha256(str) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
  return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function loadLocalUsers() {
  try {
    return JSON.parse(localStorage.getItem(LOCAL_USERS_KEY) || "[]");
  } catch {
    return [];
  }
}

function saveLocalUsers(users) {
  localStorage.setItem(LOCAL_USERS_KEY, JSON.stringify(users));
}

async function ensureLocalDemoUser(universities) {
  const users = loadLocalUsers();
  if (users.some((u) => u.email === "demo@engfisica.br")) return;
  const demo = {
    id: 1,
    name: "Ana Clara Santos",
    email: "demo@engfisica.br",
    passwordHash: await sha256("engfisica2026"),
    university_id: "ufscar",
    emphasis: "Materiais Avançados e Nanotecnologia",
    current_period: 5,
    weekly_study_goal: 22,
    preferred_slots: ["tarde", "noite", "sabado"],
    google_client_id: "",
    avatar_url: "",
    auth_provider: "local",
    google_connected: false,
    google_calendar_scope: false,
    created_at: new Date().toISOString(),
  };
  users.push(demo);
  saveLocalUsers(users);

  const ufscar = universities.find((u) => u.id === "ufscar");
  const progress = {};
  if (ufscar) {
    for (const s of ufscar.subjects) {
      if (s.period <= 4) {
        progress[s.id] = { status: "completed", grade: 8.5, checkedTopics: [], notes: "", updatedAt: new Date().toISOString() };
      } else if (s.period === 5 && ["fmat", "fmod", "circ", "ftrans"].includes(s.id)) {
        progress[s.id] = { status: "in_progress", grade: null, checkedTopics: [0, 1], notes: "Foco na P1.", updatedAt: new Date().toISOString() };
      }
    }
  }
  const schedule = [
    { id: 1, universityId: "ufscar", subjectId: "fmat", title: "Física Matemática", kind: "class", dayOfWeek: 1, startTime: "08:00", endTime: "10:00", location: "AT-7 · Sala 112", professor: "Prof. Ricardo Lima", color: "#818cf8" },
    { id: 2, universityId: "ufscar", subjectId: "fmat", title: "Física Matemática", kind: "class", dayOfWeek: 3, startTime: "08:00", endTime: "10:00", location: "AT-7 · Sala 112", professor: "Prof. Ricardo Lima", color: "#818cf8" },
    { id: 3, universityId: "ufscar", subjectId: "fmod", title: "Física Moderna", kind: "class", dayOfWeek: 2, startTime: "10:00", endTime: "12:00", location: "DF · Anfiteatro B", professor: "Profa. Helena Costa", color: "#a855f7" },
    { id: 4, universityId: "ufscar", subjectId: "fmod", title: "Física Moderna", kind: "class", dayOfWeek: 4, startTime: "10:00", endTime: "12:00", location: "DF · Anfiteatro B", professor: "Profa. Helena Costa", color: "#a855f7" },
    { id: 5, universityId: "ufscar", subjectId: "circ", title: "Circuitos Elétricos", kind: "class", dayOfWeek: 1, startTime: "14:00", endTime: "16:00", location: "AT-4 · Lab 03", professor: "Prof. Marcos Souza", color: "#f59e0b" },
    { id: 6, universityId: "ufscar", subjectId: "circ", title: "Circuitos Elétricos", kind: "class", dayOfWeek: 3, startTime: "14:00", endTime: "16:00", location: "AT-4 · Lab 03", professor: "Prof. Marcos Souza", color: "#f59e0b" },
  ];
  const nowMs = Date.now();
  const studySessions = [
    { id: 1, universityId: "ufscar", subjectId: "fmat", subjectName: "Física Matemática", subjectCode: "FIS-501", durationMinutes: 50, mode: "pomodoro", cycles: 2, notes: "Teorema dos Resíduos e séries de Laurent", startedAt: new Date(nowMs - 3 * 3600000).toISOString(), endedAt: new Date(nowMs - 130 * 60000).toISOString() },
    { id: 2, universityId: "ufscar", subjectId: "fmod", subjectName: "Física Moderna", subjectCode: "FIS-502", durationMinutes: 25, mode: "pomodoro", cycles: 1, notes: "Poço quadrado infinito e tunelamento", startedAt: new Date(nowMs - 26 * 3600000).toISOString(), endedAt: new Date(nowMs - 25.5 * 3600000).toISOString() },
    { id: 3, universityId: "ufscar", subjectId: "circ", subjectName: "Circuitos Elétricos", subjectCode: "ENG-503", durationMinutes: 25, mode: "pomodoro", cycles: 1, notes: "Análise nodal e equivalentes de Thévenin", startedAt: new Date(nowMs - 52 * 3600000).toISOString(), endedAt: new Date(nowMs - 51.5 * 3600000).toISOString() },
  ];
  localStorage.setItem(`${LOCAL_STATE_PREFIX}1_ufscar`, JSON.stringify({ universityId: "ufscar", progress, schedule, customSubjects: [], studySessions }));
}

function getLocalState(userId, universityId) {
  const key = `${LOCAL_STATE_PREFIX}${userId}_${universityId}`;
  try {
    const parsed = JSON.parse(localStorage.getItem(key) || "null");
    if (parsed) {
      if (!Array.isArray(parsed.studySessions)) parsed.studySessions = [];
      return parsed;
    }
  } catch { /* ignore */ }
  return { universityId, progress: {}, schedule: [], customSubjects: [], studySessions: [] };
}

function saveLocalState(userId, universityId, state) {
  localStorage.setItem(`${LOCAL_STATE_PREFIX}${userId}_${universityId}`, JSON.stringify(state));
}

export const api = {
  async loadDatasets() {
    const [catRes, uniRes] = await Promise.all([
      fetch("./data/catalog.json"),
      fetch("./data/universities.json"),
    ]);
    const catalog = await catRes.json();
    const uniData = await uniRes.json();
    return { catalog, universities: uniData.universities };
  },

  async loadChangelog() {
    try {
      const res = await fetch("./data/changelog.json");
      if (!res.ok) return { entries: [] };
      return await res.json();
    } catch {
      return { entries: [] };
    }
  },

  async loadMapAndStats() {
    try {
      const [mapRes, statsRes] = await Promise.all([
        fetch("./data/brazil-map.json"),
        fetch("./data/courses-stats.json"),
      ]);
      const brazilMap = mapRes.ok ? await mapRes.json() : { states: [] };
      const courseStats = statsRes.ok ? await statsRes.json() : { universities: [] };
      return { brazilMap, courseStats };
    } catch {
      return { brazilMap: { states: [] }, courseStats: { universities: [] } };
    }
  },

  async loadWorldMapData() {
    try {
      const [wMapRes, wUniRes] = await Promise.all([
        fetch("./data/world-map.json"),
        fetch("./data/world-universities.json"),
      ]);
      const worldMap = wMapRes.ok ? await wMapRes.json() : { countries: [] };
      const worldUniversities = wUniRes.ok ? await wUniRes.json() : { universities: [] };
      return { worldMap, worldUniversities };
    } catch {
      return { worldMap: { countries: [] }, worldUniversities: { universities: [] } };
    }
  },

  async loadSocialFeed() {
    try {
      const res = await fetch("./data/social-feed.json");
      if (!res.ok) return { youtube: { videos: [] }, instagram: { posts: [] } };
      return await res.json();
    } catch {
      return { youtube: { videos: [] }, instagram: { posts: [] } };
    }
  },

  async getGoogleStatus() {
    const [hasBackend, publicCfg] = await Promise.all([checkBackend(), loadPublicGoogleConfig()]);
    const publicClientId = publicCfg.clientId || "";
    if (!hasBackend) {
      return {
        configured: Boolean(publicClientId),
        serverConfigured: false,
        authMode: publicClientId ? "gis_public" : "none",
        publicClientId,
        redirectUri: `${window.location.origin}/api/auth/google/callback`,
        clientIdHint: maskClientId(publicClientId),
        scopes: publicCfg.scopes?.length
          ? publicCfg.scopes
          : ["openid", "email", "profile", "https://www.googleapis.com/auth/calendar.events"],
        securityFeatures: [
          "Google Identity Services (OAuth 2.0 sem Client Secret)",
          "Token mantido apenas em memória",
          "Dados salvos localmente no dispositivo",
        ],
      };
    }
    const status = await apiFetch("/api/auth/google/status");
    const serverConfigured = Boolean(status.serverConfigured ?? status.configured);
    return {
      ...status,
      serverConfigured,
      publicClientId,
      configured: Boolean(serverConfigured || publicClientId),
      authMode: serverConfigured ? "server_pkce" : (publicClientId ? "gis_public" : "none"),
      clientIdHint: status.clientIdHint || maskClientId(publicClientId),
    };
  },

  async loginOrLinkGoogleLocal(profile, { includeCalendar = true, currentUser = null, universities = [] } = {}) {
    await ensureLocalDemoUser(universities);
    const users = loadLocalUsers();
    const email = (profile.email || "").trim().toLowerCase();
    let idx = currentUser
      ? users.findIndex((u) => u.id === currentUser.id)
      : users.findIndex((u) => (profile.sub && u.google_sub === profile.sub) || (email && u.email === email));

    if (idx >= 0) {
      users[idx] = {
        ...users[idx],
        name: profile.name || users[idx].name,
        avatar_url: profile.picture || users[idx].avatar_url || "",
        google_sub: profile.sub || users[idx].google_sub || "",
        google_connected: true,
        google_calendar_scope: Boolean(includeCalendar || users[idx].google_calendar_scope),
      };
    } else {
      const created = {
        id: Date.now(),
        name: profile.name || "Estudante EngFísica",
        email: email || `google_${Date.now()}@engfisica.br`,
        passwordHash: "",
        university_id: universities[0]?.id || "ufscar",
        emphasis: "Geral",
        current_period: 1,
        weekly_study_goal: 20,
        preferred_slots: ["manha", "tarde", "noite"],
        google_client_id: "",
        google_sub: profile.sub || "",
        avatar_url: profile.picture || "",
        auth_provider: "google",
        google_connected: true,
        google_calendar_scope: Boolean(includeCalendar),
        created_at: new Date().toISOString(),
      };
      users.push(created);
      idx = users.length - 1;
    }

    saveLocalUsers(users);
    setToken(`local_${users[idx].id}`);
    const { passwordHash, ...safe } = users[idx];
    return safe;
  },

  async saveGoogleConfig(clientId, clientSecret) {
    return apiFetch("/api/auth/google/config", {
      method: "POST",
      body: JSON.stringify({ clientId, clientSecret }),
    });
  },

  async restoreSession(universities) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      // Remove legacy token key from localStorage for security
      localStorage.removeItem("engfisica_token");
      try {
        const { user } = await apiFetch("/api/auth/me");
        return user;
      } catch {
        return null;
      }
    }

    const token = getToken();
    if (!token) return null;
    await ensureLocalDemoUser(universities);
    const uid = Number(token.replace("local_", ""));
    const users = loadLocalUsers();
    const found = users.find((u) => u.id === uid);
    if (!found) {
      setToken("");
      return null;
    }
    const { passwordHash, ...safe } = found;
    return safe;
  },

  async login(email, password, universities) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      return data.user;
    }

    await ensureLocalDemoUser(universities);
    const users = loadLocalUsers();
    const pwHash = await sha256(password);
    const found = users.find((u) => u.email === email.trim().toLowerCase() && u.passwordHash === pwHash);
    if (!found) throw new Error("E-mail ou senha incorretos.");
    setToken(`local_${found.id}`);
    const { passwordHash, ...safe } = found;
    return safe;
  },

  async register(payload, universities) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      return data.user;
    }

    await ensureLocalDemoUser(universities);
    const users = loadLocalUsers();
    const email = payload.email.trim().toLowerCase();
    if (users.some((u) => u.email === email)) throw new Error("Já existe uma conta com este e-mail.");
    const newUser = {
      id: Date.now(),
      name: payload.name.trim(),
      email,
      passwordHash: await sha256(payload.password),
      university_id: payload.university_id || "ufscar",
      emphasis: payload.emphasis || "Geral",
      current_period: Number(payload.current_period) || 1,
      weekly_study_goal: 20,
      preferred_slots: ["manha", "tarde", "noite"],
      google_client_id: "",
      avatar_url: "",
      auth_provider: "local",
      google_connected: false,
      google_calendar_scope: false,
      created_at: new Date().toISOString(),
    };
    users.push(newUser);
    saveLocalUsers(users);
    setToken(`local_${newUser.id}`);
    const { passwordHash, ...safe } = newUser;
    return safe;
  },

  async logout() {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      try {
        await apiFetch("/api/auth/logout", { method: "POST", body: "{}" });
      } catch { /* ignore */ }
    }
    setToken("");
  },

  async logoutAllSessions() {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch("/api/auth/logout-all", { method: "POST", body: "{}" });
    }
    return { ok: true };
  },

  async revokeGoogle(userId) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch("/api/auth/google/revoke", { method: "POST", body: "{}" });
    }
    const users = loadLocalUsers();
    const idx = users.findIndex((u) => u.id === userId);
    if (idx >= 0) {
      users[idx] = { ...users[idx], google_connected: false, google_calendar_scope: false };
      saveLocalUsers(users);
      const { passwordHash, ...safe } = users[idx];
      return { ok: true, user: safe };
    }
    return { ok: true };
  },

  async syncGoogleCalendarServer(payload) {
    return apiFetch("/api/calendar/google-sync", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateProfile(userId, patch) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const { user } = await apiFetch("/api/auth/profile", {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      return user;
    }

    const users = loadLocalUsers();
    const idx = users.findIndex((u) => u.id === userId);
    if (idx === -1) throw new Error("Usuário não encontrado.");
    users[idx] = { ...users[idx], ...patch };
    saveLocalUsers(users);
    const { passwordHash, ...safe } = users[idx];
    return safe;
  },

  async getState(userId, universityId) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/state?university_id=${encodeURIComponent(universityId)}`);
    }
    return getLocalState(userId, universityId);
  },

  async saveProgress(userId, universityId, itemsOrOne) {
    const hasBackend = await checkBackend();
    const items = Array.isArray(itemsOrOne) ? itemsOrOne : [itemsOrOne];
    if (hasBackend) {
      return apiFetch("/api/progress", {
        method: "PUT",
        body: JSON.stringify({ universityId, items }),
      });
    }
    const st = getLocalState(userId, universityId);
    const completedIds = new Set();
    for (const it of items) {
      const prev = st.progress[it.subjectId] || { status: "pending", grade: null, checkedTopics: [], notes: "" };
      const next = {
        ...prev,
        ...it,
        updatedAt: new Date().toISOString(),
      };
      st.progress[it.subjectId] = next;
      if (next.status === "completed") completedIds.add(it.subjectId);
    }
    let removedScheduleCount = 0;
    if (completedIds.size > 0) {
      const before = st.schedule.length;
      st.schedule = st.schedule.filter((ev) => !completedIds.has(ev.subjectId));
      removedScheduleCount = before - st.schedule.length;
    }
    saveLocalState(userId, universityId, st);
    return { ok: true, removedScheduleCount };
  },

  async addScheduleItem(userId, universityId, item) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/schedule", {
        method: "POST",
        body: JSON.stringify({ ...item, universityId }),
      });
      return data.item;
    }
    const st = getLocalState(userId, universityId);
    const created = { ...item, id: Date.now() + Math.floor(Math.random() * 1000), universityId };
    st.schedule.push(created);
    saveLocalState(userId, universityId, st);
    return created;
  },

  async addScheduleBulk(userId, universityId, items) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/schedule/bulk", {
        method: "POST",
        body: JSON.stringify({ universityId, items }),
      });
      return data.items;
    }
    const st = getLocalState(userId, universityId);
    const created = items.map((it, idx) => ({ ...it, id: Date.now() + idx, universityId }));
    st.schedule.push(...created);
    saveLocalState(userId, universityId, st);
    return created;
  },

  async updateScheduleItem(userId, universityId, id, item) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/schedule/${id}`, {
        method: "PUT",
        body: JSON.stringify(item),
      });
    }
    const st = getLocalState(userId, universityId);
    st.schedule = st.schedule.map((s) => (s.id === id ? { ...s, ...item, id } : s));
    saveLocalState(userId, universityId, st);
    return { ok: true };
  },

  async deleteScheduleItem(userId, universityId, id) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/schedule/${id}`, { method: "DELETE" });
    }
    const st = getLocalState(userId, universityId);
    st.schedule = st.schedule.filter((s) => s.id !== id);
    saveLocalState(userId, universityId, st);
    return { ok: true };
  },

  async clearSchedule(userId, universityId, scope = "all") {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(
        `/api/schedule?university_id=${encodeURIComponent(universityId)}&scope=${encodeURIComponent(scope)}`,
        { method: "DELETE" }
      );
    }
    const st = getLocalState(userId, universityId);
    const before = st.schedule.length;
    if (scope === "study") {
      st.schedule = st.schedule.filter((s) => s.kind !== "study");
    } else if (scope === "class") {
      st.schedule = st.schedule.filter((s) => s.kind !== "class");
    } else if (scope === "completed") {
      st.schedule = st.schedule.filter((s) => st.progress[s.subjectId]?.status !== "completed");
    } else if (scope === "non_in_progress") {
      st.schedule = st.schedule.filter((s) => !s.subjectId || st.progress[s.subjectId]?.status === "in_progress");
    } else {
      st.schedule = [];
    }
    const deleted = before - st.schedule.length;
    saveLocalState(userId, universityId, st);
    return { ok: true, deleted };
  },

  async addCustomSubject(userId, universityId, payload) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/custom-subjects", {
        method: "POST",
        body: JSON.stringify({ ...payload, universityId }),
      });
      return data.subject;
    }
    const st = getLocalState(userId, universityId);
    const subject = {
      id: `custom_${Date.now()}`,
      universityId,
      code: payload.code || "OPT-01",
      name: payload.name,
      period: Number(payload.period) || 9,
      credits: Number(payload.credits) || 4,
      hours: Number(payload.hours) || 60,
      axis: payload.axis || "materiais_optica",
      type: "Optativa Personalizada",
      prereqs: payload.prereqs || [],
      customSummary: payload.summary || "",
      isCustom: true,
    };
    st.customSubjects.push(subject);
    saveLocalState(userId, universityId, st);
    return subject;
  },

  async deleteCustomSubject(userId, universityId, subjectId) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/custom-subjects/${encodeURIComponent(subjectId)}`, { method: "DELETE" });
    }
    const st = getLocalState(userId, universityId);
    st.customSubjects = st.customSubjects.filter((s) => s.id !== subjectId);
    delete st.progress[subjectId];
    saveLocalState(userId, universityId, st);
    return { ok: true };
  },

  async addStudySession(userId, universityId, session) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/study-sessions", {
        method: "POST",
        body: JSON.stringify({ ...session, universityId }),
      });
      return data.session;
    }
    const st = getLocalState(userId, universityId);
    const nowIso = new Date().toISOString();
    const created = {
      id: Date.now() + Math.floor(Math.random() * 1000),
      universityId,
      subjectId: session.subjectId || null,
      subjectName: session.subjectName || "Estudo Geral",
      subjectCode: session.subjectCode || "",
      categoryId: session.categoryId || "",
      taskId: session.taskId || "",
      durationMinutes: Number(session.durationMinutes) || 25,
      mode: session.mode || "pomodoro",
      cycles: Number(session.cycles) || 1,
      notes: session.notes || "",
      startedAt: session.startedAt || nowIso,
      endedAt: session.endedAt || nowIso,
    };
    st.studySessions = [created, ...(st.studySessions || [])];
    saveLocalState(userId, universityId, st);
    return created;
  },

  async updateStudySession(userId, universityId, id, patch) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch(`/api/study-sessions/${encodeURIComponent(id)}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      return data.session;
    }
    const st = getLocalState(userId, universityId);
    let updated = null;
    st.studySessions = (st.studySessions || []).map((s) => {
      if (String(s.id) !== String(id)) return s;
      updated = { ...s, ...patch, durationMinutes: Number(patch.durationMinutes ?? s.durationMinutes) || s.durationMinutes };
      return updated;
    });
    saveLocalState(userId, universityId, st);
    return updated;
  },

  async saveFocusTracker(userId, universityId, focusTracker) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      const data = await apiFetch("/api/focus-tracker", {
        method: "PUT",
        body: JSON.stringify({ universityId, ...focusTracker }),
      });
      return data.focusTracker;
    }
    const st = getLocalState(userId, universityId);
    st.focusTracker = focusTracker;
    saveLocalState(userId, universityId, st);
    return focusTracker;
  },

  async deleteStudySession(userId, universityId, id) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/study-sessions/${encodeURIComponent(id)}`, { method: "DELETE" });
    }
    const st = getLocalState(userId, universityId);
    st.studySessions = (st.studySessions || []).filter((s) => s.id !== id);
    saveLocalState(userId, universityId, st);
    return { ok: true };
  },

  async clearStudySessions(userId, universityId) {
    const hasBackend = await checkBackend();
    if (hasBackend) {
      return apiFetch(`/api/study-sessions?university_id=${encodeURIComponent(universityId)}`, { method: "DELETE" });
    }
    const st = getLocalState(userId, universityId);
    const deleted = (st.studySessions || []).length;
    st.studySessions = [];
    saveLocalState(userId, universityId, st);
    return { ok: true, deleted };
  },

  exportBackup(user, universityId, userState) {
    const payload = {
      app: "EngFísica Brasil",
      version: 2,
      exportedAt: new Date().toISOString(),
      universityId,
      profile: {
        university_id: user?.university_id || universityId,
        emphasis: user?.emphasis || "Geral",
        current_period: user?.current_period || 1,
        weekly_study_goal: user?.weekly_study_goal || 20,
        preferred_slots: user?.preferred_slots || ["tarde", "noite"],
      },
      state: {
        progress: userState?.progress || {},
        schedule: userState?.schedule || [],
        customSubjects: userState?.customSubjects || [],
        studySessions: userState?.studySessions || [],
        focusTracker: userState?.focusTracker || null,
      },
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const stamp = new Date().toISOString().slice(0, 10);
    a.href = url;
    a.download = `engfisica-backup-${universityId}-${stamp}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  },

  async importBackup(userId, fallbackUniversityId, backupObj) {
    if (!backupObj || typeof backupObj !== "object" || !backupObj.state) {
      throw new Error("Arquivo de backup inválido. Use um .json exportado pelo EngFísica Brasil.");
    }
    const targetUnivId = backupObj.universityId || backupObj.profile?.university_id || fallbackUniversityId;
    const progress = backupObj.state.progress || {};
    const schedule = Array.isArray(backupObj.state.schedule) ? backupObj.state.schedule : [];
    const customSubjects = Array.isArray(backupObj.state.customSubjects) ? backupObj.state.customSubjects : [];
    const studySessions = Array.isArray(backupObj.state.studySessions) ? backupObj.state.studySessions : [];
    const focusTracker = backupObj.state.focusTracker && typeof backupObj.state.focusTracker === "object" ? backupObj.state.focusTracker : null;

    const hasBackend = await checkBackend();
    if (hasBackend) {
      if (backupObj.profile) {
        await api.updateProfile(userId, {
          university_id: targetUnivId,
          emphasis: backupObj.profile.emphasis,
          current_period: backupObj.profile.current_period,
          weekly_study_goal: backupObj.profile.weekly_study_goal,
          preferred_slots: backupObj.profile.preferred_slots,
        });
      }
      for (const cs of customSubjects) {
        await api.addCustomSubject(userId, targetUnivId, {
          code: cs.code,
          name: cs.name,
          period: cs.period,
          credits: cs.credits,
          hours: cs.hours,
          axis: cs.axis,
          prereqs: cs.prereqs || [],
          summary: cs.customSummary || "",
        });
      }
      const progItems = Object.entries(progress).map(([subjectId, val]) => ({ ...val, subjectId }));
      if (progItems.length) {
        await api.saveProgress(userId, targetUnivId, progItems);
      }
      await api.clearSchedule(userId, targetUnivId, "all");
      if (schedule.length) {
        await api.addScheduleBulk(
          userId,
          targetUnivId,
          schedule.map((ev) => ({
            subjectId: ev.subjectId || null,
            title: ev.title,
            kind: ev.kind || "class",
            dayOfWeek: ev.dayOfWeek,
            startTime: ev.startTime,
            endTime: ev.endTime,
            location: ev.location || "",
            professor: ev.professor || "",
            color: ev.color || "#38bdf8",
          }))
        );
      }
      if (studySessions.length) {
        await api.clearStudySessions(userId, targetUnivId);
        for (const sess of studySessions) {
          await api.addStudySession(userId, targetUnivId, {
            subjectId: sess.subjectId || null,
            subjectName: sess.subjectName || "Estudo Geral",
            subjectCode: sess.subjectCode || "",
            categoryId: sess.categoryId || "",
            taskId: sess.taskId || "",
            durationMinutes: sess.durationMinutes || 25,
            mode: sess.mode || "pomodoro",
            cycles: sess.cycles || 1,
            notes: sess.notes || "",
            startedAt: sess.startedAt,
            endedAt: sess.endedAt,
          });
        }
      }
      if (focusTracker) {
        await api.saveFocusTracker(userId, targetUnivId, focusTracker);
      }
      return targetUnivId;
    }

    if (backupObj.profile) {
      await api.updateProfile(userId, { ...backupObj.profile, university_id: targetUnivId });
    }
    saveLocalState(userId, targetUnivId, {
      universityId: targetUnivId,
      progress,
      schedule,
      customSubjects,
      studySessions,
      focusTracker,
    });
    return targetUnivId;
  },
};
