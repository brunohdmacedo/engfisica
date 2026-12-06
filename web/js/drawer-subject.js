/**
 * Subject Detail Drawer / Sheet
 * Shows status controls, grade, personal notes, interactive prerequisites/unlocks,
 * and 4 tabs: Ementa & Tópicos, Livros & Referências, Cronograma de Estudo, Horários Sugeridos.
 */

import { buildGoogleCalendarEventUrl } from "./calendar.js";
import { STATUS_LABELS } from "./graph.js";
import { DAYS_PT, suggestStudySlotsForSubject } from "./scheduler.js";

export function renderSubjectDrawer(drawerEl, backdropEl, ctx) {
  const { subject, byId, university, schedule, user, activeTab = "ementa", onClose, onTabChange, onUpdateProgress, onOpenSubject, onAddStudySlot, onDeleteCustomSubject } = ctx;

  if (!subject) {
    drawerEl.classList.add("hidden");
    backdropEl.classList.add("hidden");
    drawerEl.innerHTML = "";
    return;
  }

  drawerEl.classList.remove("hidden");
  backdropEl.classList.remove("hidden");

  const prereqObjs = subject.prereqs.map((id) => byId.get(id)).filter(Boolean);
  const depObjs = subject.dependents.map((id) => byId.get(id)).filter(Boolean);
  const checkedSet = new Set(subject.checkedTopics || []);

  drawerEl.innerHTML = `
    <div class="drawer-header">
      <div style="min-width:0;">
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:6px;">
          <span class="subject-code">${esc(subject.code)}</span>
          <span class="badge badge-${subject.effectiveStatus}">${STATUS_LABELS[subject.effectiveStatus]}</span>
          <span class="badge" style="background:rgba(148,163,184,0.12);border-color:var(--border);">${subject.period}º Período · ${subject.hours}h · ${subject.credits} créd.</span>
        </div>
        <h2 style="margin:0;font-size:1.2rem;line-height:1.25;">${esc(subject.name)}</h2>
        <p class="small muted" style="margin:4px 0 0;">
          <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${subject.axisColor};margin-right:5px;"></span>
          ${esc(subject.axisLabel)} · Dificuldade ${"★".repeat(subject.difficulty)}${"☆".repeat(5 - subject.difficulty)}
        </p>
      </div>
      <button class="btn btn-icon" id="drawer-close-btn" aria-label="Fechar painel">✕</button>
    </div>

    <div class="drawer-body">
      <!-- Controles de Progresso -->
      <div class="card" style="padding:13px;margin-bottom:14px;">
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin-bottom:10px;">
          <span class="small" style="font-weight:600;">Sua situação nesta disciplina:</span>
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <button class="btn btn-sm ${subject.rawStatus === "completed" ? "btn-success" : ""}" data-set-status="completed">✓ Já Cursei</button>
            <button class="btn btn-sm ${subject.rawStatus === "in_progress" ? "btn-primary" : ""}" data-set-status="in_progress">● Estou Cursando</button>
            <button class="btn btn-sm ${subject.rawStatus === "pending" ? "btn-primary" : ""}" data-set-status="pending" style="${subject.rawStatus === "pending" ? "background:var(--surface-hover);color:var(--text);border-color:var(--border-strong);" : ""}">○ Falta Cursar</button>
          </div>
        </div>

        ${
          subject.missingPrereqs.length > 0 && subject.rawStatus === "pending"
            ? `<div class="small" style="color:var(--available);margin-bottom:8px;">
                ⚠️ Faltam ${subject.missingPrereqs.length} pré-requisito(s) concluído(s): ${subject.missingPrereqs.map((id) => esc(byId.get(id)?.name || id)).join(", ")}.
               </div>`
            : ""
        }

        <div class="form-row-2">
          <div class="field">
            <label for="drawer-grade">Nota final / média (opcional)</label>
            <input id="drawer-grade" type="number" step="0.1" min="0" max="10" class="input" placeholder="Ex: 8.5" value="${subject.grade ?? ""}" />
          </div>
          <div class="field">
            <label for="drawer-notes">Anotação pessoal</label>
            <input id="drawer-notes" type="text" class="input" placeholder="Ex: Lista 3, sala, prova dia 18..." value="${escAttr(subject.notes || "")}" />
          </div>
        </div>
        ${
          subject.isCustom
            ? `<div style="margin-top:10px;text-align:right;">
                <button class="btn btn-sm btn-danger" id="btn-delete-custom-subj">Remover disciplina personalizada</button>
               </div>`
            : ""
        }
      </div>

      <!-- Pré-requisitos & Desbloqueios -->
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;">
        <div class="card" style="padding:11px;">
          <div class="small muted" style="font-weight:600;margin-bottom:6px;">Pré-requisitos (${prereqObjs.length})</div>
          <div style="display:flex;flex-wrap:wrap;gap:5px;">
            ${
              prereqObjs.length
                ? prereqObjs
                    .map(
                      (p) => `<button class="chip" data-jump-subj="${p.id}" style="font-size:0.74rem;padding:3px 8px;">
                        <span style="color:${p.effectiveStatus === "completed" ? "var(--completed)" : "var(--available)"}">●</span>
                        ${esc(p.name)}
                      </button>`
                    )
                    .join("")
                : `<span class="small muted">Nenhum (acesso livre)</span>`
            }
          </div>
        </div>
        <div class="card" style="padding:11px;">
          <div class="small muted" style="font-weight:600;margin-bottom:6px;">Desbloqueia (${depObjs.length})</div>
          <div style="display:flex;flex-wrap:wrap;gap:5px;">
            ${
              depObjs.length
                ? depObjs
                    .map(
                      (d) => `<button class="chip" data-jump-subj="${d.id}" style="font-size:0.74rem;padding:3px 8px;">
                        → ${esc(d.name)}
                      </button>`
                    )
                    .join("")
                : `<span class="small muted">Disciplina terminal / final</span>`
            }
          </div>
        </div>
      </div>

      <!-- Abas de Conteúdo -->
      <div class="tabs-bar" role="tablist">
        <button class="tab-btn ${activeTab === "ementa" ? "active" : ""}" data-tab="ementa">📄 Ementa & Tópicos</button>
        <button class="tab-btn ${activeTab === "livros" ? "active" : ""}" data-tab="livros">📚 Livros & Referências</button>
        <button class="tab-btn ${activeTab === "cronograma" ? "active" : ""}" data-tab="cronograma">🧭 Cronograma de Estudo</button>
        <button class="tab-btn ${activeTab === "horarios" ? "active" : ""}" data-tab="horarios">🗓️ Horários Sugeridos</button>
      </div>

      <div id="drawer-tab-content">
        ${renderTabBody(activeTab, subject, checkedSet, schedule, user, university)}
      </div>
    </div>
  `;

  // Event listeners
  drawerEl.querySelector("#drawer-close-btn").addEventListener("click", onClose);
  drawerEl.querySelectorAll("[data-set-status]").forEach((btn) => {
    btn.addEventListener("click", () => {
      onUpdateProgress(subject.id, { status: btn.dataset.setStatus });
    });
  });

  const gradeInput = drawerEl.querySelector("#drawer-grade");
  const notesInput = drawerEl.querySelector("#drawer-notes");
  gradeInput.addEventListener("change", () => {
    const val = gradeInput.value.trim();
    onUpdateProgress(subject.id, { grade: val === "" ? null : Number(val) });
  });
  notesInput.addEventListener("change", () => {
    onUpdateProgress(subject.id, { notes: notesInput.value });
  });

  const delCustomBtn = drawerEl.querySelector("#btn-delete-custom-subj");
  if (delCustomBtn) {
    delCustomBtn.addEventListener("click", () => onDeleteCustomSubject(subject.id));
  }

  drawerEl.querySelectorAll("[data-jump-subj]").forEach((btn) => {
    btn.addEventListener("click", () => onOpenSubject(btn.dataset.jumpSubj));
  });

  drawerEl.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => onTabChange(btn.dataset.tab));
  });

  // Tab-specific interactions
  drawerEl.querySelectorAll("[data-topic-idx]").forEach((chk) => {
    chk.addEventListener("change", () => {
      const idx = Number(chk.dataset.topicIdx);
      const next = new Set(subject.checkedTopics || []);
      if (chk.checked) next.add(idx);
      else next.delete(idx);
      onUpdateProgress(subject.id, { checkedTopics: Array.from(next).sort((a, b) => a - b) });
    });
  });

  drawerEl.querySelectorAll("[data-add-slot-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const suggestions = suggestStudySlotsForSubject(subject, schedule, user.preferred_slots);
      const slot = suggestions[Number(btn.dataset.addSlotIdx)];
      if (slot) onAddStudySlot(subject, slot);
    });
  });
}

