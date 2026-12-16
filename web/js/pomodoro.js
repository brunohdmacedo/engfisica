/**
 * EngFísica Brasil — Pomodoro Study Timer & Persistent Study Log
 * Runs as a singleton engine so countdown continues smoothly across routes.
 * Uses pure offline Web Audio API harmonic chime (zero external audio files).
 */

const CFG_KEY = "engfisica_pomo_cfg";
const BASE_TITLE = "EngFísica Brasil — Grade, Pré-requisitos, Ementas e Agenda";

const PRESETS = {
  classic: { id: "classic", label: "Clássico (25 / 5 / 15)", focusMin: 25, shortMin: 5, longMin: 15, cyclesBeforeLong: 4 },
  deep: { id: "deep", label: "Física Intensa (50 / 10 / 20)", focusMin: 50, shortMin: 10, longMin: 20, cyclesBeforeLong: 3 },
  sprint: { id: "sprint", label: "Lista Rápida (15 / 3 / 10)", focusMin: 15, shortMin: 3, longMin: 10, cyclesBeforeLong: 4 },
};

const PHASE_META = {
  focus: { label: "Foco", badge: "🎯 Foco", color: "#38bdf8" },
  short_break: { label: "Pausa Curta", badge: "☕ Pausa Curta", color: "#10b981" },
  long_break: { label: "Pausa Longa", badge: "🔋 Pausa Longa", color: "#818cf8" },
};

function esc(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function loadConfig() {
  try {
    const raw = JSON.parse(localStorage.getItem(CFG_KEY) || "null");
    if (raw && typeof raw === "object") {
      return {
        preset: raw.preset || "classic",
        focusMin: Math.max(1, Math.min(180, Number(raw.focusMin) || 25)),
        shortMin: Math.max(1, Math.min(60, Number(raw.shortMin) || 5)),
        longMin: Math.max(1, Math.min(90, Number(raw.longMin) || 15)),
        cyclesBeforeLong: Math.max(2, Math.min(8, Number(raw.cyclesBeforeLong) || 4)),
        soundEnabled: raw.soundEnabled !== false,
      };
    }
  } catch { /* ignore */ }
  return { preset: "classic", focusMin: 25, shortMin: 5, longMin: 15, cyclesBeforeLong: 4, soundEnabled: true };
}

function saveConfig(cfg) {
  try {
    localStorage.setItem(CFG_KEY, JSON.stringify(cfg));
  } catch { /* ignore */ }
}

export function formatClock(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

export function formatMinutesHuman(totalMinutes) {
  const mins = Math.max(0, Math.round(totalMinutes));
  if (mins < 60) return `${mins} min`;
  const h = Math.floor(mins / 60);
  const r = mins % 60;
  return r ? `${h}h ${r}min` : `${h}h`;
}

function playOfflineChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const notes = [523.25, 659.25, 783.99]; // C5 -> E5 -> G5
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      const start = ctx.currentTime + idx * 0.14;
      gain.gain.setValueAtTime(0.001, start);
      gain.gain.exponentialRampToValueAtTime(0.14, start + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.001, start + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(start + 0.36);
    });
    setTimeout(() => ctx.close().catch(() => {}), 900);
  } catch { /* ignore */ }
}

function phaseDurationSec(cfg, phase) {
  if (phase === "short_break") return cfg.shortMin * 60;
  if (phase === "long_break") return cfg.longMin * 60;
  return cfg.focusMin * 60;
}

const initialCfg = loadConfig();
const state = {
  cfg: initialCfg,
  phase: "focus",
  remainingSec: phaseDurationSec(initialCfg, "focus"),
  totalSec: phaseDurationSec(initialCfg, "focus"),
  running: false,
  completedCyclesInSet: 0,
  subjectId: "",
  subjectName: "Estudo Geral",
  subjectCode: "",
  note: "",
  startedAtIso: null,
};

let intervalId = null;
let onFocusCompleteCb = null;
const listeners = new Set();

function notify() {
  if (state.running) {
    document.title = `${formatClock(state.remainingSec)} · ${PHASE_META[state.phase].label} — EngFísica Brasil`;
  } else {
    document.title = BASE_TITLE;
  }
  listeners.forEach((fn) => {
    try {
      fn(state);
    } catch { /* ignore */ }
  });
}

