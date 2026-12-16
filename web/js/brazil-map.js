/**
 * EngFísica Brasil — Interactive Zoomable Vector Map of Brazil (27 States)
 * Shows all 11 public Engineering Physics universities with city/university labels,
 * smooth zoom-to-city & pan controls, local offline campus photos gallery, and official
 * course & admission links. 100% offline, zero external map tiles.
 */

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

function projectPoint(proj, lon, lat) {
  const usableW = proj.width - 2 * proj.pad;
  const usableH = proj.height - 2 * proj.pad;
  const x = proj.pad + ((lon - proj.minLon) / (proj.maxLon - proj.minLon)) * usableW;
  const y = proj.pad + ((proj.maxLat - lat) / (proj.maxLat - proj.minLat)) * usableH;
  return { x: Number(x.toFixed(1)), y: Number(y.toFixed(1)) };
}

// Slight label anchor offsets (dx, dy) at 1x zoom so neighboring cities in SP/MS stay crisp
const PIN_LABEL_OFFSETS = {
  ufscar: { dx: -10, dy: -14, anchor: "end" },
  unicamp: { dx: -12, dy: 18, anchor: "end" },
  "usp-eel": { dx: 12, dy: 4, anchor: "start" },
  ufla: { dx: 12, dy: -10, anchor: "start" },
  ufvjm: { dx: 12, dy: 4, anchor: "start" },
  ufg: { dx: 12, dy: -10, anchor: "start" },
  ufms: { dx: -12, dy: -10, anchor: "end" },
  uems: { dx: -12, dy: 16, anchor: "end" },
  unila: { dx: -12, dy: 6, anchor: "end" },
  ufrgs: { dx: 12, dy: 6, anchor: "start" },
  ufopa: { dx: 12, dy: 4, anchor: "start" },
};

