/**
 * Pure curriculum graph engine: merges templates, university subjects,
 * user progress, custom subjects, and computes statuses, DAG chains,
 * critical path, and dashboard analytics.
 */

export const STATUS_LABELS = {
  completed: "Concluída",
  in_progress: "Cursando",
  available: "Disponível",
  locked: "Bloqueada",
};

export function buildEnrichedCurriculum(university, catalog, userState) {
  const templates = catalog.templates || {};
  const axes = catalog.axes || {};
  const progressMap = userState?.progress || {};
  const customSubjects = userState?.customSubjects || [];

  function enrichItem(raw, extra = {}) {
    const tpl = templates[raw.templateId] || templates.optativa_av || {};
    const axisKey = raw.axis || tpl.axis || "materiais_optica";
    const axisInfo = axes[axisKey] || { label: "Formação Geral", color: "#38bdf8" };
    const prog = progressMap[raw.id] || {
      status: "pending",
      grade: null,
      checkedTopics: [],
      notes: "",
    };

    return {
      ...raw,
      ...extra,
      axis: axisKey,
      axisLabel: axisInfo.label,
      axisColor: axisInfo.color,
      difficulty: tpl.difficulty || 3,
      recommendedStudyHoursPerWeek: tpl.recommendedStudyHoursPerWeek || Math.max(2, Math.round((raw.hours || 60) / 15)),
      summary: raw.customSummary || tpl.summary || "Disciplina integrante da matriz curricular de Engenharia Física.",
      topics: tpl.topics || ["Fundamentos conceituais", "Aplicações em Engenharia Física", "Projeto / Seminário"],
      books: tpl.books || { basic: [], complementary: [] },
      studyPlan: tpl.studyPlan || {
        distribution: { theoryPct: 40, exercisesPct: 40, labProjectPct: 20 },
        phases: [],
        tips: [],
        idealSessionMinutes: 90,
      },
      rawStatus: prog.status || "pending",
      grade: prog.grade,
      checkedTopics: prog.checkedTopics || [],
      notes: prog.notes || "",
      prereqs: (raw.prereqs || []).filter(Boolean),
      coreqs: (raw.coreqs || []).filter(Boolean),
      dependents: [],
    };
  }

  const rawSubjects = [...(university?.subjects || []), ...customSubjects];
  const byId = new Map();
  for (const raw of rawSubjects) {
    byId.set(raw.id, enrichItem(raw));
  }

  const electivesById = new Map();
  const electiveGroups = (university?.electiveGroups || []).map((grp) => {
    const enrichedElectives = (grp.subjects || []).map((el) => {
      const enriched = enrichItem(el, { isElective: true, groupTitle: grp.title });
      electivesById.set(el.id, enriched);
      return enriched;
    });
    return { ...grp, subjects: enrichedElectives };
  });

  const allById = new Map([...byId, ...electivesById]);

  // Link dependents across mandatory and elective items
  for (const subj of allById.values()) {
    for (const pid of subj.prereqs) {
      const parent = allById.get(pid);
      if (parent) parent.dependents.push(subj.id);
    }
  }

  // Compute effective status (completed, in_progress, available, locked)
  for (const subj of allById.values()) {
    const missingPrereqs = subj.prereqs.filter((pid) => {
      const p = allById.get(pid);
      return p && p.rawStatus !== "completed";
    });
    subj.missingPrereqs = missingPrereqs;

    if (subj.rawStatus === "completed") {
      subj.effectiveStatus = "completed";
    } else if (subj.rawStatus === "in_progress") {
      subj.effectiveStatus = "in_progress";
    } else if (missingPrereqs.length === 0) {
      subj.effectiveStatus = "available";
    } else {
      subj.effectiveStatus = "locked";
    }
  }

  const subjects = Array.from(byId.values()).sort(
    (a, b) => a.period - b.period || a.code.localeCompare(b.code)
  );

  return { subjects, byId, electivesById, allById, electiveGroups, axes };
}

export function getUpstreamChain(subjectId, byId) {
  const visited = new Set();
  const stack = [...(byId.get(subjectId)?.prereqs || [])];
  while (stack.length) {
    const id = stack.pop();
    if (visited.has(id) || !byId.has(id)) continue;
    visited.add(id);
    for (const p of byId.get(id).prereqs) stack.push(p);
  }
  return visited;
}

