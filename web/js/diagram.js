/**
 * Dynamic Interactive Prerequisite Diagram
 * Renders 10 period columns with SVG cubic Bézier edges + HTML subject nodes,
 * supporting pan, zoom, critical path toggle, upstream/downstream highlight,
 * search highlight, color mode (status vs axis), and quick status cycling.
 */

import { computeCriticalPath, getDownstreamChain, getUpstreamChain, STATUS_LABELS } from "./graph.js";

const COL_W = 204;
const COL_GAP = 64;
const NODE_H = 82;
const NODE_GAP = 16;
const PAD_X = 28;
const PAD_TOP = 64;

export function renderDiagramView(container, ctx) {
  const { university, curriculum, ui, onSelectSubject, onCycleStatus, onOpenDetail } = ctx;
  const { subjects, byId } = curriculum;

  // Group by period 1..10
  const columns = Array.from({ length: 10 }, (_, idx) => ({
    period: idx + 1,
    items: subjects.filter((s) => s.period === idx + 1),
  }));

  const maxRows = Math.max(1, ...columns.map((c) => c.items.length));
  const stageW = PAD_X * 2 + 10 * COL_W + 9 * COL_GAP;
  const stageH = PAD_TOP + maxRows * (NODE_H + NODE_GAP) + 40;

  // Node positions
  const pos = new Map();
  columns.forEach((col, cIdx) => {
    const x = PAD_X + cIdx * (COL_W + COL_GAP);
    col.items.forEach((s, rIdx) => {
      const y = PAD_TOP + rIdx * (NODE_H + NODE_GAP);
      pos.set(s.id, { x, y, cx: x + COL_W / 2, cy: y + NODE_H / 2 });
    });
  });

  const crit = computeCriticalPath(subjects, byId);
  const selectedId = ui.diagramSelectedId && byId.has(ui.diagramSelectedId) ? ui.diagramSelectedId : null;
  const upstream = selectedId ? getUpstreamChain(selectedId, byId) : new Set();
  const downstream = selectedId ? getDownstreamChain(selectedId, byId) : new Set();
  const query = (ui.diagramSearch || "").trim().toLowerCase();

  container.innerHTML = `
    <div class="diagram-shell">
      <div class="page-header" style="margin-bottom:4px;">
        <div>
          <h1 class="page-title">Diagrama Dinâmico de Pré-requisitos — ${university.acronym}</h1>
          <p class="page-subtitle">Arraste para navegar, use o scroll para zoom e clique em uma disciplina para rastrear toda a cadeia de dependências.</p>
        </div>
        <div class="header-actions">
          <button class="btn btn-sm ${ui.diagramCritical ? "btn-danger" : ""}" id="btn-toggle-critical">
            ${ui.diagramCritical ? "🔥 Ocultar Caminho Crítico" : `🔥 Caminho Crítico (${crit.length} níveis)`}
          </button>
          <button class="btn btn-sm" id="btn-color-mode">
            🎨 Cor: ${ui.diagramColorMode === "axis" ? "Eixo Temático" : "Status"}
          </button>
        </div>
      </div>

      <div class="diagram-toolbar">
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;flex:1;">
          <input type="search" class="input" id="diagram-search" placeholder="Destacar disciplina no grafo (ex: Quântica, Cálculo)..." value="${escapeAttr(ui.diagramSearch || "")}" style="max-width:290px;" />
          <div style="display:flex;gap:4px;flex-wrap:wrap;">
            ${columns
              .map(
                (c) => `<button class="chip" data-jump-period="${c.period}" title="Centralizar no ${c.period}º período">${c.period}º</button>`
              )
              .join("")}
          </div>
        </div>
        <div style="display:flex;gap:6px;align-items:center;">
          <button class="btn btn-sm" id="btn-zoom-out" title="Diminuir zoom">−</button>
          <span class="mono small" id="zoom-label" style="min-width:46px;text-align:center;">100%</span>
          <button class="btn btn-sm" id="btn-zoom-in" title="Aumentar zoom">+</button>
          <button class="btn btn-sm" id="btn-zoom-fit">Ajustar</button>
          <button class="btn btn-sm" id="btn-focus-period">Meu Período (${ctx.user.current_period}º)</button>
        </div>
      </div>

      <div class="diagram-legend">
        <span class="legend-item"><span class="legend-swatch" style="background:var(--completed)"></span>Concluída</span>
        <span class="legend-item"><span class="legend-swatch" style="background:var(--in-progress)"></span>Cursando</span>
        <span class="legend-item"><span class="legend-swatch" style="background:var(--available)"></span>Disponível</span>
        <span class="legend-item"><span class="legend-swatch" style="background:var(--locked)"></span>Bloqueada</span>
        ${
          selectedId
            ? `<span class="legend-item" style="margin-left:auto;">
                <span class="legend-swatch" style="background:#f59e0b"></span>Pré-requisitos (${upstream.size})
                <span class="legend-swatch" style="background:#38bdf8;margin-left:8px;"></span>Desbloqueia (${downstream.size})
                <button class="btn btn-sm" id="btn-clear-sel" style="margin-left:8px;">Limpar foco</button>
               </span>`
            : `<span class="small muted" style="margin-left:auto;">Dica: clique no emblema de status do card para alternar rápido ou no título para abrir a ementa.</span>`
        }
      </div>

      <div class="diagram-viewport" id="diagram-viewport">
        <div class="diagram-stage" id="diagram-stage" style="width:${stageW}px;height:${stageH}px;">
          <svg class="diagram-svg" width="${stageW}" height="${stageH}" viewBox="0 0 ${stageW} ${stageH}">
            <defs>
              <marker id="arrow-default" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="rgba(148,163,184,0.5)" />
              </marker>
              <marker id="arrow-up" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" />
              </marker>
              <marker id="arrow-down" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
              </marker>
              <marker id="arrow-crit" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#f43f5e" />
              </marker>
            </defs>
            ${renderEdges(subjects, pos, selectedId, upstream, downstream, ui.diagramCritical, crit)}
          </svg>

          ${columns
            .map((col, idx) => {
              const x = PAD_X + idx * (COL_W + COL_GAP);
              return `<div class="diagram-col-header" style="left:${x}px;">${col.period}º Período (${col.items.length})</div>`;
            })
            .join("")}

          ${subjects
            .map((s) => {
              const p = pos.get(s.id);
              const isSelected = selectedId === s.id;
              const isUp = upstream.has(s.id);
              const isDown = downstream.has(s.id);
              const isDimmed = selectedId && !isSelected && !isUp && !isDown;
              const isCrit = ui.diagramCritical && crit.nodeIds.has(s.id);
              const isMatch = query && (s.name.toLowerCase().includes(query) || s.code.toLowerCase().includes(query));

              const classes = [
                "diagram-node",
                `status-${s.effectiveStatus}`,
                isSelected ? "selected" : "",
                isUp ? "upstream" : "",
                isDown ? "downstream" : "",
                isDimmed ? "dimmed" : "",
                isCrit ? "critical-node" : "",
                isMatch ? "search-match" : "",
              ]
                .filter(Boolean)
                .join(" ");

              const axisBar = ui.diagramColorMode === "axis" ? `border-top: 4px solid ${s.axisColor};` : "";

              return `
                <div class="${classes}" data-node-id="${s.id}" style="left:${p.x}px;top:${p.y}px;height:${NODE_H}px;${axisBar}">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
                    <span class="subject-code" style="font-size:0.68rem;">${escapeHtml(s.code)}</span>
                    <button class="badge badge-${s.effectiveStatus}" data-cycle-id="${s.id}" style="cursor:pointer;font-size:0.65rem;padding:2px 6px;" title="Clique para alternar status">
                      ${STATUS_LABELS[s.effectiveStatus]}
                    </button>
                  </div>
                  <div class="diagram-node-title" title="${escapeAttr(s.name)}">${escapeHtml(s.name)}</div>
                  <div style="display:flex;justify-content:space-between;font-size:0.68rem;color:var(--text-muted);">
                    <span>${s.hours}h · ${s.prereqs.length} pré</span>
                    <span data-open-id="${s.id}" style="color:var(--primary);font-weight:600;">Abrir →</span>
                  </div>
                </div>
              `;
            })
            .join("")}
        </div>
      </div>
    </div>
  `;

  // Pan & Zoom state
  const viewport = container.querySelector("#diagram-viewport");
  const stage = container.querySelector("#diagram-stage");
  const zoomLabel = container.querySelector("#zoom-label");

  if (!ui.diagramTransform) {
    const vpW = viewport.clientWidth || 960;
    const fitScale = Math.min(0.88, Math.max(0.45, (vpW - 30) / stageW));
    ui.diagramTransform = { x: 16, y: 12, scale: fitScale };
  }

  function applyTransform() {
    const { x, y, scale } = ui.diagramTransform;
    stage.style.transform = `translate(${x}px, ${y}px) scale(${scale})`;
    zoomLabel.textContent = `${Math.round(scale * 100)}%`;
  }

  function fitToViewport() {
    const vpW = viewport.clientWidth || 900;
    const vpH = viewport.clientHeight || 560;
    const s = Math.min(vpW / stageW, vpH / stageH, 1) * 0.95;
    ui.diagramTransform = {
      scale: Math.max(0.32, s),
      x: Math.max(10, (vpW - stageW * s) / 2),
      y: 12,
    };
    applyTransform();
  }

  function focusOnPeriod(period) {
    const colIdx = Math.max(0, Math.min(9, period - 1));
    const colX = PAD_X + colIdx * (COL_W + COL_GAP);
    const vpW = viewport.clientWidth || 900;
    const scale = 0.92;
    ui.diagramTransform = {
      scale,
      x: Math.min(20, vpW / 2 - (colX + COL_W / 2) * scale),
      y: 12,
    };
    applyTransform();
  }

  applyTransform();

  // Pointer panning
  let dragging = false;
  let moved = false;
  let startX = 0;
  let startY = 0;
  let origX = 0;
  let origY = 0;

  viewport.addEventListener("pointerdown", (e) => {
    if (e.target.closest("button")) return;
    dragging = true;
    moved = false;
    startX = e.clientX;
    startY = e.clientY;
    origX = ui.diagramTransform.x;
    origY = ui.diagramTransform.y;
    viewport.classList.add("panning");
  });

  window.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const dx = e.clientX - startX;
    const dy = e.clientY - startY;
    if (Math.abs(dx) > 4 || Math.abs(dy) > 4) moved = true;
    ui.diagramTransform.x = origX + dx;
    ui.diagramTransform.y = origY + dy;
    applyTransform();
  });

  window.addEventListener("pointerup", () => {
    if (dragging) {
      dragging = false;
      viewport.classList.remove("panning");
    }
  });

  // Wheel zoom
  viewport.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const rect = viewport.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.1 : 0.91;
      const oldScale = ui.diagramTransform.scale;
      const newScale = Math.min(1.8, Math.max(0.3, oldScale * factor));
      ui.diagramTransform.x = mx - ((mx - ui.diagramTransform.x) / oldScale) * newScale;
      ui.diagramTransform.y = my - ((my - ui.diagramTransform.y) / oldScale) * newScale;
      ui.diagramTransform.scale = newScale;
      applyTransform();
    },
    { passive: false }
  );

  // Node clicks
  stage.addEventListener("click", (e) => {
    if (moved) return;
    const cycleBtn = e.target.closest("[data-cycle-id]");
    if (cycleBtn) {
      e.stopPropagation();
      onCycleStatus(cycleBtn.dataset.cycleId);
      return;
    }
    const openBtn = e.target.closest("[data-open-id]");
    if (openBtn) {
      e.stopPropagation();
      onOpenDetail(openBtn.dataset.openId);
      return;
    }
    const node = e.target.closest("[data-node-id]");
    if (node) {
      const nid = node.dataset.nodeId;
      if (ui.diagramSelectedId === nid) {
        onOpenDetail(nid);
      } else {
        onSelectSubject(nid);
      }
    }
  });

  // Toolbar controls
  container.querySelector("#btn-zoom-in").addEventListener("click", () => {
    ui.diagramTransform.scale = Math.min(1.8, ui.diagramTransform.scale * 1.15);
    applyTransform();
  });
  container.querySelector("#btn-zoom-out").addEventListener("click", () => {
    ui.diagramTransform.scale = Math.max(0.3, ui.diagramTransform.scale * 0.87);
    applyTransform();
  });
  container.querySelector("#btn-zoom-fit").addEventListener("click", fitToViewport);
  container.querySelector("#btn-focus-period").addEventListener("click", () => focusOnPeriod(ctx.user.current_period || 1));

  container.querySelectorAll("[data-jump-period]").forEach((btn) => {
    btn.addEventListener("click", () => focusOnPeriod(Number(btn.dataset.jumpPeriod)));
  });

  container.querySelector("#btn-toggle-critical").addEventListener("click", () => {
    ui.diagramCritical = !ui.diagramCritical;
    ctx.rerender();
  });

  container.querySelector("#btn-color-mode").addEventListener("click", () => {
    ui.diagramColorMode = ui.diagramColorMode === "axis" ? "status" : "axis";
    ctx.rerender();
  });

  const clearBtn = container.querySelector("#btn-clear-sel");
  if (clearBtn) {
    clearBtn.addEventListener("click", () => onSelectSubject(null));
  }

  const searchInput = container.querySelector("#diagram-search");
  searchInput.addEventListener("input", (e) => {
    ui.diagramSearch = e.target.value;
    const q = ui.diagramSearch.trim().toLowerCase();
    stage.querySelectorAll(".diagram-node").forEach((el) => {
      const s = byId.get(el.dataset.nodeId);
      const match = q && s && (s.name.toLowerCase().includes(q) || s.code.toLowerCase().includes(q));
      el.classList.toggle("search-match", Boolean(match));
    });
  });
}