function renderTabBody(tab, subject, checkedSet, schedule, user, university) {
  if (tab === "ementa") {
    const doneCount = subject.topics.filter((_, i) => checkedSet.has(i)).length;
    return `
      <div style="margin-bottom:14px;">
        <h4 style="margin:0 0 6px;">Ementa Resumida</h4>
        <p class="muted" style="margin:0;">${esc(subject.summary)}</p>
      </div>
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <h4 style="margin:0;">Programa / Tópicos (${doneCount}/${subject.topics.length} estudados)</h4>
          <span class="small muted">Marque conforme avançar</span>
        </div>
        ${subject.topics
          .map(
            (topic, idx) => `
          <label class="topic-item">
            <input type="checkbox" data-topic-idx="${idx}" ${checkedSet.has(idx) ? "checked" : ""} />
            <span style="${checkedSet.has(idx) ? "text-decoration:line-through;color:var(--text-muted);" : ""}">${esc(topic)}</span>
          </label>
        `
          )
          .join("")}
      </div>
    `;
  }

  if (tab === "livros") {
    const basic = subject.books?.basic || [];
    const comp = subject.books?.complementary || [];
    return `
      <div style="margin-bottom:16px;">
        <h4 style="margin:0 0 8px;">📘 Bibliografia Básica Recomendada</h4>
        ${basic.map((b) => renderBookCard(b)).join("") || `<p class="muted small">Sem referências básicas cadastradas.</p>`}
      </div>
      <div>
        <h4 style="margin:0 0 8px;">📗 Bibliografia Complementar & Aprofundamento</h4>
        ${comp.map((b) => renderBookCard(b)).join("") || `<p class="muted small">Sem referências complementares cadastradas.</p>`}
      </div>
    `;
  }

  if (tab === "cronograma") {
    const plan = subject.studyPlan || {};
    const dist = plan.distribution || { theoryPct: 40, exercisesPct: 40, labProjectPct: 20 };
    const phases = plan.phases || [];
    const tips = plan.tips || [];

    return `
      <div class="card" style="padding:14px;margin-bottom:14px;">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
          <strong>Carga Semanal Extraclasse Sugerida</strong>
          <span class="badge badge-in_progress">${subject.recommendedStudyHoursPerWeek}h / semana · Sessões de ${plan.idealSessionMinutes || 90} min</span>
        </div>
        <div class="dist-bar" title="Distribuição recomendada do tempo de estudo">
          <div style="width:${dist.theoryPct}%;background:#38bdf8;"></div>
          <div style="width:${dist.exercisesPct}%;background:#818cf8;"></div>
          <div style="width:${dist.labProjectPct}%;background:#10b981;"></div>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:14px;font-size:0.8rem;color:var(--text-muted);">
          <span><strong style="color:#38bdf8;">${dist.theoryPct}%</strong> Teoria & Leitura</span>
          <span><strong style="color:#818cf8;">${dist.exercisesPct}%</strong> Listas & Exercícios</span>
          <span><strong style="color:#10b981;">${dist.labProjectPct}%</strong> Laboratório / Projeto</span>
        </div>
      </div>

      <h4 style="margin:0 0 8px;">Plano Semestral de 16 Semanas</h4>
      ${phases
        .map(
          (ph) => `
        <div class="phase-card">
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
            <strong>${esc(ph.title)}</strong>
            <span class="subject-code">${esc(ph.weeks)}</span>
          </div>
          <p class="small muted" style="margin:5px 0;">${esc(ph.focus)}</p>
          <div class="small" style="color:var(--completed);">🎯 Meta: ${esc(ph.milestones)}</div>
        </div>
      `
        )
        .join("")}

      <div class="card" style="padding:14px;margin-top:12px;">
        <h4 style="margin:0 0 8px;">💡 Dicas Práticas de Estudo</h4>
        <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;">
          ${tips.map((t) => `<li class="small">${esc(t)}</li>`).join("")}
        </ul>
      </div>
    `;
  }

  // Tab: horarios
  const classEvents = schedule.filter((ev) => ev.subjectId === subject.id && ev.kind === "class");
  const studyEvents = schedule.filter((ev) => ev.subjectId === subject.id && ev.kind === "study");
  const suggestions = suggestStudySlotsForSubject(subject, schedule, user.preferred_slots);

  return `
    <div class="card" style="padding:13px;margin-bottom:14px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <strong>Suas aulas e estudos atuais desta disciplina</strong>
        <span class="small muted">Meta: ${subject.recommendedStudyHoursPerWeek}h/sem</span>
      </div>
      ${
        classEvents.length + studyEvents.length === 0
          ? `<p class="small muted" style="margin:0;">Nenhuma aula ou bloco de estudo cadastrado ainda para esta disciplina. Adicione aulas na aba <strong>Horários & Agenda</strong> ou clique em um horário sugerido abaixo.</p>`
          : `<div style="display:flex;flex-direction:column;gap:6px;">
              ${[...classEvents, ...studyEvents]
                .map(
                  (ev) => `
                <div style="display:flex;justify-content:space-between;align-items:center;padding:7px 10px;background:var(--bg-elevated);border-radius:8px;border:1px solid var(--border);">
                  <div>
                    <span class="badge ${ev.kind === "class" ? "badge-in_progress" : "badge-completed"}" style="margin-right:6px;">${ev.kind === "class" ? "Aula" : "Estudo"}</span>
                    <strong>${DAYS_PT[ev.dayOfWeek]}</strong> · <span class="mono">${ev.startTime}–${ev.endTime}</span>
                    ${ev.location ? `<span class="small muted"> · ${esc(ev.location)}</span>` : ""}
                  </div>
                  <a href="${buildGoogleCalendarEventUrl(ev, university.acronym)}" target="_blank" rel="noopener" class="btn btn-sm">Google Agenda ↗</a>
                </div>
              `
                )
                .join("")}
            </div>`
      }
    </div>

    <h4 style="margin:0 0 8px;">✨ Possíveis Horários de Estudo Livres na Sua Semana</h4>
    <p class="small muted" style="margin:0 0 10px;">Calculados automaticamente evitando conflitos com suas aulas e priorizando revisão espaçada.</p>

    <div style="display:flex;flex-direction:column;gap:8px;">
      ${
        suggestions.length
          ? suggestions
              .map(
                (slot, idx) => `
            <div class="card" style="padding:12px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
              <div>
                <div style="font-weight:600;">${DAYS_PT[slot.dayOfWeek]} · <span class="mono">${slot.startTime} – ${slot.endTime}</span></div>
                <div class="small muted">${esc(slot.reason)}</div>
              </div>
              <div style="display:flex;gap:6px;">
                <button class="btn btn-sm btn-primary" data-add-slot-idx="${idx}">+ Adicionar à Agenda</button>
                <a class="btn btn-sm" target="_blank" rel="noopener" href="${buildGoogleCalendarEventUrl(
                  {
                    title: `Estudo: ${subject.name}`,
                    kind: "study",
                    dayOfWeek: slot.dayOfWeek,
                    startTime: slot.startTime,
                    endTime: slot.endTime,
                    location: "Estudo Individual",
                  },
                  university.acronym
                )}">Google Agenda ↗</a>
              </div>
            </div>
          `
              )
              .join("")
          : `<p class="small muted">Sua grade horária está totalmente ocupada nas janelas preferidas. Ajuste suas preferências no Perfil para liberar mais horários.</p>`
      }
    </div>
  `;
}

function renderBookCard(b) {
  return `
    <div class="book-card">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
        <strong>${esc(b.title)}</strong>
        <span class="badge badge-in_progress" style="flex-shrink:0;">${esc(b.tag || "Referência")}</span>
      </div>
      <div class="small muted" style="margin-top:3px;">${esc(b.author)} · ${esc(b.edition || "")} (${esc(b.publisher || "")})</div>
      ${b.tip ? `<div class="small" style="margin-top:6px;color:var(--text);">💡 ${esc(b.tip)}</div>` : ""}
    </div>
  `;
}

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