export function getDownstreamChain(subjectId, byId) {
  const visited = new Set();
  const stack = [...(byId.get(subjectId)?.dependents || [])];
  while (stack.length) {
    const id = stack.pop();
    if (visited.has(id) || !byId.has(id)) continue;
    visited.add(id);
    for (const d of byId.get(id).dependents) stack.push(d);
  }
  return visited;
}

export function computeCriticalPath(subjects, byId) {
  // Longest chain in the prerequisite DAG
  const memo = new Map();
  const nextNode = new Map();

  function dfs(id) {
    if (memo.has(id)) return memo.get(id);
    const node = byId.get(id);
    if (!node || node.dependents.length === 0) {
      memo.set(id, 1);
      return 1;
    }
    let best = 0;
    let bestNext = null;
    for (const depId of node.dependents) {
      const len = dfs(depId);
      if (len > best) {
        best = len;
        bestNext = depId;
      }
    }
    memo.set(id, 1 + best);
    if (bestNext) nextNode.set(id, bestNext);
    return 1 + best;
  }

  let startId = null;
  let maxLen = 0;
  for (const s of subjects) {
    const len = dfs(s.id);
    if (len > maxLen) {
      maxLen = len;
      startId = s.id;
    }
  }

  const nodeIds = new Set();
  const edgePairs = new Set();
  let cur = startId;
  while (cur) {
    nodeIds.add(cur);
    const nxt = nextNode.get(cur);
    if (nxt) edgePairs.add(`${cur}->${nxt}`);
    cur = nxt;
  }
  return { nodeIds, edgePairs, length: maxLen };
}

export function computeMetrics(subjects, axes) {
  let totalHours = 0;
  let completedHours = 0;
  let inProgressHours = 0;
  let totalCredits = 0;
  let completedCredits = 0;

  const counts = { completed: 0, in_progress: 0, available: 0, locked: 0 };
  const graded = [];

  const byPeriod = Array.from({ length: 10 }, (_, idx) => ({
    period: idx + 1,
    total: 0,
    completed: 0,
    in_progress: 0,
    available: 0,
    locked: 0,
  }));

  const byAxis = {};
  for (const [k, info] of Object.entries(axes || {})) {
    byAxis[k] = { key: k, label: info.label, color: info.color, total: 0, completed: 0, in_progress: 0 };
  }

  for (const s of subjects) {
    const hrs = s.hours || 60;
    const creds = s.credits || 4;
    totalHours += hrs;
    totalCredits += creds;
    counts[s.effectiveStatus]++;

    if (s.effectiveStatus === "completed") {
      completedHours += hrs;
      completedCredits += creds;
      if (typeof s.grade === "number" && !Number.isNaN(s.grade)) graded.push(s.grade);
    } else if (s.effectiveStatus === "in_progress") {
      inProgressHours += hrs;
    }

    const pIdx = Math.max(0, Math.min(9, (s.period || 1) - 1));
    byPeriod[pIdx].total++;
    byPeriod[pIdx][s.effectiveStatus]++;

    if (!byAxis[s.axis]) {
      byAxis[s.axis] = { key: s.axis, label: s.axisLabel, color: s.axisColor, total: 0, completed: 0, in_progress: 0 };
    }
    byAxis[s.axis].total++;
    if (s.effectiveStatus === "completed") byAxis[s.axis].completed++;
    if (s.effectiveStatus === "in_progress") byAxis[s.axis].in_progress++;
  }

  const pct = totalHours > 0 ? Math.round((completedHours / totalHours) * 100) : 0;
  const avgGrade = graded.length ? (graded.reduce((a, b) => a + b, 0) / graded.length).toFixed(1) : "—";
  const remainingSubjects = subjects.length - counts.completed;
  const estSemestersLeft = Math.max(0, Math.ceil((remainingSubjects - counts.in_progress) / 5.5) + (counts.in_progress > 0 ? 1 : 0));

  return {
    totalSubjects: subjects.length,
    totalHours,
    completedHours,
    inProgressHours,
    remainingHours: Math.max(0, totalHours - completedHours),
    totalCredits,
    completedCredits,
    pct,
    avgGrade,
    counts,
    estSemestersLeft,
    byPeriod,
    byAxis: Object.values(byAxis).filter((a) => a.total > 0),
  };
}
