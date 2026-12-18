/**
 * EngFísica Brasil — Central de Foco, Cronômetro Persistente, Metas, Tarefas e Relatórios
 * Inspirado no fluxo offline-first de gestão de tempo por atividades (estilo Minutim),
 * integrado às disciplinas da grade, SQLite local, localStorage e backup .json.
 */

const CFG_KEY = "engfisica_pomo_cfg";
const LIVE_TIMER_KEY = "engfisica_active_timer_v2";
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

const RECURRENCE_LABELS = {
  none: "Única",
  daily: "Diária",
  weekdays: "Dias úteis",
  weekly: "Semanal",
  monthly: "Mensal",
};

export const DEFAULT_CATEGORIES = [
  { id: "cat_estudo", name: "Estudo / Disciplinas", icon: "📚", color: "#38bdf8" },
  { id: "cat_listas", name: "Listas de Exercícios", icon: "📝", color: "#818cf8" },
  { id: "cat_lab", name: "Laboratório / IC", icon: "🔬", color: "#10b981" },
  { id: "cat_prog", name: "Programação / Simulação", icon: "💻", color: "#06b6d4" },
  { id: "cat_tcc", name: "TCC / Artigos", icon: "📄", color: "#a855f7" },
  { id: "cat_lazer", name: "Lazer / Descanso", icon: "☕", color: "#f59e0b" },
];

const CHART_PALETTE = ["#38bdf8", "#818cf8", "#10b981", "#f59e0b", "#ec4899", "#06b6d4", "#a855f7", "#22c55e", "#ef4444"];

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

export function normalizeFocusTracker(raw) {
  const base = raw && typeof raw === "object" ? raw : {};
  const categories = Array.isArray(base.categories) && base.categories.length ? base.categories : DEFAULT_CATEGORIES.map((c) => ({ ...c }));
  const goals = Array.isArray(base.goals) ? base.goals : [];
  const tasks = Array.isArray(base.tasks) ? base.tasks : [];
  return { categories, goals, tasks };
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
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  if (h > 0) {
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }
  return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
}