function handlePhaseFinished(autoTriggered) {
  const finishedPhase = state.phase;
  const elapsedMin = Math.max(1, Math.round((state.totalSec - state.remainingSec) / 60) || state.cfg.focusMin);

  if (state.cfg.soundEnabled && autoTriggered) {
    playOfflineChime();
  }

  if (finishedPhase === "focus") {
    state.completedCyclesInSet = (state.completedCyclesInSet + 1) % state.cfg.cyclesBeforeLong;
    const isLong = state.completedCyclesInSet === 0;
    const endedAt = new Date().toISOString();
    const startedAt = state.startedAtIso || new Date(Date.now() - elapsedMin * 60000).toISOString();

    if (autoTriggered && onFocusCompleteCb) {
      onFocusCompleteCb({
        subjectId: state.subjectId || null,
        subjectName: state.subjectName || "Estudo Geral",
        subjectCode: state.subjectCode || "",
        durationMinutes: state.cfg.focusMin,
        mode: "pomodoro",
        cycles: 1,
        notes: state.note.trim(),
        startedAt,
        endedAt,
      });
    }

    state.phase = isLong ? "long_break" : "short_break";
  } else {
    state.phase = "focus";
  }

  state.totalSec = phaseDurationSec(state.cfg, state.phase);
  state.remainingSec = state.totalSec;
  state.running = false;
  state.startedAtIso = null;
  if (intervalId) {
    clearInterval(intervalId);
    intervalId = null;
  }
  notify();
}

export const pomodoroEngine = {
  getState: () => state,

  subscribe(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },

  setOnFocusComplete(cb) {
    onFocusCompleteCb = cb;
  },

  start() {
    if (state.running) return;
    state.running = true;
    if (!state.startedAtIso) state.startedAtIso = new Date().toISOString();
    intervalId = setInterval(() => {
      if (!state.running) return;
      state.remainingSec -= 1;
      if (state.remainingSec <= 0) {
        state.remainingSec = 0;
        handlePhaseFinished(true);
      } else {
        notify();
      }
    }, 1000);
    notify();
  },

  pause() {
    if (!state.running) return;
    state.running = false;
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    notify();
  },

  toggle() {
    if (state.running) this.pause();
    else this.start();
  },

  reset() {
    this.pause();
    state.totalSec = phaseDurationSec(state.cfg, state.phase);
    state.remainingSec = state.totalSec;
    state.startedAtIso = null;
    notify();
  },

  setPhase(nextPhase) {
    if (!PHASE_META[nextPhase]) return;
    this.pause();
    state.phase = nextPhase;
    state.totalSec = phaseDurationSec(state.cfg, nextPhase);
    state.remainingSec = state.totalSec;
    state.startedAtIso = null;
    notify();
  },

  skipPhase() {
    handlePhaseFinished(false);
  },

  setPreset(presetId) {
    const p = PRESETS[presetId];
    if (!p) return;
    this.pause();
    state.cfg = {
      ...state.cfg,
      preset: p.id,
      focusMin: p.focusMin,
      shortMin: p.shortMin,
      longMin: p.longMin,
      cyclesBeforeLong: p.cyclesBeforeLong,
    };
    saveConfig(state.cfg);
    state.phase = "focus";
    state.totalSec = phaseDurationSec(state.cfg, "focus");
    state.remainingSec = state.totalSec;
    state.startedAtIso = null;
    notify();
  },

  updateConfig(patch) {
    const wasRunning = state.running;
    if (patch.focusMin !== undefined || patch.shortMin !== undefined || patch.longMin !== undefined) {
      this.pause();
    }
    state.cfg = {
      ...state.cfg,
      ...patch,
      preset: patch.preset || "custom",
    };
    saveConfig(state.cfg);
    if (!wasRunning || patch.focusMin !== undefined || patch.shortMin !== undefined || patch.longMin !== undefined) {
      state.totalSec = phaseDurationSec(state.cfg, state.phase);
      state.remainingSec = state.totalSec;
      state.startedAtIso = null;
    }
    notify();
  },

  setSubject(subjectId, subjectName, subjectCode) {
    state.subjectId = subjectId || "";
    state.subjectName = subjectName || "Estudo Geral";
    state.subjectCode = subjectCode || "";
    notify();
  },

  setNote(note) {
    state.note = String(note || "");
  },

  getElapsedFocusMinutes() {
    if (state.phase !== "focus") return 0;
    const elapsedSec = state.totalSec - state.remainingSec;
    return Math.floor(elapsedSec / 60);
  },

  recordCurrentPartial() {
    const elapsedSec = state.totalSec - state.remainingSec;
    const mins = Math.max(1, Math.round(elapsedSec / 60));
    const endedAt = new Date().toISOString();
    const startedAt = state.startedAtIso || new Date(Date.now() - mins * 60000).toISOString();
    const payload = {
      subjectId: state.subjectId || null,
      subjectName: state.subjectName || "Estudo Geral",
      subjectCode: state.subjectCode || "",
      durationMinutes: mins,
      mode: "pomodoro",
      cycles: 1,
      notes: state.note.trim(),
      startedAt,
      endedAt,
    };
    this.reset();
    return payload;
  },
};