export function renderBrazilMapView(container, ctx) {
  const {
    brazilMap,
    courseStats,
    ui,
    isAuthenticated,
    onNavigate,
    onSwitchUniversity,
    onOpenPhotoLightbox,
    rerender,
  } = ctx;

  if (!brazilMap?.states?.length || !courseStats?.universities?.length) {
    container.innerHTML = `<div class="card"><p class="muted">Carregando mapa vetorial do Brasil...</p></div>`;
    return;
  }

  const allUnis = courseStats.universities;
  const regionFilter = ui.mapRegionFilter || "all";
  const filteredUnis = regionFilter === "all" ? allUnis : allUnis.filter((u) => u.region === regionFilter);

  if (!ui.mapSelectedId || !allUnis.some((u) => u.id === ui.mapSelectedId)) {
    ui.mapSelectedId = ctx.university?.id || "ufscar";
  }
  const selected = allUnis.find((u) => u.id === ui.mapSelectedId) || allUnis[0];
  const activePhotoIdx = Math.min(Number(ui.mapPhotoIdx || 0), Math.max(0, (selected.photos?.length || 1) - 1));
  const activePhoto = (selected.photos || [])[activePhotoIdx] || null;

  const statesWithCourses = new Set(allUnis.map((u) => u.state));
  const proj = brazilMap.projection;

  const projectedPins = filteredUnis.map((u) => ({
    ...u,
    pos: projectPoint(proj, u.lon, u.lat),
  }));

  const regions = ["all", "Sudeste", "Sul", "Centro-Oeste", "Norte"];

  // Map transform state (persisted in ui.mapTransform)
  if (!ui.mapTransform) {
    ui.mapTransform = { scale: 1, tx: 0, ty: 0 };
  }

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">🗺️ Mapa de Engenharia Física no Brasil</h1>
        <p class="page-subtitle">Explore os 27 estados brasileiros, dê zoom em cada cidade universitária, veja fotos dos campi e acesse os links oficiais do curso e de ingresso.</p>
      </div>
      <div class="header-actions">
        <button type="button" class="btn btn-primary" id="map-go-stats-btn">📊 Ver Dados, Egressos &amp; Demografia</button>
      </div>
    </div>

    <div class="filter-toolbar" style="margin-bottom:14px;">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        ${regions
          .map(
            (r) =>
              `<button type="button" class="chip ${regionFilter === r ? "active" : ""}" data-map-region="${r}">${
                r === "all" ? `🇧🇷 Todas (${allUnis.length})` : r
              }</button>`
          )
          .join("")}
      </div>
      <div style="margin-left:auto;min-width:230px;">
        <select id="map-quick-select" class="select" aria-label="Ir direto para uma universidade">
          ${allUnis
            .map(
              (u) =>
                `<option value="${escAttr(u.id)}" ${u.id === selected.id ? "selected" : ""}>${esc(u.acronym)} — ${esc(u.city)}/${esc(u.state)}</option>`
            )
            .join("")}
        </select>
      </div>
    </div>

    <div class="brazil-map-layout">
      <!-- Left: Interactive SVG Map -->
      <section class="card brazil-map-stage">
        <div class="brazil-map-toolbar">
          <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
            <button type="button" class="btn btn-sm" id="map-zoom-in" title="Aproximar">＋ Zoom</button>
            <button type="button" class="btn btn-sm" id="map-zoom-out" title="Afastar">－</button>
            <button type="button" class="btn btn-sm" id="map-zoom-selected" title="Focar na universidade selecionada">🎯 Focar ${esc(selected.acronym)}</button>
            <button type="button" class="btn btn-sm" id="map-zoom-reset" title="Voltar para visão completa do Brasil">🇧🇷 Brasil</button>
            <span class="badge badge-in_progress mono" id="map-zoom-pct">${Math.round(ui.mapTransform.scale * 100)}%</span>
          </div>
          <div class="small muted" style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
            <span><span class="map-legend-dot has"></span> Estado com Eng. Física (7 UFs)</span>
            <span><span class="map-legend-dot pin"></span> Campus (clique para zoom)</span>
          </div>
        </div>

        <div class="brazil-map-viewport" id="brazil-map-viewport" role="region" aria-label="Mapa interativo do Brasil com cursos de Engenharia Física">
          <svg
            id="brazil-map-svg"
            class="brazil-map-svg"
            viewBox="0 0 ${proj.width} ${proj.height}"
            preserveAspectRatio="xMidYMid meet"
          >
            <g id="brazil-map-group">
              <!-- All 27 Brazilian States -->
              ${brazilMap.states
                .map((st) => {
                  const hasCourse = statesWithCourses.has(st.uf);
                  const isSelState = st.uf === selected.state;
                  return `
                    <g class="br-state-group" data-state-uf="${st.uf}">
                      <path
                        class="br-state ${hasCourse ? "has-course" : ""} ${isSelState ? "selected-state" : ""}"
                        d="${st.path}"
                        data-uf="${st.uf}"
                        data-lx="${st.lx}"
                        data-ly="${st.ly}"
                      >
                        <title>${esc(st.name)} (${st.uf})${hasCourse ? " — Possui Engenharia Física" : ""}</title>
                      </path>
                      <text class="br-state-label ${hasCourse ? "has-course" : ""}" x="${st.lx}" y="${st.ly}">${st.uf}</text>
                    </g>
                  `;
                })
                .join("")}

              <!-- University City Pins -->
              ${projectedPins
                .map((u) => {
                  const isSel = u.id === selected.id;
                  const off = PIN_LABEL_OFFSETS[u.id] || { dx: 12, dy: 4, anchor: "start" };
                  return `
                    <g
                      class="map-pin ${isSel ? "selected" : ""}"
                      data-pin-id="${escAttr(u.id)}"
                      transform="translate(${u.pos.x}, ${u.pos.y})"
                      role="button"
                      tabindex="0"
                      aria-label="${escAttr(u.acronym)} — ${escAttr(u.name)} em ${escAttr(u.city)}/${escAttr(u.state)}"
                    >
                      ${isSel ? `<circle class="map-pin-pulse" r="16" fill="none" stroke="${u.accentColor}" stroke-width="2.2" />` : ""}
                      <circle class="map-pin-halo" r="${isSel ? 10 : 7.5}" fill="${u.accentColor}" fill-opacity="0.28" />
                      <circle class="map-pin-core" r="${isSel ? 6 : 4.5}" fill="${u.accentColor}" stroke="#06101f" stroke-width="1.6" />
                      <g class="map-pin-tag" transform="translate(${off.dx}, ${off.dy})">
                        <text text-anchor="${off.anchor}" class="map-pin-acro">${esc(u.acronym)}</text>
                        <text text-anchor="${off.anchor}" y="11" class="map-pin-city">${esc(u.city)}/${esc(u.state)}</text>
                      </g>
                    </g>
                  `;
                })
                .join("")}
            </g>
          </svg>
        </div>
        <div class="small muted" style="margin-top:8px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
          <span>Dica: clique em qualquer pin ou estado para dar zoom; arraste para mover ou use a roda do mouse.</span>
          <span class="mono">11 universidades · 7 estados · 4 regiões</span>
        </div>
      </section>

      <!-- Right: Selected University Campus Details, Photos & Admission Links -->
      <aside class="card map-detail-card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
          <div>
            <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
              <span class="badge badge-in_progress" style="border-color:${selected.accentColor};color:${selected.accentColor};">${esc(selected.acronym)}</span>
              <span class="small muted">${esc(selected.city)}/${esc(selected.state)} · ${esc(selected.region)}</span>
            </div>
            <h2 style="margin:6px 0 2px;font-size:1.18rem;line-height:1.25;">${esc(selected.name)}</h2>
            <div class="small muted">${esc(selected.campus)} · Curso criado em ${selected.foundedYear}</div>
          </div>
        </div>

        <!-- Campus Photo Gallery -->
        ${
          activePhoto
            ? `
          <div class="campus-gallery">
            <button type="button" class="campus-main-btn" id="map-open-lightbox" title="Clique para ampliar foto">
              <img class="campus-main-img ${activePhoto.isLogo || /-logo\./i.test(activePhoto.src || "") ? "photo-is-logo" : ""}" src="${escAttr(activePhoto.src)}" alt="${escAttr(activePhoto.caption)}" />
              <span class="campus-zoom-hint">🔍 Ampliar</span>
            </button>
            <div class="small muted" style="margin-top:6px;">
              <strong>${esc(activePhoto.caption)}</strong> · <span>${esc(activePhoto.credit)}</span>
            </div>
            ${
              (selected.photos || []).length > 1
                ? `<div class="campus-thumbs">
                    ${selected.photos
                      .map(
                        (ph, idx) => `
                      <button type="button" class="campus-thumb-btn ${idx === activePhotoIdx ? "active" : ""}" data-photo-idx="${idx}" title="${escAttr(ph.caption)}">
                        <img class="${ph.isLogo || /-logo\./i.test(ph.src || "") ? "photo-is-logo" : ""}" src="${escAttr(ph.src)}" alt="${escAttr(ph.caption)}" />
                      </button>
                    `
                      )
                      .join("")}
                  </div>`
                : ""
            }
          </div>
        `
            : ""
        }

        <!-- Quick Numbers -->
        <div class="map-mini-kpis">
          <div class="map-mini-kpi">
            <span class="small muted">Vagas/ano</span>
            <strong>${selected.vagasAnuais}</strong>
          </div>
          <div class="map-mini-kpi">
            <span class="small muted">Ativos</span>
            <strong style="color:var(--primary);">${selected.metrics.ativos}</strong>
          </div>
          <div class="map-mini-kpi">
            <span class="small muted">Egressos</span>
            <strong style="color:var(--completed);">${selected.metrics.egressosTotal}</strong>
          </div>
        </div>

        <!-- How to Enter & Official Links -->
        <div class="map-admission-box">
          <strong style="font-size:0.9rem;">🎓 Como ingressar no curso</strong>
          <div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0;">
            ${(selected.admissionRoutes || []).map((rt) => `<span class="badge badge-completed">${esc(rt)}</span>`).join("")}
          </div>
          <p class="small muted" style="margin:0 0 12px;">${esc(selected.admissionSummary)}</p>

          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <a class="btn btn-primary btn-sm" href="${escAttr(selected.courseUrl)}" target="_blank" rel="noopener">🔗 Ver Curso / PPC ↗</a>
            <a class="btn btn-sm" href="${escAttr(selected.admissionUrl)}" target="_blank" rel="noopener">🎓 Portal de Ingresso ↗</a>
          </div>
        </div>

        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;padding-top:12px;border-top:1px solid var(--border);">
          <button type="button" class="btn btn-sm" id="map-open-univ-stats" style="flex:1;">📊 Dados &amp; Egressos (${esc(selected.acronym)})</button>
          ${
            isAuthenticated
              ? `<button type="button" class="btn btn-sm" id="map-open-univ-grade" style="flex:1;">📚 Ver Grade Curricular</button>`
              : ""
          }
        </div>
      </aside>
    </div>

    <!-- Compact Directory Strip of All 11 Universities -->
    <section class="card" style="margin-top:16px;">
      <h3 class="card-title">
        <span>🏛️ Todas as Universidades no Mapa (${filteredUnis.length})</span>
        <span class="small muted">Clique em qualquer universidade para aproximar no mapa</span>
      </h3>
      <div class="map-univ-strip">
        ${filteredUnis
          .map(
            (u) => `
          <button type="button" class="map-univ-chip ${u.id === selected.id ? "active" : ""}" data-select-univ="${escAttr(u.id)}">
            <span class="univ-dot" style="background:${u.accentColor}"></span>
            <span style="text-align:left;min-width:0;">
              <strong style="display:block;font-size:0.86rem;">${esc(u.acronym)}</strong>
              <span class="small muted" style="font-size:0.75rem;">${esc(u.city)}/${esc(u.state)}</span>
            </span>
          </button>
        `
          )
          .join("")}
      </div>
    </section>
  `;

  // SVG Transform controller
  const groupEl = container.querySelector("#brazil-map-group");
  const viewportEl = container.querySelector("#brazil-map-viewport");
  const zoomBadge = container.querySelector("#map-zoom-pct");

  function applyTransform(animate = false) {
    const t = ui.mapTransform;
    t.scale = Math.max(1, Math.min(5, t.scale));
    groupEl.style.transition = animate ? "transform 0.35s cubic-bezier(0.22, 1, 0.36, 1)" : "none";
    groupEl.style.transformOrigin = "0 0";
    groupEl.style.transform = `translate(${t.tx.toFixed(1)}px, ${t.ty.toFixed(1)}px) scale(${t.scale.toFixed(3)})`;
    if (zoomBadge) zoomBadge.textContent = `${Math.round(t.scale * 100)}%`;
  }

  function focusCoords(cx, cy, targetScale = 3.2) {
    const s = Math.max(1, Math.min(5, targetScale));
    ui.mapTransform = {
      scale: s,
      tx: proj.width / 2 - cx * s,
      ty: proj.height / 2 - cy * s,
    };
    applyTransform(true);
  }

  function resetView() {
    ui.mapTransform = { scale: 1, tx: 0, ty: 0 };
    applyTransform(true);
  }

  applyTransform(false);

  // Zoom toolbar buttons
  container.querySelector("#map-zoom-in").addEventListener("click", () => {
    const cur = ui.mapTransform;
    const nextScale = Math.min(5, cur.scale * 1.35);
    const ratio = nextScale / cur.scale;
    cur.tx = proj.width / 2 - (proj.width / 2 - cur.tx) * ratio;
    cur.ty = proj.height / 2 - (proj.height / 2 - cur.ty) * ratio;
    cur.scale = nextScale;
    applyTransform(true);
  });

  container.querySelector("#map-zoom-out").addEventListener("click", () => {
    const cur = ui.mapTransform;
    const nextScale = Math.max(1, cur.scale / 1.35);
    if (nextScale <= 1.05) {
      resetView();
      return;
    }
    const ratio = nextScale / cur.scale;
    cur.tx = proj.width / 2 - (proj.width / 2 - cur.tx) * ratio;
    cur.ty = proj.height / 2 - (proj.height / 2 - cur.ty) * ratio;
    cur.scale = nextScale;
    applyTransform(true);
  });

  container.querySelector("#map-zoom-reset").addEventListener("click", resetView);
  container.querySelector("#map-zoom-selected").addEventListener("click", () => {
    const pos = projectPoint(proj, selected.lon, selected.lat);
    focusCoords(pos.x, pos.y, 3.2);
  });

  // Wheel zoom
  viewportEl.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const cur = ui.mapTransform;
      const factor = e.deltaY < 0 ? 1.18 : 0.85;
      const nextScale = Math.max(1, Math.min(5, cur.scale * factor));
      if (nextScale <= 1.02) {
        resetView();
        return;
      }
      const ratio = nextScale / cur.scale;
      cur.tx = proj.width / 2 - (proj.width / 2 - cur.tx) * ratio;
      cur.ty = proj.height / 2 - (proj.height / 2 - cur.ty) * ratio;
      cur.scale = nextScale;
      applyTransform(false);
    },
    { passive: false }
  );

  // Drag pan
  let dragging = false;
  let startX = 0;
  let startY = 0;
  let startTx = 0;
  let startTy = 0;

  viewportEl.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".map-pin")) return;
    dragging = true;
    startX = e.clientX;
    startY = e.clientY;
    startTx = ui.mapTransform.tx;
    startTy = ui.mapTransform.ty;
    viewportEl.classList.add("panning");
  });

  window.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const rect = viewportEl.getBoundingClientRect();
    const scaleX = proj.width / Math.max(rect.width, 1);
    const scaleY = proj.height / Math.max(rect.height, 1);
    ui.mapTransform.tx = startTx + (e.clientX - startX) * scaleX;
    ui.mapTransform.ty = startTy + (e.clientY - startY) * scaleY;
    applyTransform(false);
  });

  window.addEventListener("pointerup", () => {
    if (!dragging) return;
    dragging = false;
    viewportEl.classList.remove("panning");
  });

  // Select university helper (updates selection + smooth zooms to city)
  function selectUniversityAndZoom(univId) {
    const target = allUnis.find((u) => u.id === univId);
    if (!target) return;
    ui.mapSelectedId = target.id;
    ui.mapPhotoIdx = 0;
    const pos = projectPoint(proj, target.lon, target.lat);
    ui.mapTransform = {
      scale: 3.2,
      tx: proj.width / 2 - pos.x * 3.2,
      ty: proj.height / 2 - pos.y * 3.2,
    };
    rerender();
  }

  container.querySelectorAll("[data-pin-id]").forEach((pin) => {
    pin.addEventListener("click", (e) => {
      e.stopPropagation();
      selectUniversityAndZoom(pin.dataset.pinId);
    });
    pin.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        selectUniversityAndZoom(pin.dataset.pinId);
      }
    });
  });

  container.querySelectorAll(".br-state").forEach((pathEl) => {
    pathEl.addEventListener("click", () => {
      const uf = pathEl.dataset.uf;
      const matchUni = allUnis.find((u) => u.state === uf);
      if (matchUni) {
        selectUniversityAndZoom(matchUni.id);
      } else {
        focusCoords(Number(pathEl.dataset.lx), Number(pathEl.dataset.ly), 2.2);
      }
    });
  });

  container.querySelectorAll("[data-select-univ]").forEach((btn) => {
    btn.addEventListener("click", () => selectUniversityAndZoom(btn.dataset.selectUniv));
  });

  container.querySelector("#map-quick-select").addEventListener("change", (e) => {
    selectUniversityAndZoom(e.target.value);
  });

  container.querySelectorAll("[data-map-region]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.mapRegionFilter = btn.dataset.mapRegion;
      resetView();
      rerender();
    });
  });

  container.querySelectorAll("[data-photo-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.mapPhotoIdx = Number(btn.dataset.photoIdx) || 0;
      rerender();
    });
  });

  container.querySelector("#map-open-lightbox")?.addEventListener("click", () => {
    if (activePhoto && onOpenPhotoLightbox) {
      onOpenPhotoLightbox({
        ...activePhoto,
        university: `${selected.acronym} — ${selected.city}/${selected.state}`,
      });
    }
  });

  container.querySelector("#map-go-stats-btn").addEventListener("click", () => {
    ui.statsUniversityFilter = "all";
    onNavigate("dados");
  });

  container.querySelector("#map-open-univ-stats").addEventListener("click", () => {
    ui.statsUniversityFilter = selected.id;
    onNavigate("dados");
  });

  container.querySelector("#map-open-univ-grade")?.addEventListener("click", () => {
    if (onSwitchUniversity) {
      onSwitchUniversity(selected.id, { goGrade: true });
    } else {
      onNavigate("grade");
    }
  });
}