function renderEdges(subjects, pos, selectedId, upstream, downstream, showCritical, crit) {
  const paths = [];
  for (const target of subjects) {
    const p2 = pos.get(target.id);
    if (!p2) continue;
    for (const pid of target.prereqs) {
      const p1 = pos.get(pid);
      if (!p1) continue;

      const x1 = p1.x + COL_W;
      const y1 = p1.cy;
      const x2 = p2.x;
      const y2 = p2.cy;
      const dx = Math.max(40, (x2 - x1) * 0.48);
      const d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;

      let cls = "diagram-edge";
      let marker = "url(#arrow-default)";

      if (showCritical && crit.edgePairs.has(`${pid}->${target.id}`)) {
        cls += " critical";
        marker = "url(#arrow-crit)";
      } else if (selectedId) {
        const inUp = (target.id === selectedId || upstream.has(target.id)) && (pid === selectedId || upstream.has(pid));
        const inDown = (pid === selectedId || downstream.has(pid)) && (target.id === selectedId || downstream.has(target.id));
        if (inUp) {
          cls += " upstream";
          marker = "url(#arrow-up)";
        } else if (inDown) {
          cls += " downstream";
          marker = "url(#arrow-down)";
        } else {
          cls += " dimmed";
        }
      }

      paths.push(`<path class="${cls}" d="${d}" marker-end="${marker}" />`);
    }
  }
  return paths.join("");
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(str) {
  return escapeHtml(str).replace(/'/g, "&#39;");
}