export function computeStudyStats(sessions) {
  const list = Array.isArray(sessions) ? sessions : [];
  const now = new Date();
  const todayKey = now.toISOString().slice(0, 10);
  const weekAgoMs = Date.now() - 7 * 24 * 3600 * 1000;

  let todayMin = 0;
  let todayCycles = 0;
  let weekMin = 0;
  let totalMin = 0;
  const bySubject = new Map();
  const daySet = new Set();

  for (const s of list) {
    const mins = Number(s.durationMinutes) || 0;
    totalMin += mins;
    const iso = s.endedAt || s.startedAt || "";
    const dKey = iso.slice(0, 10);
    if (dKey) daySet.add(dKey);
    if (dKey === todayKey) {
      todayMin += mins;
      todayCycles += Number(s.cycles) || 1;
    }
    const ts = Date.parse(iso);
    if (!Number.isNaN(ts) && ts >= weekAgoMs) {
      weekMin += mins;
    }
    const key = s.subjectId || s.subjectName || "geral";
    const cur = bySubject.get(key) || {
      subjectId: s.subjectId || null,
      name: s.subjectName || "Estudo Geral",
      code: s.subjectCode || "",
      minutes: 0,
      count: 0,
    };
    cur.minutes += mins;
    cur.count += 1;
    bySubject.set(key, cur);
  }

  // Consecutive days streak ending today or yesterday
  let streak = 0;
  const cursor = new Date(now);
  if (!daySet.has(cursor.toISOString().slice(0, 10))) {
    cursor.setDate(cursor.getDate() - 1);
  }
  while (daySet.has(cursor.toISOString().slice(0, 10))) {
    streak += 1;
    cursor.setDate(cursor.getDate() - 1);
  }

  const subjectsRanked = Array.from(bySubject.values()).sort((a, b) => b.minutes - a.minutes);
  return {
    todayMin,
    todayCycles,
    weekMin,
    totalMin,
    totalCount: list.length,
    streak,
    subjectsRanked,
  };
}

function updateLiveTimerDom(root) {
  if (!root) return;
  const timeEl = root.querySelector("#pomo-clock-text");
  const ringEl = root.querySelector("#pomo-ring-progress");
  const toggleBtn = root.querySelector("#pomo-toggle-btn");
  const partialBtn = root.querySelector("#pomo-partial-btn");
  const phaseLbl = root.querySelector("#pomo-phase-label");

  const meta = PHASE_META[state.phase];
  if (timeEl) timeEl.textContent = formatClock(state.remainingSec);
  if (phaseLbl) phaseLbl.textContent = meta.badge;
  if (toggleBtn) toggleBtn.textContent = state.running ? "⏸ Pausar" : "▶ Iniciar";

  if (ringEl) {
    const r = 92;
    const circ = 2 * Math.PI * r;
    const ratio = state.totalSec > 0 ? (state.totalSec - state.remainingSec) / state.totalSec : 0;
    ringEl.setAttribute("stroke-dashoffset", (circ * (1 - ratio)).toFixed(2));
    ringEl.setAttribute("stroke", meta.color);
  }

  if (partialBtn) {
    const elapsedSec = state.totalSec - state.remainingSec;
    const canSave = state.phase === "focus" && elapsedSec >= 30;
    partialBtn.disabled = !canSave;
    const mins = Math.max(1, Math.round(elapsedSec / 60));
    partialBtn.textContent = canSave ? `💾 Salvar Parcial (${mins} min)` : "💾 Salvar Parcial";
  }
}