export function formatStopwatchClock(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const rem = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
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
    const notes = [523.25, 659.25, 783.99];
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

function sendLocalNotification(title, body) {
  try {
    if (typeof Notification !== "undefined" && Notification.permission === "granted") {
      new Notification(title, { body, icon: "./icons/icon-192.png" });
    }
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
  timerMode: "stopwatch", // "stopwatch" | "pomodoro"
  phase: "focus",
  remainingSec: phaseDurationSec(initialCfg, "focus"),
  totalSec: phaseDurationSec(initialCfg, "focus"),
  accumulatedSec: 0,
  runningSinceMs: null,
  phaseEndMs: null,
  running: false,
  completedCyclesInSet: 0,
  subjectId: "",
  subjectName: "Estudo Geral",
  subjectCode: "",
  categoryId: "cat_estudo",
  taskId: "",
  note: "",
  startedAtIso: null,
};

let intervalId = null;
let onFocusCompleteCb = null;
const listeners = new Set();

function persistLiveTimer() {
  try {
    localStorage.setItem(
      LIVE_TIMER_KEY,
      JSON.stringify({
        timerMode: state.timerMode,
        phase: state.phase,
        remainingSec: state.remainingSec,
        totalSec: state.totalSec,
        accumulatedSec: state.accumulatedSec,
        runningSinceMs: state.runningSinceMs,
        phaseEndMs: state.phaseEndMs,
        running: state.running,
        completedCyclesInSet: state.completedCyclesInSet,
        subjectId: state.subjectId,
        subjectName: state.subjectName,
        subjectCode: state.subjectCode,
        categoryId: state.categoryId,
        taskId: state.taskId,
        note: state.note,
        startedAtIso: state.startedAtIso,
      })
    );
  } catch { /* ignore */ }
}

function getLiveStopwatchSec() {
  let sec = Number(state.accumulatedSec) || 0;
  if (state.running && state.runningSinceMs) {
    sec += Math.max(0, Math.floor((Date.now() - state.runningSinceMs) / 1000));
  }
  return sec;
}

function getLivePomodoroRemainingSec() {
  if (state.running && state.phaseEndMs) {
    return Math.max(0, Math.ceil((state.phaseEndMs - Date.now()) / 1000));
  }
  return Math.max(0, Math.floor(state.remainingSec));
}

function notify() {
  if (state.running) {
    if (state.timerMode === "stopwatch") {
      document.title = `${formatStopwatchClock(getLiveStopwatchSec())} · ${state.subjectName} — EngFísica Brasil`;
    } else {
      document.title = `${formatClock(getLivePomodoroRemainingSec())} · ${PHASE_META[state.phase].label} — EngFísica Brasil`;
    }
  } else {
    document.title = BASE_TITLE;
  }
  listeners.forEach((fn) => {
    try {
      fn(state);
    } catch { /* ignore */ }
  });
}

function ensureTicker() {
  if (intervalId) return;
  intervalId = setInterval(() => {
    if (!state.running) {
      clearInterval(intervalId);
      intervalId = null;
      return;
    }
    if (state.timerMode === "pomodoro") {
      const rem = getLivePomodoroRemainingSec();
      state.remainingSec = rem;
      if (rem <= 0) {
        handlePhaseFinished(true);
        return;
      }
    }
    notify();
  }, 1000);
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

    if (autoTriggered) {
      sendLocalNotification("Pomodoro concluído!", `${state.cfg.focusMin} min registrados em ${state.subjectName}.`);
      if (onFocusCompleteCb) {
        onFocusCompleteCb({
          subjectId: state.subjectId || null,
          subjectName: state.subjectName || "Estudo Geral",
          subjectCode: state.subjectCode || "",
          categoryId: state.categoryId || "cat_estudo",
          taskId: state.taskId || "",
          durationMinutes: state.cfg.focusMin,
          mode: "pomodoro",
          cycles: 1,
          notes: state.note.trim(),
          startedAt,
          endedAt,
        });
      }
    }

    state.phase = isLong ? "long_break" : "short_break";
  } else {
    if (autoTriggered) {
      sendLocalNotification("Pausa encerrada!", "Hora de voltar ao foco no EngFísica Brasil.");
    }
    state.phase = "focus";
  }

  state.totalSec = phaseDurationSec(state.cfg, state.phase);
  state.remainingSec = state.totalSec;
  state.running = false;
  state.runningSinceMs = null;
  state.phaseEndMs = null;
  state.startedAtIso = null;
  if (intervalId) {
    clearInterval(intervalId);
    intervalId = null;
  }
  persistLiveTimer();
  notify();
}

function restoreLiveTimer() {
  try {
    const saved = JSON.parse(localStorage.getItem(LIVE_TIMER_KEY) || "null");
    if (!saved || typeof saved !== "object") return;
    if (saved.timerMode === "stopwatch" || saved.timerMode === "pomodoro") state.timerMode = saved.timerMode;
    if (PHASE_META[saved.phase]) state.phase = saved.phase;
    state.totalSec = Number(saved.totalSec) || phaseDurationSec(state.cfg, state.phase);
    state.remainingSec = Number(saved.remainingSec ?? state.totalSec);
    state.accumulatedSec = Math.max(0, Number(saved.accumulatedSec) || 0);
    state.runningSinceMs = saved.runningSinceMs ? Number(saved.runningSinceMs) : null;
    state.phaseEndMs = saved.phaseEndMs ? Number(saved.phaseEndMs) : null;
    state.running = Boolean(saved.running);
    state.completedCyclesInSet = Number(saved.completedCyclesInSet) || 0;
    state.subjectId = saved.subjectId || "";
    state.subjectName = saved.subjectName || "Estudo Geral";
    state.subjectCode = saved.subjectCode || "";
    state.categoryId = saved.categoryId || "cat_estudo";
    state.taskId = saved.taskId || "";
    state.note = saved.note || "";
    state.startedAtIso = saved.startedAtIso || null;

    if (state.running) {
      if (state.timerMode === "pomodoro" && state.phaseEndMs && Date.now() >= state.phaseEndMs) {
        state.remainingSec = 0;
        state.running = false;
        state.phaseEndMs = null;
        persistLiveTimer();
      } else {
        ensureTicker();
      }
    }
  } catch { /* ignore */ }
}

restoreLiveTimer();

export const pomodoroEngine = {
  getState: () => state,
  getLiveStopwatchSec,
  getLivePomodoroRemainingSec,

  subscribe(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },

  setOnFocusComplete(cb) {
    onFocusCompleteCb = cb;
  },

  setTimerMode(mode) {
    if (mode !== "stopwatch" && mode !== "pomodoro") return;
    if (state.timerMode === mode) return;
    this.pause();
    state.timerMode = mode;
    persistLiveTimer();
    notify();
  },

  start() {
    if (state.running) return;
    state.running = true;
    const now = Date.now();
    if (!state.startedAtIso) state.startedAtIso = new Date(now).toISOString();
    if (state.timerMode === "stopwatch") {
      state.runningSinceMs = now;
    } else {
      state.phaseEndMs = now + Math.max(1, state.remainingSec) * 1000;
    }
    ensureTicker();
    persistLiveTimer();
    notify();
  },

  pause() {
    if (!state.running) return;
    if (state.timerMode === "stopwatch") {
      state.accumulatedSec = getLiveStopwatchSec();
      state.runningSinceMs = null;
    } else {
      state.remainingSec = getLivePomodoroRemainingSec();
      state.phaseEndMs = null;
    }
    state.running = false;
    if (intervalId) {
      clearInterval(intervalId);
      intervalId = null;
    }
    persistLiveTimer();
    notify();
  },

  toggle() {
    if (state.running) this.pause();
    else this.start();
  },

  reset() {
    this.pause();
    if (state.timerMode === "stopwatch") {
      state.accumulatedSec = 0;
      state.runningSinceMs = null;
    } else {
      state.totalSec = phaseDurationSec(state.cfg, state.phase);
      state.remainingSec = state.totalSec;
      state.phaseEndMs = null;
    }
    state.startedAtIso = null;
    persistLiveTimer();
    notify();
  },

  setPhase(nextPhase) {
    if (!PHASE_META[nextPhase]) return;
    this.pause();
    state.phase = nextPhase;
    state.totalSec = phaseDurationSec(state.cfg, nextPhase);
    state.remainingSec = state.totalSec;
    state.startedAtIso = null;
    persistLiveTimer();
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
    persistLiveTimer();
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
    persistLiveTimer();
    notify();
  },

  setSubject(subjectId, subjectName, subjectCode) {
    state.subjectId = subjectId || "";
    state.subjectName = subjectName || "Estudo Geral";
    state.subjectCode = subjectCode || "";
    persistLiveTimer();
    notify();
  },

  setCategory(categoryId) {
    state.categoryId = categoryId || "cat_estudo";
    persistLiveTimer();
    notify();
  },

  setTask(taskId) {
    state.taskId = taskId || "";
    persistLiveTimer();
    notify();
  },

  setNote(note) {
    state.note = String(note || "");
    persistLiveTimer();
  },

  startForTask(task, subjects) {
    this.pause();
    state.timerMode = "stopwatch";
    state.accumulatedSec = 0;
    state.startedAtIso = null;
    state.taskId = task.id || "";
    state.categoryId = task.categoryId || "cat_estudo";
    state.note = task.title || "";
    const sub = (subjects || []).find((s) => s.id === task.subjectId);
    if (sub) {
      state.subjectId = sub.id;
      state.subjectName = sub.name;
      state.subjectCode = sub.code;
    } else {
      state.subjectId = "";
      state.subjectName = "Estudo Geral";
      state.subjectCode = "";
    }
    this.start();
  },

  getElapsedFocusMinutes() {
    if (state.timerMode === "stopwatch") {
      return Math.floor(getLiveStopwatchSec() / 60);
    }
    if (state.phase !== "focus") return 0;
    const elapsedSec = state.totalSec - getLivePomodoroRemainingSec();
    return Math.floor(elapsedSec / 60);
  },

  recordCurrentPartial(adjustMinusMin = 0) {
    const rawElapsedSec =
      state.timerMode === "stopwatch"
        ? getLiveStopwatchSec()
        : state.totalSec - getLivePomodoroRemainingSec();
    const adjustedSec = Math.max(60, rawElapsedSec - Math.max(0, Number(adjustMinusMin) || 0) * 60);
    const mins = Math.max(1, Math.min(720, Math.round(adjustedSec / 60)));
    const endedAtMs = Date.now() - Math.max(0, Number(adjustMinusMin) || 0) * 60000;
    const endedAt = new Date(endedAtMs).toISOString();
    const startedAt = state.startedAtIso || new Date(endedAtMs - mins * 60000).toISOString();
    const payload = {
      subjectId: state.subjectId || null,
      subjectName: state.subjectName || "Estudo Geral",
      subjectCode: state.subjectCode || "",
      categoryId: state.categoryId || "cat_estudo",
      taskId: state.taskId || "",
      durationMinutes: mins,
      mode: state.timerMode === "stopwatch" ? "stopwatch" : "pomodoro",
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
  const byCategory = new Map();
  const byTask = new Map();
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
    const sKey = s.subjectId || s.subjectName || "geral";
    const curS = bySubject.get(sKey) || {
      subjectId: s.subjectId || null,
      name: s.subjectName || "Estudo Geral",
      code: s.subjectCode || "",
      minutes: 0,
      count: 0,
    };
    curS.minutes += mins;
    curS.count += 1;
    bySubject.set(sKey, curS);

    const cKey = s.categoryId || "cat_estudo";
    byCategory.set(cKey, (byCategory.get(cKey) || 0) + mins);

    if (s.taskId) {
      byTask.set(s.taskId, (byTask.get(s.taskId) || 0) + mins);
    }
  }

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
    byCategory,
    byTask,
  };
}

function evaluateGoalProgress(goal, sessions) {
  const now = new Date();
  const todayKey = now.toISOString().slice(0, 10);
  const weekStartMs = Date.now() - 7 * 24 * 3600 * 1000;

  let actualMin = 0;
  for (const s of sessions || []) {
    const iso = s.endedAt || s.startedAt || "";
    const dKey = iso.slice(0, 10);
    const ts = Date.parse(iso);
    if (goal.period === "daily") {
      if (dKey !== todayKey) continue;
    } else {
      if (Number.isNaN(ts) || ts < weekStartMs) continue;
    }

    if (goal.targetType === "category") {
      if ((s.categoryId || "cat_estudo") !== goal.targetKey) continue;
    } else if (goal.targetType === "subject") {
      if ((s.subjectId || "") !== goal.targetKey) continue;
    }
    actualMin += Number(s.durationMinutes) || 0;
  }

  const targetMin = Math.max(1, Number(goal.targetMinutes) || 60);
  const pct = Math.min(100, Math.round((actualMin / targetMin) * 100));
  const isMax = goal.rule === "max";
  const met = isMax ? actualMin <= targetMin : actualMin >= targetMin;
  const exceeded = isMax && actualMin > targetMin;
  return { actualMin, targetMin, pct, isMax, met, exceeded };
}

function buildDonutSvg(items, totalMin) {
  if (!items.length || totalMin <= 0) {
    return `<div class="muted small" style="padding:28px;text-align:center;">Sem sessões registradas neste período.</div>`;
  }
  const r = 68;
  const cx = 92;
  const cy = 92;
  const circ = 2 * Math.PI * r;
  let offset = 0;
  const slices = items
    .map((it, idx) => {
      const frac = it.minutes / totalMin;
      const len = frac * circ;
      const col = it.color || CHART_PALETTE[idx % CHART_PALETTE.length];
      const seg = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${col}" stroke-width="22" stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${cx} ${cy})"><title>${esc(it.label)}: ${formatMinutesHuman(it.minutes)} (${Math.round(frac * 100)}%)</title></circle>`;
      offset += len;
      return seg;
    })
    .join("");

  return `
    <div class="focus-donut-wrap">
      <svg width="184" height="184" viewBox="0 0 184 184" aria-label="Distribuição de tempo">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="rgba(148,163,184,0.14)" stroke-width="22" />
        ${slices}
        <text x="${cx}" y="${cy - 4}" text-anchor="middle" fill="currentColor" font-weight="800" font-size="16">${esc(formatMinutesHuman(totalMin))}</text>
        <text x="${cx}" y="${cy + 14}" text-anchor="middle" fill="#94a3b8" font-size="10.5">no período</text>
      </svg>
      <div class="focus-donut-legend">
        ${items
          .map((it, idx) => {
            const pct = Math.round((it.minutes / totalMin) * 100);
            const col = it.color || CHART_PALETTE[idx % CHART_PALETTE.length];
            return `
              <div class="focus-legend-row">
                <span style="display:flex;align-items:center;gap:7px;min-width:0;">
                  <span style="width:10px;height:10px;border-radius:50%;background:${col};flex-shrink:0;"></span>
                  <span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(it.label)}</span>
                </span>
                <strong class="mono" style="flex-shrink:0;">${formatMinutesHuman(it.minutes)} (${pct}%)</strong>
              </div>
            `;
          })
          .join("")}
      </div>
    </div>
  `;
}

function buildTrendBarsHtml(sessions, range) {
  const buckets = [];
  const now = new Date();
  if (range === "month" || range === "year") {
    // Last 8 weeks
    for (let w = 7; w >= 0; w--) {
      const end = new Date(now.getTime() - w * 7 * 86400000);
      const start = new Date(end.getTime() - 6 * 86400000);
      buckets.push({
        label: `S-${w === 0 ? "atual" : w}`,
        startMs: new Date(start.toISOString().slice(0, 10) + "T00:00:00Z").getTime(),
        endMs: new Date(end.toISOString().slice(0, 10) + "T23:59:59Z").getTime(),
        minutes: 0,
      });
    }
  } else {
    // Last 7 days
    const daysPt = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
    for (let d = 6; d >= 0; d--) {
      const dtObj = new Date(now);
      dtObj.setDate(now.getDate() - d);
      const key = dtObj.toISOString().slice(0, 10);
      buckets.push({
        label: daysPt[dtObj.getDay()],
        dateKey: key,
        minutes: 0,
      });
    }
  }

  for (const s of sessions || []) {
    const iso = s.endedAt || s.startedAt || "";
    const dKey = iso.slice(0, 10);
    const ts = Date.parse(iso);
    const mins = Number(s.durationMinutes) || 0;
    for (const b of buckets) {
      if (b.dateKey) {
        if (dKey === b.dateKey) b.minutes += mins;
      } else if (!Number.isNaN(ts) && ts >= b.startMs && ts <= b.endMs) {
        b.minutes += mins;
      }
    }
  }

  const maxMin = Math.max(30, ...buckets.map((b) => b.minutes));
  return `
    <div class="report-bars">
      ${buckets
        .map((b) => {
          const pct = Math.max(4, Math.round((b.minutes / maxMin) * 100));
          return `
            <div class="report-bar-col" title="${esc(b.label)}: ${formatMinutesHuman(b.minutes)}">
              <span class="small muted mono" style="font-size:0.68rem;">${b.minutes > 0 ? formatMinutesHuman(b.minutes) : "0m"}</span>
              <div class="report-bar-track">
                <div class="report-bar-fill" style="height:${b.minutes > 0 ? pct : 3}%;opacity:${b.minutes > 0 ? 1 : 0.25};"></div>
              </div>
              <span class="small muted" style="font-size:0.72rem;">${esc(b.label)}</span>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function downloadReportCsv(sessions, catMap) {
  const header = "Data,Inicio,Fim,Modo,Categoria,Disciplina,Codigo,Minutos,Notas";
  const rows = (sessions || []).map((s) => {
    const cat = catMap.get(s.categoryId || "cat_estudo")?.name || "Estudo";
    const cols = [
      (s.endedAt || s.startedAt || "").slice(0, 10),
      s.startedAt || "",
      s.endedAt || "",
      s.mode || "pomodoro",
      cat,
      s.subjectName || "Estudo Geral",
      s.subjectCode || "",
      String(s.durationMinutes || 0),
      String(s.notes || "").replace(/"/g, '""'),
    ];
    return cols.map((c) => `"${c}"`).join(",");
  });
  const blob = new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `engfisica-relatorio-tempo-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function updateLiveTimerDom(root) {
  if (!root) return;
  const timeEl = root.querySelector("#pomo-clock-text");
  const ringEl = root.querySelector("#pomo-ring-progress");
  const toggleBtn = root.querySelector("#pomo-toggle-btn");
  const partialBtn = root.querySelector("#pomo-partial-btn");
  const phaseLbl = root.querySelector("#pomo-phase-label");

  const r = 92;
  const circ = 2 * Math.PI * r;

  if (state.timerMode === "stopwatch") {
    const elapsed = getLiveStopwatchSec();
    if (timeEl) timeEl.textContent = formatStopwatchClock(elapsed);
    if (phaseLbl) phaseLbl.textContent = state.running ? "⏱️ Cronometrando (persistente)" : elapsed > 0 ? "⏸ Cronômetro Pausado" : "⏱️ Cronômetro Livre";
    if (toggleBtn) toggleBtn.textContent = state.running ? "⏸ Pausar" : elapsed > 0 ? "▶ Retomar" : "▶ Iniciar";
    if (ringEl) {
      const cycleRatio = (elapsed % 3600) / 3600;
      ringEl.setAttribute("stroke-dashoffset", (circ * (1 - cycleRatio)).toFixed(2));
      ringEl.setAttribute("stroke", "#38bdf8");
    }
    if (partialBtn) {
      const canSave = elapsed >= 30;
      partialBtn.disabled = !canSave;
      const mins = Math.max(1, Math.round(elapsed / 60));
      partialBtn.textContent = canSave ? `⏹ Parar e Salvar (${mins} min)` : "⏹ Parar e Salvar";
    }
    return;
  }

  const rem = getLivePomodoroRemainingSec();
  const meta = PHASE_META[state.phase];
  if (timeEl) timeEl.textContent = formatClock(rem);
  if (phaseLbl) phaseLbl.textContent = meta.badge;
  if (toggleBtn) toggleBtn.textContent = state.running ? "⏸ Pausar" : "▶ Iniciar";

  if (ringEl) {
    const ratio = state.totalSec > 0 ? (state.totalSec - rem) / state.totalSec : 0;
    ringEl.setAttribute("stroke-dashoffset", (circ * (1 - ratio)).toFixed(2));
    ringEl.setAttribute("stroke", meta.color);
  }

  if (partialBtn) {
    const elapsedSec = state.totalSec - rem;
    const canSave = state.phase === "focus" && elapsedSec >= 30;
    partialBtn.disabled = !canSave;
    const mins = Math.max(1, Math.round(elapsedSec / 60));
    partialBtn.textContent = canSave ? `💾 Salvar Parcial (${mins} min)` : "💾 Salvar Parcial";
  }
}

export function renderFloatingPomodoroBar(barEl, { currentRoute, onOpenPomodoro }) {
  if (!barEl) return;
  const elapsedSw = getLiveStopwatchSec();
  const remPomo = getLivePomodoroRemainingSec();
  const inProgress =
    state.timerMode === "stopwatch"
      ? state.running || elapsedSw > 0
      : state.running || (remPomo < state.totalSec && remPomo > 0);

  if (!inProgress || currentRoute === "pomodoro") {
    barEl.classList.add("hidden");
    return;
  }

  const color = state.timerMode === "stopwatch" ? "#38bdf8" : PHASE_META[state.phase].color;
  const clockTxt = state.timerMode === "stopwatch" ? formatStopwatchClock(elapsedSw) : formatClock(remPomo);
  const modeLbl = state.timerMode === "stopwatch" ? "Cronômetro" : PHASE_META[state.phase].label;

  barEl.classList.remove("hidden");
  barEl.innerHTML = `
    <span class="pomo-mini-dot" style="background:${color}"></span>
    <button type="button" class="pomo-mini-jump" id="pomo-mini-jump">
      <strong class="mono">${clockTxt}</strong>
      <span class="small muted">${esc(modeLbl)} · ${esc(state.subjectName)}</span>
    </button>
    <button type="button" class="btn btn-sm" id="pomo-mini-toggle">${state.running ? "⏸" : "▶"}</button>
  `;
  barEl.querySelector("#pomo-mini-jump")?.addEventListener("click", () => onOpenPomodoro && onOpenPomodoro());
  barEl.querySelector("#pomo-mini-toggle")?.addEventListener("click", () => pomodoroEngine.toggle());
}

export function renderPomodoroView(container, ctx) {
  const {
    user,
    university,
    curriculum,
    studySessions,
    focusTracker,
    ui,
    rerender,
    onAddStudySession,
    onUpdateStudySession,
    onDeleteStudySession,
    onClearStudySessions,
    onSaveFocusTracker,
  } = ctx;

  const tracker = normalizeFocusTracker(focusTracker);
  const catMap = new Map(tracker.categories.map((c) => [c.id, c]));
  const stats = computeStudyStats(studySessions);
  const weeklyGoalMin = Math.max(60, (Number(user.weekly_study_goal) || 20) * 60);
  const weeklyPct = Math.min(100, Math.round((stats.weekMin / weeklyGoalMin) * 100));

  const activeTab = ui.focusTab || "timer";
  const reportRange = ui.focusReportRange || "week";
  const reportGroupBy = ui.focusReportGroupBy || "category";
  const editingSessionId = ui.editingSessionId || null;

  const inProgSubjects = curriculum.subjects.filter((s) => s.effectiveStatus === "in_progress");
  const otherSubjects = curriculum.subjects.filter((s) => s.effectiveStatus !== "in_progress");
  const subjById = new Map(curriculum.subjects.map((s) => [s.id, s]));

  if (!state.subjectId && inProgSubjects.length && state.subjectName === "Estudo Geral") {
    state.subjectId = inProgSubjects[0].id;
    state.subjectName = inProgSubjects[0].name;
    state.subjectCode = inProgSubjects[0].code;
  }

  const subjectOptionsHtml = (selectedId = state.subjectId) => `
    <option value="">Estudo Geral / Sem disciplina específica</option>
    ${
      inProgSubjects.length
        ? `<optgroup label="Cursando neste semestre">
            ${inProgSubjects
              .map(
                (s) =>
                  `<option value="${escAttr(s.id)}" ${selectedId === s.id ? "selected" : ""}>${esc(s.code)} — ${esc(s.name)}</option>`
              )
              .join("")}
          </optgroup>`
        : ""
    }
    <optgroup label="Demais disciplinas (${esc(university.acronym)})">
      ${otherSubjects
        .map(
          (s) =>
            `<option value="${escAttr(s.id)}" ${selectedId === s.id ? "selected" : ""}>${s.period}º P · ${esc(s.code)} — ${esc(s.name)}</option>`
        )
        .join("")}
    </optgroup>
  `;

  const categoryOptionsHtml = (selectedId = state.categoryId) =>
    tracker.categories
      .map(
        (c) => `<option value="${escAttr(c.id)}" ${selectedId === c.id ? "selected" : ""}>${c.icon || "🏷️"} ${esc(c.name)}</option>`
      )
      .join("");

  const activeTasks = tracker.tasks.filter((t) => !t.completed);
  const goalsEvaluated = tracker.goals.map((g) => ({ goal: g, eval: evaluateGoalProgress(g, studySessions) }));
  const metGoalsCount = goalsEvaluated.filter((x) => x.eval.met).length;

  const r = 92;
  const circ = 2 * Math.PI * r;
  const isSw = state.timerMode === "stopwatch";
  const swSec = getLiveStopwatchSec();
  const pomoRem = getLivePomodoroRemainingSec();
  const ringRatio = isSw ? (swSec % 3600) / 3600 : state.totalSec > 0 ? (state.totalSec - pomoRem) / state.totalSec : 0;
  const ringColor = isSw ? "#38bdf8" : PHASE_META[state.phase].color;
  const clockInitial = isSw ? formatStopwatchClock(swSec) : formatClock(pomoRem);
  const badgeInitial = isSw
    ? state.running
      ? "⏱️ Cronometrando (persistente)"
      : swSec > 0
      ? "⏸ Cronômetro Pausado"
      : "⏱️ Cronômetro Livre"
    : PHASE_META[state.phase].badge;

  const cycleDots = Array.from({ length: state.cfg.cyclesBeforeLong }, (_, idx) => {
    const filled = idx < state.completedCyclesInSet;
    return `<span class="pomo-cycle-dot ${filled ? "filled" : ""}" title="Ciclo ${idx + 1}"></span>`;
  }).join("");

  // Filter sessions for Reports tab
  const nowMs = Date.now();
  const todayStr = new Date().toISOString().slice(0, 10);
  const customFrom = ui.focusReportFrom || new Date(nowMs - 14 * 86400000).toISOString().slice(0, 10);
  const customTo = ui.focusReportTo || todayStr;
  const filteredReportSessions = (studySessions || []).filter((s) => {
    const iso = s.endedAt || s.startedAt || "";
    const dKey = iso.slice(0, 10);
    const ts = Date.parse(iso);
    if (reportRange === "today") return dKey === todayStr;
    if (reportRange === "week") return !Number.isNaN(ts) && ts >= nowMs - 7 * 86400000;
    if (reportRange === "month") return !Number.isNaN(ts) && ts >= nowMs - 30 * 86400000;
    if (reportRange === "year") return !Number.isNaN(ts) && ts >= nowMs - 365 * 86400000;
    if (reportRange === "custom") return dKey >= customFrom && dKey <= customTo;
    return true;
  });

  const reportTotalMin = filteredReportSessions.reduce((acc, s) => acc + (Number(s.durationMinutes) || 0), 0);
  const reportGroupsMap = new Map();
  for (const s of filteredReportSessions) {
    const mins = Number(s.durationMinutes) || 0;
    if (reportGroupBy === "category") {
      const cid = s.categoryId || "cat_estudo";
      const cat = catMap.get(cid) || { name: "Estudo / Disciplinas", icon: "📚", color: "#38bdf8" };
      const cur = reportGroupsMap.get(cid) || { label: `${cat.icon || "🏷️"} ${cat.name}`, color: cat.color, minutes: 0 };
      cur.minutes += mins;
      reportGroupsMap.set(cid, cur);
    } else {
      const sid = s.subjectId || s.subjectName || "geral";
      const cur = reportGroupsMap.get(sid) || {
        label: s.subjectCode ? `${s.subjectCode} — ${s.subjectName}` : s.subjectName || "Estudo Geral",
        color: null,
        minutes: 0,
      };
      cur.minutes += mins;
      reportGroupsMap.set(sid, cur);
    }
  }
  const reportItems = Array.from(reportGroupsMap.values()).sort((a, b) => b.minutes - a.minutes);

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">⏱️ Foco, Cronômetro, Metas &amp; Relatórios</h1>
        <p class="page-subtitle">Cronômetro persistente por atividade/disciplina (continua contando mesmo ao fechar o app), Pomodoro, metas semanais, tarefas recorrentes e relatórios offline em ${esc(university.acronym)}.</p>
      </div>
      <div class="header-actions">
        <span class="badge badge-in_progress" style="padding:7px 12px;">🎯 Meta semanal: ${formatMinutesHuman(stats.weekMin)} / ${user.weekly_study_goal}h (${weeklyPct}%)</span>
      </div>
    </div>

    <div class="tabs-bar focus-subtabs" role="tablist" aria-label="Módulos de gestão do tempo">
      <button type="button" class="tab-btn ${activeTab === "timer" ? "active" : ""}" data-focus-tab="timer">⏱️ Cronômetro &amp; Foco</button>
      <button type="button" class="tab-btn ${activeTab === "goals" ? "active" : ""}" data-focus-tab="goals">🎯 Metas &amp; Limites (${tracker.goals.length})</button>
      <button type="button" class="tab-btn ${activeTab === "tasks" ? "active" : ""}" data-focus-tab="tasks">✅ Tarefas (${activeTasks.length})</button>
      <button type="button" class="tab-btn ${activeTab === "reports" ? "active" : ""}" data-focus-tab="reports">📊 Relatórios</button>
    </div>

    ${
      activeTab === "timer"
        ? `
      <div class="pomodoro-layout">
        <!-- Coluna Esquerda: Cronômetro Livre + Pomodoro -->
        <section class="card pomo-timer-card">
          <div class="focus-mode-switch" role="tablist" aria-label="Modo do cronômetro">
            <button type="button" class="chip ${isSw ? "active" : ""}" data-timer-mode="stopwatch">⏱️ Cronômetro Livre</button>
            <button type="button" class="chip ${!isSw ? "active" : ""}" data-timer-mode="pomodoro">🍅 Modo Pomodoro</button>
          </div>

          ${
            !isSw
              ? `<div class="pomo-phase-tabs" role="tablist" style="margin-top:10px;">
                  <button type="button" class="chip ${state.phase === "focus" ? "active" : ""}" data-pomo-phase="focus">🎯 Foco (${state.cfg.focusMin}m)</button>
                  <button type="button" class="chip ${state.phase === "short_break" ? "active" : ""}" data-pomo-phase="short_break">☕ Pausa (${state.cfg.shortMin}m)</button>
                  <button type="button" class="chip ${state.phase === "long_break" ? "active" : ""}" data-pomo-phase="long_break">🔋 Longa (${state.cfg.longMin}m)</button>
                </div>`
              : ""
          }

          <div class="pomo-ring-wrap">
            <svg width="216" height="216" viewBox="0 0 216 216" aria-hidden="true">
              <circle cx="108" cy="108" r="${r}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="11" />
              <circle
                id="pomo-ring-progress"
                cx="108"
                cy="108"
                r="${r}"
                fill="none"
                stroke="${ringColor}"
                stroke-width="11"
                stroke-linecap="round"
                stroke-dasharray="${circ.toFixed(2)}"
                stroke-dashoffset="${(circ * (1 - ringRatio)).toFixed(2)}"
                transform="rotate(-90 108 108)"
              />
            </svg>
            <div class="pomo-ring-center">
              <span id="pomo-phase-label" class="small muted">${badgeInitial}</span>
              <div id="pomo-clock-text" class="pomo-time mono" style="${isSw ? "font-size:2.1rem;" : ""}">${clockInitial}</div>
              ${!isSw ? `<div class="pomo-cycles" title="Ciclos até a pausa longa">${cycleDots}</div>` : `<span class="small muted" style="font-size:0.72rem;">Salvo ao vivo offline</span>`}
            </div>
          </div>

          <div class="pomo-controls">
            <button type="button" class="btn btn-primary" id="pomo-toggle-btn">${state.running ? "⏸ Pausar" : isSw && swSec > 0 ? "▶ Retomar" : "▶ Iniciar"}</button>
            <button type="button" class="btn" id="pomo-reset-btn" title="Zerar cronômetro">↺ Zerar</button>
            ${!isSw ? `<button type="button" class="btn" id="pomo-skip-btn" title="Avançar fase">⏭ Pular</button>` : ""}
            <button type="button" class="btn btn-sm" id="pomo-sound-btn" title="Alternar aviso sonoro offline">
              ${state.cfg.soundEnabled ? "🔔 Som: On" : "🔕 Som: Off"}
            </button>
          </div>

          <div style="margin-top:10px;display:flex;justify-content:center;gap:8px;flex-wrap:wrap;">
            <button type="button" class="btn btn-sm btn-success" id="pomo-partial-btn" ${(isSw ? swSec >= 30 : state.phase === "focus" && state.totalSec - pomoRem >= 30) ? "" : "disabled"}>
              ${isSw ? "⏹ Parar e Salvar" : "💾 Salvar Parcial"}
            </button>
            ${
              isSw && swSec >= 900
                ? `<button type="button" class="btn btn-sm" id="pomo-save-minus15" title="Esqueceu ligado? Salva descontando 15 minutos">🕒 Esqueceu ligado (-15m)</button>`
                : ""
            }
          </div>

          <div class="form-grid" style="margin-top:16px;padding-top:14px;border-top:1px solid var(--border);">
            <div class="field">
              <label for="pomo-category">Categoria / Atividade</label>
              <div style="display:flex;gap:6px;">
                <select id="pomo-category" class="select" style="flex:1;">${categoryOptionsHtml(state.categoryId)}</select>
                <button type="button" class="btn btn-sm" id="btn-toggle-new-cat" title="Criar nova categoria personalizada">+ Nova</button>
              </div>
            </div>

            <div id="new-cat-box" class="card hidden" style="padding:10px;background:var(--surface);">
              <div class="form-row-2">
                <div class="field">
                  <label for="new-cat-name">Nome da categoria</label>
                  <input id="new-cat-name" type="text" class="input" placeholder="Ex: Iniciação Científica" />
                </div>
                <div class="field">
                  <label for="new-cat-icon">Ícone &amp; Cor</label>
                  <div style="display:flex;gap:6px;">
                    <input id="new-cat-icon" type="text" class="input" value="⚛️" style="width:58px;text-align:center;" maxlength="4" />
                    <input id="new-cat-color" type="color" value="#38bdf8" style="height:38px;width:48px;border:none;background:transparent;cursor:pointer;" />
                  </div>
                </div>
              </div>
              <div style="margin-top:8px;display:flex;justify-content:flex-end;gap:6px;">
                <button type="button" class="btn btn-sm" id="btn-cancel-new-cat">Cancelar</button>
                <button type="button" class="btn btn-sm btn-primary" id="btn-save-new-cat">Criar Categoria</button>
              </div>
            </div>

            <div class="field">
              <label for="pomo-subject">Disciplina vinculada</label>
              <select id="pomo-subject" class="select">${subjectOptionsHtml(state.subjectId)}</select>
            </div>

            ${
              activeTasks.length
                ? `<div class="field">
                    <label for="pomo-task">Tarefa vinculada (opcional · compara estimado × realizado)</label>
                    <select id="pomo-task" class="select">
                      <option value="">Nenhuma tarefa específica</option>
                      ${activeTasks
                        .map((t) => `<option value="${escAttr(t.id)}" ${state.taskId === t.id ? "selected" : ""}>✅ ${esc(t.title)} (${t.estimatedMinutes}m est.)</option>`)
                        .join("")}
                    </select>
                  </div>`
                : ""
            }

            <div class="field">
              <label for="pomo-note">Anotação / tópico da sessão (opcional)</label>
              <input id="pomo-note" class="input" type="text" value="${escAttr(state.note)}" placeholder="Ex: Lista 3 de Eletromagnetismo — Lei de Faraday" />
            </div>
          </div>

          ${
            !isSw
              ? `<div style="margin-top:14px;padding-top:14px;border-top:1px solid var(--border);">
                  <div class="small muted" style="margin-bottom:8px;">Perfis rápidos de Pomodoro:</div>
                  <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px;">
                    ${Object.values(PRESETS)
                      .map((p) => `<button type="button" class="chip ${state.cfg.preset === p.id ? "active" : ""}" data-pomo-preset="${p.id}">${esc(p.label)}</button>`)
                      .join("")}
                  </div>
                  <div class="pomo-cfg-grid">
                    <div class="field"><label for="cfg-focus">Foco (min)</label><input id="cfg-focus" type="number" min="1" max="180" class="input" value="${state.cfg.focusMin}" /></div>
                    <div class="field"><label for="cfg-short">Pausa curta</label><input id="cfg-short" type="number" min="1" max="60" class="input" value="${state.cfg.shortMin}" /></div>
                    <div class="field"><label for="cfg-long">Pausa longa</label><input id="cfg-long" type="number" min="1" max="90" class="input" value="${state.cfg.longMin}" /></div>
                    <div class="field"><label for="cfg-cycles">Ciclos</label><input id="cfg-cycles" type="number" min="2" max="8" class="input" value="${state.cfg.cyclesBeforeLong}" /></div>
                  </div>
                </div>`
              : ""
          }
        </section>

        <!-- Coluna Direita: KPIs, Registro Retroativo e Histórico Editável -->
        <div style="display:flex;flex-direction:column;gap:16px;min-width:0;">
          <div class="kpi-grid">
            <div class="kpi-card">
              <span class="small muted">Estudado Hoje</span>
              <div class="kpi-value" style="color:var(--primary);">${formatMinutesHuman(stats.todayMin)}</div>
              <span class="small muted">${stats.todayCycles} registro(s) hoje</span>
            </div>
            <div class="kpi-card">
              <span class="small muted">Últimos 7 Dias</span>
              <div class="kpi-value" style="color:var(--completed);">${formatMinutesHuman(stats.weekMin)}</div>
              <div class="bar-track" style="margin-top:6px;"><div class="bar-fill" style="width:${weeklyPct}%;background:var(--completed);"></div></div>
            </div>
            <div class="kpi-card">
              <span class="small muted">Metas Cumpridas</span>
              <div class="kpi-value" style="color:var(--in-progress);">${metGoalsCount}/${tracker.goals.length}</div>
              <span class="small muted">${tracker.goals.length ? "Acompanhamento automático" : "Crie na aba Metas"}</span>
            </div>
            <div class="kpi-card">
              <span class="small muted">Sequência Ativa</span>
              <div class="kpi-value" style="color:var(--available);">${stats.streak} dia(s)</div>
              <span class="small muted">Constância de estudo</span>
            </div>
          </div>

          <section class="card">
            <h3 class="card-title"><span>✍️ Registro Retroativo / Manual (Esqueceu de ligar?)</span></h3>
            <form id="pomo-manual-form" class="form-grid">
              <div class="form-row-2">
                <div class="field">
                  <label for="man-category">Categoria</label>
                  <select id="man-category" class="select">${categoryOptionsHtml(state.categoryId)}</select>
                </div>
                <div class="field">
                  <label for="man-subject">Disciplina</label>
                  <select id="man-subject" class="select">${subjectOptionsHtml(state.subjectId)}</select>
                </div>
              </div>
              <div class="form-row-2">
                <div class="field">
                  <label for="man-date">Data</label>
                  <input id="man-date" type="date" class="input" value="${todayStr}" required />
                </div>
                <div class="field">
                  <label for="man-minutes">Duração (minutos)</label>
                  <input id="man-minutes" type="number" min="1" max="720" value="45" required class="input" />
                </div>
              </div>
              <div class="field">
                <label for="man-notes">O que você fez? (opcional)</label>
                <input id="man-notes" type="text" class="input" placeholder="Ex: Resolvi exercícios do capítulo 4 de Griffiths" />
              </div>
              <div style="display:flex;justify-content:flex-end;">
                <button type="submit" class="btn btn-primary btn-sm">+ Registrar Tempo</button>
              </div>
            </form>
          </section>

          <section class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
              <h3 class="card-title" style="margin:0;"><span>🕒 Histórico de Atividades (${(studySessions || []).length})</span></h3>
              ${
                (studySessions || []).length
                  ? `<button type="button" class="btn btn-sm btn-danger" id="pomo-clear-all-btn">🗑️ Limpar Histórico</button>`
                  : ""
              }
            </div>
            ${
              (studySessions || []).length
                ? `<div class="pomo-history-list">
                    ${studySessions
                      .slice(0, 25)
                      .map((s) => {
                        const dt = new Date(s.endedAt || s.startedAt || Date.now());
                        const dtStr = Number.isNaN(dt.getTime())
                          ? ""
                          : dt.toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
                        const cat = catMap.get(s.categoryId || "cat_estudo") || DEFAULT_CATEGORIES[0];
                        const modeBadge = s.mode === "stopwatch" ? "⏱️ Cronômetro" : s.mode === "manual" ? "✍️ Manual" : "🍅 Pomodoro";
                        const isEditing = String(editingSessionId) === String(s.id);
                        return `
                          <div class="pomo-history-item" style="flex-direction:column;align-items:stretch;gap:8px;">
                            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                              <div style="min-width:0;flex:1;">
                                <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                                  <span class="badge" style="border-color:${cat.color};color:${cat.color};font-size:0.7rem;">${cat.icon} ${esc(cat.name)}</span>
                                  <strong>${esc(s.subjectName || "Estudo Geral")}</strong>
                                  <span class="badge badge-in_progress" style="font-size:0.7rem;">${modeBadge}</span>
                                </div>
                                <div class="small muted" style="margin-top:3px;">
                                  ${dtStr ? `${dtStr} · ` : ""}${s.notes ? esc(s.notes) : "Sem anotação"}
                                </div>
                              </div>
                              <div style="display:flex;align-items:center;gap:6px;">
                                <span class="mono" style="font-weight:700;color:var(--primary);">${formatMinutesHuman(s.durationMinutes)}</span>
                                <button type="button" class="btn btn-sm" data-edit-session="${s.id}" title="Ajustar duração ou anotação">✏️</button>
                                <button type="button" class="btn btn-sm" data-del-session="${s.id}" title="Excluir registro">✕</button>
                              </div>
                            </div>
                            ${
                              isEditing
                                ? `<form class="session-edit-form" data-save-session-id="${s.id}">
                                    <div class="form-row-2">
                                      <div class="field">
                                        <label>Ajustar duração (min)</label>
                                        <input type="number" name="durationMinutes" min="1" max="720" class="input" value="${s.durationMinutes}" required />
                                      </div>
                                      <div class="field">
                                        <label>Categoria</label>
                                        <select name="categoryId" class="select">${categoryOptionsHtml(s.categoryId || "cat_estudo")}</select>
                                      </div>
                                    </div>
                                    <div class="field" style="margin-top:6px;">
                                      <label>Anotação</label>
                                      <input type="text" name="notes" class="input" value="${escAttr(s.notes || "")}" />
                                    </div>
                                    <div style="display:flex;justify-content:flex-end;gap:6px;margin-top:8px;">
                                      <button type="button" class="btn btn-sm" data-cancel-edit-session="1">Cancelar</button>
                                      <button type="submit" class="btn btn-sm btn-primary">Salvar Ajuste</button>
                                    </div>
                                  </form>`
                                : ""
                            }
                          </div>
                        `;
                      })
                      .join("")}
                  </div>`
                : `<p class="small muted" style="margin:0;">Nenhuma atividade registrada ainda. Inicie o cronômetro ou adicione um registro manual acima.</p>`
            }
          </section>
        </div>
      </div>
    `
        : activeTab === "goals"
        ? `
      <div class="focus-two-col">
        <section class="card">
          <h3 class="card-title"><span>🎯 Nova Meta ou Limite de Tempo</span></h3>
          <p class="small muted" style="margin-top:0;">Defina metas mínimas (ex.: <em>pelo menos 6h/semana em Eletromagnetismo</em>) ou limites máximos (ex.: <em>no máximo 5h/semana em Lazer</em>). O progresso atualiza automaticamente!</p>
          <form id="goal-form" class="form-grid">
            <div class="field">
              <label for="goal-title">Título da meta</label>
              <input id="goal-title" type="text" class="input" required placeholder="Ex: Estudar Física Quântica pelo menos 6h/semana" />
            </div>
            <div class="form-row-2">
              <div class="field">
                <label for="goal-rule">Tipo de regra</label>
                <select id="goal-rule" class="select">
                  <option value="min">✅ Pelo menos (mínimo ≥)</option>
                  <option value="max">🛑 No máximo (limite ≤)</option>
                </select>
              </div>
              <div class="field">
                <label for="goal-period">Período</label>
                <select id="goal-period" class="select">
                  <option value="weekly">Semanal (últimos 7 dias)</option>
                  <option value="daily">Diário (hoje)</option>
                </select>
              </div>
            </div>
            <div class="form-row-2">
              <div class="field">
                <label for="goal-target-type">Aplicar sobre</label>
                <select id="goal-target-type" class="select">
                  <option value="category">Uma categoria</option>
                  <option value="subject">Uma disciplina</option>
                  <option value="all">Todas as atividades</option>
                </select>
              </div>
              <div class="field">
                <label for="goal-hours">Meta (horas)</label>
                <input id="goal-hours" type="number" step="0.5" min="0.5" max="100" value="6" required class="input" />
              </div>
            </div>
            <div class="field" id="goal-cat-wrap">
              <label for="goal-cat-key">Categoria alvo</label>
              <select id="goal-cat-key" class="select">${categoryOptionsHtml("cat_estudo")}</select>
            </div>
            <div class="field hidden" id="goal-subj-wrap">
              <label for="goal-subj-key">Disciplina alvo</label>
              <select id="goal-subj-key" class="select">${subjectOptionsHtml(state.subjectId)}</select>
            </div>
            <div style="display:flex;justify-content:flex-end;">
              <button type="submit" class="btn btn-primary btn-sm">+ Adicionar Meta</button>
            </div>
          </form>
        </section>

        <section class="card">
          <h3 class="card-title"><span>📈 Metas &amp; Limites Ativos (${goalsEvaluated.length})</span></h3>
          ${
            goalsEvaluated.length
              ? `<div style="display:flex;flex-direction:column;gap:12px;">
                  ${goalsEvaluated
                    .map(({ goal, eval: ev }) => {
                      const targetLabel =
                        goal.targetType === "category"
                          ? catMap.get(goal.targetKey)?.name || "Categoria"
                          : goal.targetType === "subject"
                          ? subjById.get(goal.targetKey)?.name || "Disciplina"
                          : "Todas as atividades";
                      const barColor = ev.exceeded ? "var(--danger)" : ev.met ? "var(--completed)" : "var(--primary)";
                      const statusBadge = ev.exceeded
                        ? `<span class="badge badge-locked">⚠️ Limite excedido</span>`
                        : ev.met
                        ? `<span class="badge badge-completed">${ev.isMax ? "✅ Dentro do limite" : "✅ Meta atingida"}</span>`
                        : `<span class="badge badge-in_progress">⏳ ${ev.pct}%</span>`;
                      return `
                        <div class="goal-card">
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
                            <div>
                              <strong>${esc(goal.title)}</strong>
                              <div class="small muted">${ev.isMax ? "No máximo" : "Pelo menos"} ${formatMinutesHuman(ev.targetMin)} / ${goal.period === "daily" ? "dia" : "semana"} · ${esc(targetLabel)}</div>
                            </div>
                            <div style="display:flex;align-items:center;gap:6px;">
                              ${statusBadge}
                              <button type="button" class="btn btn-sm" data-del-goal="${escAttr(goal.id)}" title="Remover meta">✕</button>
                            </div>
                          </div>
                          <div class="bar-track" style="margin-top:8px;">
                            <div class="bar-fill" style="width:${ev.pct}%;background:${barColor};"></div>
                          </div>
                          <div class="small muted mono" style="margin-top:4px;display:flex;justify-content:space-between;">
                            <span>Atual: ${formatMinutesHuman(ev.actualMin)}</span>
                            <span>Alvo: ${formatMinutesHuman(ev.targetMin)}</span>
                          </div>
                        </div>
                      `;
                    })
                    .join("")}
                </div>`
              : `<p class="small muted" style="margin:0;">Nenhuma meta cadastrada ainda. Crie sua primeira meta ou limite semanal ao lado!</p>`
          }
        </section>
      </div>
    `
        : activeTab === "tasks"
        ? `
      <div class="focus-two-col">
        <section class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
            <h3 class="card-title" style="margin:0;"><span>✅ Nova Tarefa / Entrega</span></h3>
            <button type="button" class="btn btn-sm" id="btn-enable-notifs">🔔 Lembretes</button>
          </div>
          <p class="small muted" style="margin-top:0;">Compare o <strong>tempo estimado</strong> com o <strong>tempo real cronometrado</strong> e configure recorrência para tarefas rotineiras.</p>
          <form id="task-form" class="form-grid">
            <div class="field">
              <label for="task-title">Descrição da tarefa</label>
              <input id="task-title" type="text" class="input" required placeholder="Ex: Resolver Lista 4 de Mecânica Clássica" />
            </div>
            <div class="form-row-2">
              <div class="field">
                <label for="task-cat">Categoria</label>
                <select id="task-cat" class="select">${categoryOptionsHtml("cat_listas")}</select>
              </div>
              <div class="field">
                <label for="task-subj">Disciplina (opcional)</label>
                <select id="task-subj" class="select">${subjectOptionsHtml(state.subjectId)}</select>
              </div>
            </div>
            <div class="form-row-2">
              <div class="field">
                <label for="task-date">Data</label>
                <input id="task-date" type="date" class="input" value="${todayStr}" />
              </div>
              <div class="field">
                <label for="task-time">Horário</label>
                <input id="task-time" type="time" class="input" value="19:00" />
              </div>
            </div>
            <div class="form-row-2">
              <div class="field">
                <label for="task-rec">Recorrência</label>
                <select id="task-rec" class="select">
                  <option value="none">Única</option>
                  <option value="daily">Diária</option>
                  <option value="weekdays">Dias úteis (Seg–Sex)</option>
                  <option value="weekly">Semanal</option>
                  <option value="monthly">Mensal</option>
                </select>
              </div>
              <div class="field">
                <label for="task-est">Tempo estimado (min)</label>
                <input id="task-est" type="number" min="5" max="720" value="60" required class="input" />
              </div>
            </div>
            <div style="display:flex;justify-content:flex-end;">
              <button type="submit" class="btn btn-primary btn-sm">+ Criar Tarefa</button>
            </div>
          </form>
        </section>

        <section class="card">
          <h3 class="card-title"><span>📋 Minhas Tarefas (${tracker.tasks.length})</span></h3>
          ${
            tracker.tasks.length
              ? `<div style="display:flex;flex-direction:column;gap:10px;">
                  ${tracker.tasks
                    .map((t) => {
                      const actualMin = stats.byTask.get(t.id) || 0;
                      const estMin = Math.max(1, Number(t.estimatedMinutes) || 60);
                      const ratioPct = Math.min(100, Math.round((actualMin / estMin) * 100));
                      const overEst = actualMin > estMin;
                      const cat = catMap.get(t.categoryId || "cat_estudo") || DEFAULT_CATEGORIES[0];
                      return `
                        <div class="task-item ${t.completed ? "is-done" : ""}">
                          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;flex-wrap:wrap;">
                            <label style="display:flex;align-items:flex-start;gap:8px;cursor:pointer;flex:1;min-width:180px;">
                              <input type="checkbox" data-toggle-task="${escAttr(t.id)}" ${t.completed ? "checked" : ""} style="margin-top:4px;" />
                              <div>
                                <strong style="${t.completed ? "text-decoration:line-through;opacity:0.65;" : ""}">${esc(t.title)}</strong>
                                <div class="small muted" style="margin-top:2px;">
                                  ${cat.icon} ${esc(cat.name)} · ${RECURRENCE_LABELS[t.recurrence || "none"]} ${t.dueDate ? `· ${esc(t.dueDate)}` : ""} ${t.dueTime ? `às ${esc(t.dueTime)}` : ""}
                                </div>
                              </div>
                            </label>
                            <div style="display:flex;gap:6px;align-items:center;">
                              ${!t.completed ? `<button type="button" class="btn btn-sm btn-primary" data-focus-task="${escAttr(t.id)}" title="Iniciar cronômetro nesta tarefa">▶ Focar</button>` : ""}
                              <button type="button" class="btn btn-sm" data-del-task="${escAttr(t.id)}" title="Excluir tarefa">✕</button>
                            </div>
                          </div>
                          <div style="margin-top:8px;">
                            <div class="small muted mono" style="display:flex;justify-content:space-between;">
                              <span>Realizado: ${formatMinutesHuman(actualMin)}</span>
                              <span style="${overEst ? "color:var(--available);" : ""}">Estimado: ${formatMinutesHuman(estMin)} ${overEst ? "(acima do estimado)" : ""}</span>
                            </div>
                            <div class="bar-track" style="margin-top:4px;">
                              <div class="bar-fill" style="width:${ratioPct}%;background:${overEst ? "var(--available)" : "var(--primary)"};"></div>
                            </div>
                          </div>
                        </div>
                      `;
                    })
                    .join("")}
                </div>`
              : `<p class="small muted" style="margin:0;">Nenhuma tarefa criada ainda. Adicione listas, provas ou entregas ao lado para acompanhar Estimado × Realizado.</p>`
          }
        </section>
      </div>
    `
        : `
      <!-- Sub-aba 4: Relatórios & Tendências -->
      <div style="display:flex;flex-direction:column;gap:16px;">
        <section class="card" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;">
          <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
            ${[
              ["today", "Hoje"],
              ["week", "Semana (7d)"],
              ["month", "Mês (30d)"],
              ["year", "Ano (365d)"],
              ["custom", "Personalizado"],
            ]
              .map(([k, lbl]) => `<button type="button" class="chip ${reportRange === k ? "active" : ""}" data-report-range="${k}">${lbl}</button>`)
              .join("")}
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
            <button type="button" class="chip ${reportGroupBy === "category" ? "active" : ""}" data-report-group="category">Por Categoria</button>
            <button type="button" class="chip ${reportGroupBy === "subject" ? "active" : ""}" data-report-group="subject">Por Disciplina</button>
            <button type="button" class="btn btn-sm btn-primary" id="btn-export-report-csv">⬇️ Exportar CSV</button>
          </div>
          ${
            reportRange === "custom"
              ? `<div style="width:100%;display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding-top:8px;border-top:1px solid var(--border);">
                  <label class="small muted">De: <input type="date" id="rep-from" class="input" value="${escAttr(customFrom)}" style="width:auto;display:inline-block;" /></label>
                  <label class="small muted">Até: <input type="date" id="rep-to" class="input" value="${escAttr(customTo)}" style="width:auto;display:inline-block;" /></label>
                </div>`
              : ""
          }
        </section>

        <div class="report-grid">
          <section class="card">
            <h3 class="card-title"><span>🥧 Para onde foi o seu tempo (${reportGroupBy === "category" ? "Categorias" : "Disciplinas"})</span></h3>
            ${buildDonutSvg(reportItems, reportTotalMin)}
          </section>

          <section class="card">
            <h3 class="card-title"><span>📈 Tendência (${reportRange === "month" || reportRange === "year" ? "Últimas 8 Semanas" : "Últimos 7 Dias"})</span></h3>
            ${buildTrendBarsHtml(studySessions, reportRange)}
            <div class="small muted" style="margin-top:10px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
              <span>Sessões no filtro: <strong>${filteredReportSessions.length}</strong></span>
              <span>Total no período: <strong>${formatMinutesHuman(reportTotalMin)}</strong></span>
            </div>
          </section>
        </div>
      </div>
    `
    }
  `;

  // Sub-tab navigation
  container.querySelectorAll("[data-focus-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.focusTab = btn.dataset.focusTab;
      rerender();
    });
  });

  // Mode switcher (Stopwatch vs Pomodoro)
  container.querySelectorAll("[data-timer-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pomodoroEngine.setTimerMode(btn.dataset.timerMode);
      rerender();
    });
  });

  // Timer controls
  container.querySelector("#pomo-toggle-btn")?.addEventListener("click", () => {
    pomodoroEngine.toggle();
    updateLiveTimerDom(container);
  });
  container.querySelector("#pomo-reset-btn")?.addEventListener("click", () => {
    pomodoroEngine.reset();
    rerender();
  });
  container.querySelector("#pomo-skip-btn")?.addEventListener("click", () => {
    pomodoroEngine.skipPhase();
    rerender();
  });
  container.querySelector("#pomo-sound-btn")?.addEventListener("click", () => {
    pomodoroEngine.updateConfig({ soundEnabled: !state.cfg.soundEnabled, preset: state.cfg.preset });
    rerender();
  });
  container.querySelector("#pomo-partial-btn")?.addEventListener("click", () => {
    const payload = pomodoroEngine.recordCurrentPartial(0);
    if (onAddStudySession) onAddStudySession(payload);
  });
  container.querySelector("#pomo-save-minus15")?.addEventListener("click", () => {
    const payload = pomodoroEngine.recordCurrentPartial(15);
    if (onAddStudySession) onAddStudySession(payload);
  });

  container.querySelectorAll("[data-pomo-phase]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pomodoroEngine.setPhase(btn.dataset.pomoPhase);
      rerender();
    });
  });
  container.querySelectorAll("[data-pomo-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pomodoroEngine.setPreset(btn.dataset.pomoPreset);
      rerender();
    });
  });

  // Category selector & inline creator
  container.querySelector("#pomo-category")?.addEventListener("change", (e) => {
    pomodoroEngine.setCategory(e.target.value);
  });
  container.querySelector("#btn-toggle-new-cat")?.addEventListener("click", () => {
    container.querySelector("#new-cat-box")?.classList.toggle("hidden");
  });
  container.querySelector("#btn-cancel-new-cat")?.addEventListener("click", () => {
    container.querySelector("#new-cat-box")?.classList.add("hidden");
  });
  container.querySelector("#btn-save-new-cat")?.addEventListener("click", () => {
    const name = container.querySelector("#new-cat-name")?.value.trim();
    if (!name) return;
    const icon = container.querySelector("#new-cat-icon")?.value.trim() || "🏷️";
    const color = container.querySelector("#new-cat-color")?.value || "#38bdf8";
    const newCat = { id: `cat_${Date.now()}`, name, icon, color };
    const next = { ...tracker, categories: [...tracker.categories, newCat] };
    pomodoroEngine.setCategory(newCat.id);
    if (onSaveFocusTracker) onSaveFocusTracker(next);
  });

  // Subject, Task & Note bindings
  container.querySelector("#pomo-subject")?.addEventListener("change", (e) => {
    const id = e.target.value;
    const subj = subjById.get(id);
    pomodoroEngine.setSubject(id, subj ? subj.name : "Estudo Geral", subj ? subj.code : "");
  });
  container.querySelector("#pomo-task")?.addEventListener("change", (e) => {
    pomodoroEngine.setTask(e.target.value);
  });
  container.querySelector("#pomo-note")?.addEventListener("input", (e) => {
    pomodoroEngine.setNote(e.target.value);
  });

  // Pomodoro custom durations
  ["#cfg-focus", "#cfg-short", "#cfg-long", "#cfg-cycles"].forEach((sel) => {
    container.querySelector(sel)?.addEventListener("change", () => {
      pomodoroEngine.updateConfig({
        preset: "custom",
        focusMin: Math.max(1, Math.min(180, Number(container.querySelector("#cfg-focus").value) || 25)),
        shortMin: Math.max(1, Math.min(60, Number(container.querySelector("#cfg-short").value) || 5)),
        longMin: Math.max(1, Math.min(90, Number(container.querySelector("#cfg-long").value) || 15)),
        cyclesBeforeLong: Math.max(2, Math.min(8, Number(container.querySelector("#cfg-cycles").value) || 4)),
      });
      rerender();
    });
  });

  // Manual / Retroactive session form
  container.querySelector("#pomo-manual-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const sid = container.querySelector("#man-subject").value;
    const cid = container.querySelector("#man-category").value;
    const subj = subjById.get(sid);
    const mins = Math.max(1, Math.min(720, Number(container.querySelector("#man-minutes").value) || 30));
    const dateVal = container.querySelector("#man-date").value || todayStr;
    const notes = container.querySelector("#man-notes").value.trim();
    const endDate = new Date(`${dateVal}T${new Date().toTimeString().slice(0, 8)}`);
    const endMs = Number.isNaN(endDate.getTime()) ? Date.now() : endDate.getTime();
    if (onAddStudySession) {
      onAddStudySession({
        subjectId: sid || null,
        subjectName: subj ? subj.name : "Estudo Geral",
        subjectCode: subj ? subj.code : "",
        categoryId: cid || "cat_estudo",
        taskId: "",
        durationMinutes: mins,
        mode: "manual",
        cycles: 1,
        notes,
        startedAt: new Date(endMs - mins * 60000).toISOString(),
        endedAt: new Date(endMs).toISOString(),
      });
    }
  });

  // Session edit & delete
  container.querySelectorAll("[data-edit-session]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.editingSessionId = String(ui.editingSessionId) === btn.dataset.editSession ? null : btn.dataset.editSession;
      rerender();
    });
  });
  container.querySelectorAll("[data-cancel-edit-session]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.editingSessionId = null;
      rerender();
    });
  });
  container.querySelectorAll(".session-edit-form").forEach((form) => {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const id = form.dataset.saveSessionId;
      const fd = new FormData(form);
      const durationMinutes = Math.max(1, Math.min(720, Number(fd.get("durationMinutes")) || 25));
      const categoryId = String(fd.get("categoryId") || "cat_estudo");
      const notes = String(fd.get("notes") || "").trim();
      ui.editingSessionId = null;
      if (onUpdateStudySession) onUpdateStudySession(id, { durationMinutes, categoryId, notes });
    });
  });
  container.querySelectorAll("[data-del-session]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (onDeleteStudySession) onDeleteStudySession(btn.dataset.delSession);
    });
  });
  container.querySelector("#pomo-clear-all-btn")?.addEventListener("click", () => {
    if (onClearStudySessions) onClearStudySessions();
  });

  // Goals tab handlers
  const goalTypeSel = container.querySelector("#goal-target-type");
  if (goalTypeSel) {
    goalTypeSel.addEventListener("change", () => {
      const v = goalTypeSel.value;
      container.querySelector("#goal-cat-wrap")?.classList.toggle("hidden", v !== "category");
      container.querySelector("#goal-subj-wrap")?.classList.toggle("hidden", v !== "subject");
    });
  }
  container.querySelector("#goal-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const title = container.querySelector("#goal-title").value.trim();
    if (!title) return;
    const rule = container.querySelector("#goal-rule").value;
    const period = container.querySelector("#goal-period").value;
    const targetType = container.querySelector("#goal-target-type").value;
    const targetMinutes = Math.max(15, Math.round((Number(container.querySelector("#goal-hours").value) || 1) * 60));
    const targetKey =
      targetType === "category"
        ? container.querySelector("#goal-cat-key").value
        : targetType === "subject"
        ? container.querySelector("#goal-subj-key").value
        : "all";
    const newGoal = { id: `goal_${Date.now()}`, title, rule, period, targetType, targetKey, targetMinutes, active: true };
    if (onSaveFocusTracker) onSaveFocusTracker({ ...tracker, goals: [newGoal, ...tracker.goals] });
  });
  container.querySelectorAll("[data-del-goal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const gid = btn.dataset.delGoal;
      if (onSaveFocusTracker) onSaveFocusTracker({ ...tracker, goals: tracker.goals.filter((g) => g.id !== gid) });
    });
  });

  // Tasks tab handlers
  container.querySelector("#btn-enable-notifs")?.addEventListener("click", async () => {
    if (typeof Notification === "undefined") return;
    const perm = await Notification.requestPermission().catch(() => "denied");
    if (perm === "granted") {
      sendLocalNotification("Lembretes ativados!", "Você receberá alertas de foco e tarefas no EngFísica Brasil.");
    }
  });
  container.querySelector("#task-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const title = container.querySelector("#task-title").value.trim();
    if (!title) return;
    const newTask = {
      id: `task_${Date.now()}`,
      title,
      categoryId: container.querySelector("#task-cat").value || "cat_listas",
      subjectId: container.querySelector("#task-subj").value || "",
      dueDate: container.querySelector("#task-date").value || "",
      dueTime: container.querySelector("#task-time").value || "",
      recurrence: container.querySelector("#task-rec").value || "none",
      estimatedMinutes: Math.max(5, Math.min(720, Number(container.querySelector("#task-est").value) || 60)),
      completed: false,
    };
    if (onSaveFocusTracker) onSaveFocusTracker({ ...tracker, tasks: [newTask, ...tracker.tasks] });
  });
  container.querySelectorAll("[data-toggle-task]").forEach((chk) => {
    chk.addEventListener("change", () => {
      const tid = chk.dataset.toggleTask;
      const nextTasks = tracker.tasks.map((t) => (t.id === tid ? { ...t, completed: chk.checked } : t));
      if (onSaveFocusTracker) onSaveFocusTracker({ ...tracker, tasks: nextTasks });
    });
  });
  container.querySelectorAll("[data-focus-task]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const t = tracker.tasks.find((x) => x.id === btn.dataset.focusTask);
      if (!t) return;
      pomodoroEngine.startForTask(t, curriculum.subjects);
      ui.focusTab = "timer";
      rerender();
    });
  });
  container.querySelectorAll("[data-del-task]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tid = btn.dataset.delTask;
      if (onSaveFocusTracker) onSaveFocusTracker({ ...tracker, tasks: tracker.tasks.filter((t) => t.id !== tid) });
    });
  });

  // Reports tab handlers
  container.querySelectorAll("[data-report-range]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.focusReportRange = btn.dataset.reportRange;
      rerender();
    });
  });
  container.querySelectorAll("[data-report-group]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.focusReportGroupBy = btn.dataset.reportGroup;
      rerender();
    });
  });
  container.querySelector("#rep-from")?.addEventListener("change", (e) => {
    ui.focusReportFrom = e.target.value;
    rerender();
  });
  container.querySelector("#rep-to")?.addEventListener("change", (e) => {
    ui.focusReportTo = e.target.value;
    rerender();
  });
  container.querySelector("#btn-export-report-csv")?.addEventListener("click", () => {
    downloadReportCsv(filteredReportSessions, catMap);
  });

  return () => updateLiveTimerDom(container);
}
