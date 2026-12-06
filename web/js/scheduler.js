/**
 * Smart conflict-free study schedule generator.
 * Analyzes existing weekly classes & study blocks to recommend optimal study slots.
 */

export const DAYS_PT = {
  1: "Segunda",
  2: "Terça",
  3: "Quarta",
  4: "Quinta",
  5: "Sexta",
  6: "Sábado",
};

export const DAYS_SHORT = {
  1: "Seg",
  2: "Ter",
  3: "Qua",
  4: "Qui",
  5: "Sex",
  6: "Sáb",
};

const WINDOW_RANGES = {
  manha: [8 * 60, 12 * 60],
  tarde: [14 * 60, 18 * 60],
  noite: [19 * 60, 22 * 60],
  sabado: [9 * 60, 17 * 60],
};

export function toMinutes(hhmm) {
  const [h, m] = (hhmm || "08:00").split(":").map(Number);
  return h * 60 + (m || 0);
}

export function fromMinutes(mins) {
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

export function hasConflict(schedule, dayOfWeek, startMin, endMin, ignoreId = null) {
  return schedule.some((ev) => {
    if (ignoreId !== null && ev.id === ignoreId) return false;
    if (Number(ev.dayOfWeek) !== Number(dayOfWeek)) return false;
    const s = toMinutes(ev.startTime);
    const e = toMinutes(ev.endTime);
    return startMin < e && endMin > s;
  });
}

function getAllowedRangesForDay(dayOfWeek, preferredSlots) {
  const prefs = preferredSlots && preferredSlots.length ? preferredSlots : ["manha", "tarde", "noite"];
  if (dayOfWeek === 6) {
    return prefs.includes("sabado") ? [WINDOW_RANGES.sabado] : [[9 * 60, 13 * 60]];
  }
  const ranges = [];
  if (prefs.includes("manha")) ranges.push(WINDOW_RANGES.manha);
  if (prefs.includes("tarde")) ranges.push(WINDOW_RANGES.tarde);
  if (prefs.includes("noite")) ranges.push(WINDOW_RANGES.noite);
  if (!ranges.length) ranges.push(WINDOW_RANGES.tarde, WINDOW_RANGES.noite);
  return ranges;
}

export function suggestStudySlotsForSubject(subject, existingSchedule, preferredSlots = ["tarde", "noite", "sabado"]) {
  const targetHours = subject.recommendedStudyHoursPerWeek || 4;
  const sessionMin = subject.studyPlan?.idealSessionMinutes || 90;
  const sessionsNeeded = Math.max(2, Math.min(4, Math.ceil((targetHours * 60) / sessionMin)));

  // Days when this subject has classes (for +1 day spaced repetition bonus)
  const classDays = new Set(
    existingSchedule
      .filter((ev) => ev.subjectId === subject.id && ev.kind === "class")
      .map((ev) => Number(ev.dayOfWeek))
  );

  // Count how busy each day already is
  const dayBusyMins = {};
  for (let d = 1; d <= 6; d++) {
    dayBusyMins[d] = existingSchedule
      .filter((ev) => Number(ev.dayOfWeek) === d)
      .reduce((acc, ev) => acc + Math.max(0, toMinutes(ev.endTime) - toMinutes(ev.startTime)), 0);
  }

  const candidates = [];
  for (let day = 1; day <= 6; day++) {
    const ranges = getAllowedRangesForDay(day, preferredSlots);
    for (const [rStart, rEnd] of ranges) {
      for (let start = rStart; start + sessionMin <= rEnd; start += 30) {
        const end = start + sessionMin;
        if (hasConflict(existingSchedule, day, start, end)) continue;

        let score = 100;
        let reason = "Horário livre alinhado às suas preferências";

        // Spaced repetition: day immediately after a lecture
        const prevDay = day === 1 ? 6 : day - 1;
        if (classDays.has(prevDay)) {
          score += 25;
          reason = "Revisão espaçada (24h após a aula teórica)";
        } else if (classDays.has(day)) {
          score += 10;
          reason = "Consolidação no mesmo dia da aula";
        }

        // Prefer less loaded days
        score -= Math.round(dayBusyMins[day] / 30);

        // Prefer avoiding late Friday night or late Saturday
        if (day === 5 && start >= 19 * 60) score -= 18;
        if (day === 6 && start >= 14 * 60) score -= 12;

        candidates.push({
          dayOfWeek: day,
          startMin: start,
          endMin: end,
          startTime: fromMinutes(start),
          endTime: fromMinutes(end),
          score,
          reason,
        });
      }
    }
  }

  candidates.sort((a, b) => b.score - a.score);

  const chosen = [];
  const usedDays = new Set();
  for (const cand of candidates) {
    if (chosen.length >= sessionsNeeded) break;
    if (usedDays.has(cand.dayOfWeek)) continue;
    // Avoid overlapping with already chosen slots
    if (chosen.some((c) => c.dayOfWeek === cand.dayOfWeek && cand.startMin < c.endMin && cand.endMin > c.startMin)) {
      continue;
    }
    usedDays.add(cand.dayOfWeek);
    chosen.push(cand);
  }

  // Fallback if fewer than needed distinct days available
  if (chosen.length < sessionsNeeded) {
    for (const cand of candidates) {
      if (chosen.length >= sessionsNeeded) break;
      if (chosen.some((c) => c.dayOfWeek === cand.dayOfWeek && cand.startMin < c.endMin && cand.endMin > c.startMin)) {
        continue;
      }
      chosen.push(cand);
    }
  }

  return chosen.sort((a, b) => a.dayOfWeek - b.dayOfWeek || a.startMin - b.startMin);
}

export function suggestFullWeekStudyPlan(inProgressSubjects, existingSchedule, preferredSlots) {
  const virtualSchedule = [...existingSchedule];
  const suggestions = [];

  for (const subj of inProgressSubjects) {
    // Check how many study hours this subject already has scheduled
    const currentStudyMins = virtualSchedule
      .filter((ev) => ev.subjectId === subj.id && ev.kind === "study")
      .reduce((acc, ev) => acc + (toMinutes(ev.endTime) - toMinutes(ev.startTime)), 0);
    const targetMins = (subj.recommendedStudyHoursPerWeek || 4) * 60;
    if (currentStudyMins >= targetMins - 30) continue;

    const slots = suggestStudySlotsForSubject(subj, virtualSchedule, preferredSlots);
    const neededSessions = Math.max(1, Math.ceil((targetMins - currentStudyMins) / (subj.studyPlan?.idealSessionMinutes || 90)));
    for (const slot of slots.slice(0, neededSessions)) {
      const item = {
        subjectId: subj.id,
        title: `Estudo: ${subj.name}`,
        kind: "study",
        dayOfWeek: slot.dayOfWeek,
        startTime: slot.startTime,
        endTime: slot.endTime,
        location: "Plano Inteligente",
        professor: "",
        color: subj.axisColor || "#38bdf8",
        reason: slot.reason,
      };
      suggestions.push(item);
      virtualSchedule.push(item);
    }
  }

  return suggestions;
}

const CLASS_SLOTS = [
  ["08:00", "10:00"],
  ["10:00", "12:00"],
  ["14:00", "16:00"],
  ["16:00", "18:00"],
];

const DAY_PAIRS = [
  [1, 3],
  [2, 4],
  [3, 5],
  [1, 5],
  [2, 5],
];

export function generateClassScheduleForSubjects(subjects, existingSchedule = []) {
  const virtualSchedule = [...existingSchedule];
  const created = [];

  for (const subj of subjects) {
    const alreadyHasClass = virtualSchedule.some(
      (ev) => ev.subjectId === subj.id && ev.kind === "class"
    );
    if (alreadyHasClass) continue;

    const blocksNeeded = (subj.hours || 60) <= 45 ? 1 : 2;
    let placed = false;

    if (blocksNeeded === 2) {
      for (const [d1, d2] of DAY_PAIRS) {
        if (placed) break;
        for (const [startTime, endTime] of CLASS_SLOTS) {
          const sMin = toMinutes(startTime);
          const eMin = toMinutes(endTime);
          if (!hasConflict(virtualSchedule, d1, sMin, eMin) && !hasConflict(virtualSchedule, d2, sMin, eMin)) {
            for (const dayOfWeek of [d1, d2]) {
              const item = {
                subjectId: subj.id,
                title: subj.name,
                kind: "class",
                dayOfWeek,
                startTime,
                endTime,
                location: `Bloco ${subj.period}º P · Sala a definir`,
                professor: "",
                color: subj.axisColor || "#38bdf8",
              };
              created.push(item);
              virtualSchedule.push(item);
            }
            placed = true;
            break;
          }
        }
      }
    }

    if (!placed) {
      outer: for (let d = 1; d <= 5; d++) {
        for (const [startTime, endTime] of CLASS_SLOTS) {
          const sMin = toMinutes(startTime);
          const eMin = toMinutes(endTime);
          if (!hasConflict(virtualSchedule, d, sMin, eMin)) {
            const item = {
              subjectId: subj.id,
              title: subj.name,
              kind: "class",
              dayOfWeek: d,
              startTime,
              endTime,
              location: `Bloco ${subj.period}º P · Sala a definir`,
              professor: "",
              color: subj.axisColor || "#38bdf8",
            };
            created.push(item);
            virtualSchedule.push(item);
            break outer;
          }
        }
      }
    }
  }

  return created;
}