export function renderFloatingPomodoroBar(barEl, { currentRoute, onOpenPomodoro }) {
  if (!barEl) return;
  const inProgress = state.running || (state.remainingSec < state.totalSec && state.remainingSec > 0);
  if (!inProgress || currentRoute === "pomodoro") {
    barEl.classList.add("hidden");
    return;
  }
  const meta = PHASE_META[state.phase];
  barEl.classList.remove("hidden");
  barEl.innerHTML = `
    <span class="pomo-mini-dot" style="background:${meta.color}"></span>
    <button type="button" class="pomo-mini-jump" id="pomo-mini-jump">
      <strong class="mono">${formatClock(state.remainingSec)}</strong>
      <span class="small muted">${esc(meta.label)} · ${esc(state.subjectName)}</span>
    </button>
    <button type="button" class="btn btn-sm" id="pomo-mini-toggle">${state.running ? "⏸" : "▶"}</button>
  `;
  barEl.querySelector("#pomo-mini-jump")?.addEventListener("click", () => onOpenPomodoro && onOpenPomodoro());
  barEl.querySelector("#pomo-mini-toggle")?.addEventListener("click", () => pomodoroEngine.toggle());
}

export function renderPomodoroView(container, ctx) {
  const { user, university, curriculum, studySessions, onAddStudySession, onDeleteStudySession, onClearStudySessions } = ctx;
  const stats = computeStudyStats(studySessions);
  const weeklyGoalMin = Math.max(60, (Number(user.weekly_study_goal) || 20) * 60);
  const weeklyPct = Math.min(100, Math.round((stats.weekMin / weeklyGoalMin) * 100));

  const inProgSubjects = curriculum.subjects.filter((s) => s.effectiveStatus === "in_progress");
  const otherSubjects = curriculum.subjects.filter((s) => s.effectiveStatus !== "in_progress");

  // Default subject selection to first in-progress subject if still generic
  if (!state.subjectId && inProgSubjects.length && state.subjectName === "Estudo Geral") {
    state.subjectId = inProgSubjects[0].id;
    state.subjectName = inProgSubjects[0].name;
    state.subjectCode = inProgSubjects[0].code;
  }

  const r = 92;
  const circ = 2 * Math.PI * r;
  const ratio = state.totalSec > 0 ? (state.totalSec - state.remainingSec) / state.totalSec : 0;
  const meta = PHASE_META[state.phase];

  const subjectOptionsHtml = `
    <option value="">Estudo Geral / Sem disciplina específica</option>
    ${
      inProgSubjects.length
        ? `<optgroup label="Cursando neste semestre">
            ${inProgSubjects
              .map(
                (s) =>
                  `<option value="${esc(s.id)}" ${state.subjectId === s.id ? "selected" : ""}>${esc(s.code)} — ${esc(s.name)}</option>`
              )
              .join("")}
          </optgroup>`
        : ""
    }
    <optgroup label="Demais disciplinas (${esc(university.acronym)})">
      ${otherSubjects
        .map(
          (s) =>
            `<option value="${esc(s.id)}" ${state.subjectId === s.id ? "selected" : ""}>${s.period}º P · ${esc(s.code)} — ${esc(s.name)}</option>`
        )
        .join("")}
    </optgroup>
  `;

  const cycleDots = Array.from({ length: state.cfg.cyclesBeforeLong }, (_, idx) => {
    const filled = idx < state.completedCyclesInSet;
    return `<span class="pomo-cycle-dot ${filled ? "filled" : ""}" title="Ciclo ${idx + 1}"></span>`;
  }).join("");

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">⏱️ Pomodoro & Registro de Estudos</h1>
        <p class="page-subtitle">Cronometre sessões de foco por disciplina e acompanhe seu tempo real de estudo em ${esc(university.acronym)} (funciona 100% offline).</p>
      </div>
      <div class="header-actions">
        <span class="badge badge-in_progress" style="padding:7px 12px;">🎯 Meta semanal: ${formatMinutesHuman(stats.weekMin)} / ${user.weekly_study_goal}h (${weeklyPct}%)</span>
      </div>
    </div>

    <div class="pomodoro-layout">
      <!-- Coluna Esquerda: Cronômetro -->
      <section class="card pomo-timer-card">
        <div class="pomo-phase-tabs" role="tablist">
          <button type="button" class="chip ${state.phase === "focus" ? "active" : ""}" data-pomo-phase="focus">🎯 Foco (${state.cfg.focusMin}m)</button>
          <button type="button" class="chip ${state.phase === "short_break" ? "active" : ""}" data-pomo-phase="short_break">☕ Pausa (${state.cfg.shortMin}m)</button>
          <button type="button" class="chip ${state.phase === "long_break" ? "active" : ""}" data-pomo-phase="long_break">🔋 Longa (${state.cfg.longMin}m)</button>
        </div>

        <div class="pomo-ring-wrap">
          <svg width="216" height="216" viewBox="0 0 216 216" aria-hidden="true">
            <circle cx="108" cy="108" r="${r}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="11" />
            <circle
              id="pomo-ring-progress"
              cx="108"
              cy="108"
              r="${r}"
              fill="none"
              stroke="${meta.color}"
              stroke-width="11"
              stroke-linecap="round"
              stroke-dasharray="${circ.toFixed(2)}"
              stroke-dashoffset="${(circ * (1 - ratio)).toFixed(2)}"
              transform="rotate(-90 108 108)"
            />
          </svg>
          <div class="pomo-ring-center">
            <span id="pomo-phase-label" class="small muted">${meta.badge}</span>
            <div id="pomo-clock-text" class="pomo-time mono">${formatClock(state.remainingSec)}</div>
            <div class="pomo-cycles" title="Ciclos até a pausa longa">${cycleDots}</div>
          </div>
        </div>

        <div class="pomo-controls">
          <button type="button" class="btn btn-primary" id="pomo-toggle-btn">${state.running ? "⏸ Pausar" : "▶ Iniciar"}</button>
          <button type="button" class="btn" id="pomo-reset-btn" title="Reiniciar fase">↺ Reiniciar</button>
          <button type="button" class="btn" id="pomo-skip-btn" title="Avançar para a próxima fase">⏭ Pular</button>
          <button type="button" class="btn btn-sm" id="pomo-sound-btn" title="Alternar aviso sonoro offline">
            ${state.cfg.soundEnabled ? "🔔 Som: On" : "🔕 Som: Off"}
          </button>
        </div>

        <div style="margin-top:10px;text-align:center;">
          <button type="button" class="btn btn-sm btn-success" id="pomo-partial-btn" ${state.phase === "focus" && state.totalSec - state.remainingSec >= 30 ? "" : "disabled"}>
            💾 Salvar Parcial
          </button>
        </div>

        <div class="form-grid" style="margin-top:16px;padding-top:14px;border-top:1px solid var(--border);">
          <div class="field">
            <label for="pomo-subject">Disciplina em estudo</label>
            <select id="pomo-subject" class="select">${subjectOptionsHtml}</select>
          </div>
          <div class="field">
            <label for="pomo-note">Anotação / tópico da sessão (opcional)</label>
            <input id="pomo-note" class="input" type="text" value="${esc(state.note)}" placeholder="Ex: Lista 3 de Eletromagnetismo — Lei de Faraday" />
          </div>
        </div>

        <div style="margin-top:14px;padding-top:14px;border-top:1px solid var(--border);">
          <div class="small muted" style="margin-bottom:8px;">Perfis rápidos de tempo:</div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;">
            ${Object.values(PRESETS)
              .map(
                (p) =>
                  `<button type="button" class="chip ${state.cfg.preset === p.id ? "active" : ""}" data-pomo-preset="${p.id}">${esc(p.label)}</button>`
              )
              .join("")}
          </div>
          <div class="pomo-cfg-grid">
            <div class="field">
              <label for="cfg-focus">Foco (min)</label>
              <input id="cfg-focus" type="number" min="1" max="180" class="input" value="${state.cfg.focusMin}" />
            </div>
            <div class="field">
              <label for="cfg-short">Pausa curta</label>
              <input id="cfg-short" type="number" min="1" max="60" class="input" value="${state.cfg.shortMin}" />
            </div>
            <div class="field">
              <label for="cfg-long">Pausa longa</label>
              <input id="cfg-long" type="number" min="1" max="90" class="input" value="${state.cfg.longMin}" />
            </div>
            <div class="field">
              <label for="cfg-cycles">Ciclos</label>
              <input id="cfg-cycles" type="number" min="2" max="8" class="input" value="${state.cfg.cyclesBeforeLong}" />
            </div>
          </div>
        </div>
      </section>

      <!-- Coluna Direita: Estatísticas, Registro Manual e Histórico -->
      <div style="display:flex;flex-direction:column;gap:16px;min-width:0;">
        <div class="kpi-grid">
          <div class="kpi-card">
            <span class="small muted">Estudado Hoje</span>
            <div class="kpi-value" style="color:var(--primary);">${formatMinutesHuman(stats.todayMin)}</div>
            <span class="small muted">${stats.todayCycles} ciclo(s) hoje</span>
          </div>
          <div class="kpi-card">
            <span class="small muted">Últimos 7 Dias</span>
            <div class="kpi-value" style="color:var(--completed);">${formatMinutesHuman(stats.weekMin)}</div>
            <div class="bar-track" style="margin-top:6px;"><div class="bar-fill" style="width:${weeklyPct}%;background:var(--completed);"></div></div>
          </div>
          <div class="kpi-card">
            <span class="small muted">Total Acumulado</span>
            <div class="kpi-value">${formatMinutesHuman(stats.totalMin)}</div>
            <span class="small muted">${stats.totalCount} sessão(ões) registradas</span>
          </div>
          <div class="kpi-card">
            <span class="small muted">Sequência Ativa</span>
            <div class="kpi-value" style="color:var(--available);">${stats.streak} dia(s)</div>
            <span class="small muted">Constância de estudo</span>
          </div>
        </div>

        <section class="card">
          <h3 class="card-title"><span>✍️ Anotar Tempo de Estudo Manual</span></h3>
          <form id="pomo-manual-form" class="form-grid">
            <div class="form-row-2">
              <div class="field">
                <label for="man-subject">Disciplina</label>
                <select id="man-subject" class="select">${subjectOptionsHtml}</select>
              </div>
              <div class="field">
                <label for="man-minutes">Duração (minutos)</label>
                <input id="man-minutes" type="number" min="1" max="720" value="45" required class="input" />
              </div>
            </div>
            <div class="field">
              <label for="man-note">O que você estudou? (opcional)</label>
              <input id="man-note" type="text" class="input" placeholder="Ex: Leitura do Halliday cap. 24 + 6 exercícios" />
            </div>
            <div style="display:flex;justify-content:flex-end;">
              <button type="submit" class="btn btn-primary btn-sm">➕ Registrar Tempo de Estudo</button>
            </div>
          </form>
        </section>

        <section class="card">
          <h3 class="card-title"><span>📊 Tempo por Disciplina</span></h3>
          ${
            stats.subjectsRanked.length
              ? stats.subjectsRanked
                  .slice(0, 8)
                  .map((item) => {
                    const pct = Math.max(8, Math.round((item.minutes / Math.max(stats.totalMin, 1)) * 100));
                    const subjObj = item.subjectId ? curriculum.allById.get(item.subjectId) : null;
                    const color = subjObj?.axisColor || "#38bdf8";
                    return `
                      <div class="bar-row">
                        <div class="bar-head">
                          <span>${item.code ? `<span class="mono muted">${esc(item.code)}</span> · ` : ""}<strong>${esc(item.name)}</strong></span>
                          <span class="mono small">${formatMinutesHuman(item.minutes)} (${item.count}x)</span>
                        </div>
                        <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${color};"></div></div>
                      </div>
                    `;
                  })
                  .join("")
              : `<p class="small muted" style="margin:0;">Nenhuma sessão registrada ainda. Inicie o Pomodoro ou anote um tempo manual acima.</p>`
          }
        </section>

        <section class="card">
          <h3 class="card-title">
            <span>📜 Histórico de Estudos (${studySessions.length})</span>
            ${
              studySessions.length
                ? `<button type="button" class="btn btn-sm btn-danger" id="pomo-clear-all-btn">🧹 Limpar histórico</button>`
                : ""
            }
          </h3>
          <div class="study-log-list">
            ${
              studySessions.length
                ? studySessions
                    .slice(0, 30)
                    .map((s) => {
                      const dt = new Date(s.endedAt || s.startedAt || Date.now());
                      const when = Number.isNaN(dt.getTime())
                        ? ""
                        : dt.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
                      return `
                        <div class="study-log-item">
                          <div style="min-width:0;flex:1;">
                            <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px;">
                              <span class="badge ${s.mode === "manual" ? "badge-available" : "badge-in_progress"}">
                                ${s.mode === "manual" ? "✍️ Manual" : "🍅 Pomodoro"} · ${s.durationMinutes} min
                              </span>
                              <strong>${s.subjectCode ? `<span class="mono muted">${esc(s.subjectCode)}</span> ` : ""}${esc(s.subjectName)}</strong>
                            </div>
                            ${s.notes ? `<div class="small muted" style="margin-top:4px;">${esc(s.notes)}</div>` : ""}
                            <div class="small muted" style="font-size:0.74rem;margin-top:2px;">${esc(when)}</div>
                          </div>
                          <button type="button" class="btn btn-sm" data-del-session="${esc(s.id)}" title="Remover registro">🗑️</button>
                        </div>
                      `;
                    })
                    .join("")
                : `<p class="small muted" style="margin:0;">Seu histórico de sessões Pomodoro e anotações aparecerá aqui.</p>`
            }
          </div>
        </section>
      </div>
    </div>
  `;

  // Bind controls
  container.querySelector("#pomo-toggle-btn").addEventListener("click", () => pomodoroEngine.toggle());
  container.querySelector("#pomo-reset-btn").addEventListener("click", () => pomodoroEngine.reset());
  container.querySelector("#pomo-skip-btn").addEventListener("click", () => pomodoroEngine.skipPhase());
  container.querySelector("#pomo-sound-btn").addEventListener("click", () => {
    pomodoroEngine.updateConfig({ soundEnabled: !state.cfg.soundEnabled, preset: state.cfg.preset });
    ctx.rerender();
  });

  container.querySelectorAll("[data-pomo-phase]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pomodoroEngine.setPhase(btn.dataset.pomoPhase);
      ctx.rerender();
    });
  });

  container.querySelectorAll("[data-pomo-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pomodoroEngine.setPreset(btn.dataset.pomoPreset);
      ctx.rerender();
    });
  });

  const bindCfg = (id, key, min, max) => {
    const el = container.querySelector(id);
    if (!el) return;
    el.addEventListener("change", () => {
      const v = Math.max(min, Math.min(max, Number(el.value) || min));
      pomodoroEngine.updateConfig({ [key]: v, preset: "custom" });
      ctx.rerender();
    });
  };
  bindCfg("#cfg-focus", "focusMin", 1, 180);
  bindCfg("#cfg-short", "shortMin", 1, 60);
  bindCfg("#cfg-long", "longMin", 1, 90);
  bindCfg("#cfg-cycles", "cyclesBeforeLong", 2, 8);

  const subjSel = container.querySelector("#pomo-subject");
  subjSel.addEventListener("change", () => {
    const sid = subjSel.value;
    const subj = sid ? curriculum.allById.get(sid) : null;
    pomodoroEngine.setSubject(sid, subj ? subj.name : "Estudo Geral", subj ? subj.code : "");
  });

  const noteInp = container.querySelector("#pomo-note");
  noteInp.addEventListener("input", () => pomodoroEngine.setNote(noteInp.value));

  container.querySelector("#pomo-partial-btn").addEventListener("click", async () => {
    const payload = pomodoroEngine.recordCurrentPartial();
    await onAddStudySession(payload);
  });

  container.querySelector("#pomo-manual-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const sid = container.querySelector("#man-subject").value;
    const subj = sid ? curriculum.allById.get(sid) : null;
    const mins = Math.max(1, Math.min(720, Number(container.querySelector("#man-minutes").value) || 25));
    const notes = container.querySelector("#man-note").value.trim();
    const nowIso = new Date().toISOString();
    await onAddStudySession({
      subjectId: sid || null,
      subjectName: subj ? subj.name : "Estudo Geral",
      subjectCode: subj ? subj.code : "",
      durationMinutes: mins,
      mode: "manual",
      cycles: 1,
      notes,
      startedAt: new Date(Date.now() - mins * 60000).toISOString(),
      endedAt: nowIso,
    });
  });

  container.querySelectorAll("[data-del-session]").forEach((btn) => {
    btn.addEventListener("click", () => onDeleteStudySession(Number(btn.dataset.delSession) || btn.dataset.delSession));
  });

  container.querySelector("#pomo-clear-all-btn")?.addEventListener("click", () => {
    if (onClearStudySessions) onClearStudySessions();
  });

  // Return lightweight live updater (called on every tick without full re-render)
  return () => updateLiveTimerDom(container);
}
