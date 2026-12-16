/**
 * EngFísica Brasil — Interactive Zoomable World Map of Engineering Physics (#mundo)
 * Displays 26 world-renowned Engineering Physics universities across 18 countries and
 * all 6 inhabited continents with smooth zoom-to-city, pan, offline campus banners,
 * partner labs, and official course / international admission links. 100% offline.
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

const CONTINENT_VIEWS = {
  "América do Sul": { lon: -61, lat: -19, scale: 2.35 },
  "América do Norte": { lon: -99, lat: 39, scale: 2.25 },
  "Europa": { lon: 10, lat: 49, scale: 3.4 },
  "Ásia": { lon: 102, lat: 24, scale: 2.35 },
  "Oceania": { lon: 136, lat: -26, scale: 2.9 },
  "África": { lon: 20, lat: -4, scale: 2.25 },
};

function projectPoint(proj, lon, lat) {
  const usableW = proj.width - 2 * proj.pad;
  const usableH = proj.height - 2 * proj.pad;
  const clampedLat = Math.max(proj.minLat, Math.min(proj.maxLat, lat));
  const x = proj.pad + ((lon - proj.minLon) / (proj.maxLon - proj.minLon)) * usableW;
  const y = proj.pad + ((proj.maxLat - clampedLat) / (proj.maxLat - proj.minLat)) * usableH;
  return { x: Number(x.toFixed(1)), y: Number(y.toFixed(1)) };
}

export function renderWorldMapView(container, ctx) {
  const { worldMap, worldUniversities, ui, onNavigate, onOpenPhotoLightbox, rerender } = ctx;

  const countries = worldMap?.countries || [];
  const allUnis = worldUniversities?.universities || [];

  if (!countries.length || !allUnis.length) {
    container.innerHTML = `<div class="card"><p class="muted">Carregando mapa mundi de Engenharia Física...</p></div>`;
    return;
  }

  const continents = ["all", "América do Sul", "América do Norte", "Europa", "Ásia", "Oceania", "África"];
  const continentFilter = ui.worldContinentFilter || "all";
  const matchFilter = ui.worldMatchFilter || "all";
  let filteredUnis =
    continentFilter === "all" ? allUnis : allUnis.filter((u) => u.continent === continentFilter);
  if (matchFilter !== "all") {
    filteredUnis = filteredUnis.filter((u) => u.matchType === matchFilter);
  }

  if (!ui.worldSelectedId || !allUnis.some((u) => u.id === ui.worldSelectedId)) {
    ui.worldSelectedId = "ist-lisboa";
  }
  const selected = allUnis.find((u) => u.id === ui.worldSelectedId) || allUnis[0];
  const selPhotos = Array.isArray(selected.photos) && selected.photos.length
    ? selected.photos
    : [{ src: selected.image, caption: selected.name, credit: "EngFísica Brasil" }];
  const activePhotoIdx = Math.min(Number(ui.worldPhotoIdx || 0), Math.max(0, selPhotos.length - 1));
  const activePhoto = selPhotos[activePhotoIdx];
  const isExact = selected.matchType === "exact";
  const activeCountryISOs = new Set(allUnis.map((u) => u.iso));
  const proj = worldMap.projection;

  const projectedPins = filteredUnis.map((u) => ({
    ...u,
    pos: projectPoint(proj, u.lon, u.lat),
  }));

  if (!ui.worldTransform) {
    ui.worldTransform = { scale: 1, tx: 0, ty: 0 };
  }

  const distinctCountries = new Set(allUnis.map((u) => u.country)).size;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">🌍 Engenharia Física pelo Mundo</h1>
        <p class="page-subtitle">Explore universidades de referência mundial em Engenharia Física, dê zoom em cada cidade e acesse links oficiais de curso, intercâmbio e admissão internacional.</p>
      </div>
      <div class="header-actions">
        <button type="button" class="btn btn-primary" id="world-go-brazil-btn">🗺️ Mapa Detalhado do Brasil</button>
      </div>
    </div>

    <div class="filter-toolbar" style="margin-bottom:14px;">
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        ${continents
          .map(
            (c) =>
              `<button type="button" class="chip ${continentFilter === c ? "active" : ""}" data-world-continent="${escAttr(c)}">${
                c === "all" ? `🌍 Todos (${allUnis.length})` : esc(c)
              }</button>`
          )
          .join("")}
      </div>
      <div style="margin-left:auto;display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
        <button type="button" class="chip ${matchFilter === "all" ? "active" : ""}" data-world-match="all">Todos tipos</button>
        <button type="button" class="chip ${matchFilter === "exact" ? "active" : ""}" data-world-match="exact">✅ Nome Exato</button>
        <button type="button" class="chip ${matchFilter === "equivalent" ? "active" : ""}" data-world-match="equivalent">⚖️ Equivalentes</button>
        <select id="world-quick-select" class="select" style="min-width:230px;width:auto;" aria-label="Ir direto para uma universidade no mundo">
          ${allUnis
            .map(
              (u) =>
                `<option value="${escAttr(u.id)}" ${u.id === selected.id ? "selected" : ""}>${u.flag} ${esc(u.acronym)} — ${esc(u.city)}, ${esc(u.country)}</option>`
            )
            .join("")}
        </select>
      </div>
    </div>

    <div class="brazil-map-layout">
      <!-- Left: Interactive SVG World Map -->
      <section class="card brazil-map-stage">
        <div class="brazil-map-toolbar">
          <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
            <button type="button" class="btn btn-sm" id="world-zoom-in">＋ Zoom</button>
            <button type="button" class="btn btn-sm" id="world-zoom-out">－</button>
            <button type="button" class="btn btn-sm" id="world-zoom-selected">🎯 Focar ${esc(selected.acronym)}</button>
            <button type="button" class="btn btn-sm" id="world-zoom-reset">🌍 Mapa Mundi</button>
            <span class="badge badge-in_progress mono" id="world-zoom-pct">${Math.round(ui.worldTransform.scale * 100)}%</span>
          </div>
          <div class="small muted" style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
            <span><span class="map-legend-dot has"></span> País com Eng. Física (${distinctCountries})</span>
            <span><span class="map-legend-dot pin"></span> Universidade (clique para zoom)</span>
          </div>
        </div>

        <div class="brazil-map-viewport world-map-viewport" id="world-map-viewport" role="region" aria-label="Mapa mundi interativo de Engenharia Física">
          <svg
            id="world-map-svg"
            class="brazil-map-svg"
            viewBox="0 0 ${proj.width} ${proj.height}"
            preserveAspectRatio="xMidYMid meet"
          >
            <g id="world-map-group">
              ${countries
                .map((ct) => {
                  const hasCourse = activeCountryISOs.has(ct.iso);
                  const isSel = ct.iso === selected.iso;
                  return `
                    <path
                      class="br-state ${hasCourse ? "has-course" : ""} ${isSel ? "selected-state" : ""}"
                      d="${ct.path}"
                      data-iso="${escAttr(ct.iso)}"
                      data-lx="${ct.lx}"
                      data-ly="${ct.ly}"
                    >
                      <title>${esc(ct.name)}${hasCourse ? " — Possui Engenharia Física em destaque" : ""}</title>
                    </path>
                  `;
                })
                .join("")}

              ${projectedPins
                .map((u) => {
                  const isSel = u.id === selected.id;
                  return `
                    <g
                      class="map-pin ${isSel ? "selected" : ""}"
                      data-world-pin="${escAttr(u.id)}"
                      transform="translate(${u.pos.x}, ${u.pos.y})"
                      role="button"
                      tabindex="0"
                      aria-label="${escAttr(u.acronym)} — ${escAttr(u.city)}, ${escAttr(u.country)}"
                    >
                      ${isSel ? `<circle class="map-pin-pulse" r="14" fill="none" stroke="${u.accentColor}" stroke-width="2" />` : ""}
                      <circle class="map-pin-halo" r="${isSel ? 8.5 : 6}" fill="${u.accentColor}" fill-opacity="0.32" />
                      <circle class="map-pin-core" r="${isSel ? 4.8 : 3.4}" fill="${u.accentColor}" stroke="#06101f" stroke-width="1.3" />
                      <g class="world-pin-label" transform="translate(8, -4)">
                        <text class="map-pin-acro" style="font-size:${isSel ? "9.5px" : "8px"};">${esc(u.acronym)}</text>
                        ${isSel ? `<text y="9" class="map-pin-city" style="font-size:7.5px;">${esc(u.city)}</text>` : ""}
                      </g>
                    </g>
                  `;
                })
                .join("")}
            </g>
          </svg>
        </div>
        <div class="small muted" style="margin-top:8px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
          <span>Clique em qualquer pin ou país para aproximar; arraste ou use a roda do mouse para explorar.</span>
          <span class="mono">${allUnis.length} universidades · ${distinctCountries} países · 6 continentes</span>
        </div>
      </section>

      <!-- Right: Selected Global University Card -->
      <aside class="card map-detail-card">
        <div>
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
            <span class="badge badge-in_progress" style="border-color:${selected.accentColor};color:${selected.accentColor};">${selected.flag} ${esc(selected.acronym)}</span>
            <span class="badge ${isExact ? "badge-completed" : "badge-available"}">
              ${isExact ? "✅ Engenharia Física (Nome Oficial)" : "⚖️ Curso Equivalente"}
            </span>
          </div>
          <div class="small muted" style="margin-top:4px;">${esc(selected.city)}, ${esc(selected.country)} · ${esc(selected.continent)}</div>
          <h2 style="margin:6px 0 3px;font-size:1.15rem;line-height:1.25;">${esc(selected.name)}</h2>
          <div class="small" style="color:var(--primary);font-weight:600;">${esc(selected.degreeName)}</div>
        </div>

        <div class="campus-gallery">
          <button type="button" class="campus-main-btn" id="world-open-lightbox" title="Clique para ampliar">
            <img class="campus-main-img ${activePhoto.isLogo || /-logo\./i.test(activePhoto.src || "") ? "photo-is-logo" : ""}" src="${escAttr(activePhoto.src)}" alt="${escAttr(activePhoto.caption)}" />
            <span class="campus-zoom-hint">🔍 Ampliar</span>
          </button>
          <div class="small muted" style="margin-top:5px;">
            <strong>${esc(activePhoto.caption)}</strong> · <span>${esc(activePhoto.credit)}</span>
          </div>
          ${
            selPhotos.length > 1
              ? `<div class="campus-thumbs">
                  ${selPhotos
                    .map(
                      (ph, idx) => `
                    <button type="button" class="campus-thumb-btn ${idx === activePhotoIdx ? "active" : ""}" data-world-photo="${idx}" title="${escAttr(ph.caption)}">
                      <img class="${ph.isLogo || /-logo\./i.test(ph.src || "") ? "photo-is-logo" : ""}" src="${escAttr(ph.src)}" alt="${escAttr(ph.caption)}" />
                    </button>
                  `
                    )
                    .join("")}
                </div>`
              : ""
          }
        </div>

        <div class="map-admission-box" style="margin-bottom:10px;border-left:3px solid ${isExact ? "var(--completed)" : "var(--available)"};">
          <strong style="font-size:0.86rem;">${isExact ? "✅ Nomenclatura Oficial Verificada" : "⚖️ Por que equivale a Engenharia Física?"}</strong>
          <p class="small muted" style="margin:5px 0 0;">${esc(selected.equivalenceNote || "")}</p>
        </div>

        <div class="map-mini-kpis">
          <div class="map-mini-kpi">
            <span class="small muted">Duração</span>
            <strong style="font-size:0.86rem;">${esc(selected.duration)}</strong>
          </div>
          <div class="map-mini-kpi">
            <span class="small muted">Idioma(s)</span>
            <strong style="font-size:0.82rem;">${esc(selected.languages)}</strong>
          </div>
          <div class="map-mini-kpi">
            <span class="small muted">Custo / Bolsas</span>
            <strong style="font-size:0.78rem;color:var(--completed);">${esc(selected.tuitionNote)}</strong>
          </div>
        </div>

        ${
          selected.courseDetails
            ? `<div style="margin:10px 0;">
                <div class="small muted" style="margin-bottom:4px;font-weight:600;">📚 Detalhes do curso e estrutura:</div>
                <p class="small muted" style="margin:0;">${esc(selected.courseDetails)}</p>
              </div>`
            : ""
        }

        <div style="margin:10px 0;">
          <div class="small muted" style="margin-bottom:6px;font-weight:600;">🔬 Áreas de destaque:</div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;">
            ${(selected.highlights || []).map((h) => `<span class="badge badge-in_progress">${esc(h)}</span>`).join("")}
          </div>
        </div>

        <div style="margin:10px 0 12px;">
          <div class="small muted" style="margin-bottom:6px;font-weight:600;">⚛️ Laboratórios e ecossistema parceiro:</div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;">
            ${(selected.partnerLabs || []).map((lab) => `<span class="datalog-scope-chip">${esc(lab)}</span>`).join("")}
          </div>
        </div>

        <div class="map-admission-box">
          <strong style="font-size:0.9rem;">✈️ Como Ingressar &amp; Mobilidade Internacional</strong>
          <p class="small muted" style="margin:6px 0 8px;">${esc(selected.admissionSummary)}</p>
          ${
            (selected.admissionSteps || []).length
              ? `<ol class="small muted" style="margin:0 0 12px;padding-left:18px;display:flex;flex-direction:column;gap:4px;">
                  ${selected.admissionSteps.map((st) => `<li>${esc(st)}</li>`).join("")}
                </ol>`
              : ""
          }
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            <a class="btn btn-primary btn-sm" href="${escAttr(selected.courseUrl)}" target="_blank" rel="noopener">🔗 Página do Curso ↗</a>
            <a class="btn btn-sm" href="${escAttr(selected.admissionUrl)}" target="_blank" rel="noopener">✈️ Portal de Ingresso ↗</a>
          </div>
          ${
            selected.id === "brasil-rede"
              ? `<button type="button" class="btn btn-sm btn-success" id="world-jump-br-detail" style="width:100%;margin-top:10px;">🗺️ Abrir Mapa Detalhado do Brasil (11 universidades)</button>`
              : ""
          }
        </div>
      </aside>
    </div>

    <!-- Bottom Global Directory Strip -->
    <section class="card" style="margin-top:16px;">
      <h3 class="card-title">
        <span>🌐 Universidades de Engenharia Física no Mundo (${filteredUnis.length})</span>
        <span class="small muted">Clique para aproximar na cidade no mapa mundi</span>
      </h3>
      <div class="map-univ-strip">
        ${filteredUnis
          .map(
            (u) => `
          <button type="button" class="map-univ-chip ${u.id === selected.id ? "active" : ""}" data-world-select="${escAttr(u.id)}">
            <span style="font-size:1.15rem;line-height:1;">${u.flag}</span>
            <span style="text-align:left;min-width:0;">
              <strong style="display:block;font-size:0.84rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(u.acronym)}</strong>
              <span class="small muted" style="font-size:0.73rem;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(u.city)}, ${esc(u.country)}</span>
            </span>
          </button>
        `
          )
          .join("")}
      </div>
    </section>
  `;

  const groupEl = container.querySelector("#world-map-group");
  const viewportEl = container.querySelector("#world-map-viewport");
  const zoomBadge = container.querySelector("#world-zoom-pct");

  function applyTransform(animate = false) {
    const t = ui.worldTransform;
    t.scale = Math.max(1, Math.min(6, t.scale));
    groupEl.style.transition = animate ? "transform 0.35s cubic-bezier(0.22, 1, 0.36, 1)" : "none";
    groupEl.style.transformOrigin = "0 0";
    groupEl.style.transform = `translate(${t.tx.toFixed(1)}px, ${t.ty.toFixed(1)}px) scale(${t.scale.toFixed(3)})`;
    if (zoomBadge) zoomBadge.textContent = `${Math.round(t.scale * 100)}%`;
  }

  function focusCoords(cx, cy, targetScale = 3.6) {
    const s = Math.max(1, Math.min(6, targetScale));
    ui.worldTransform = {
      scale: s,
      tx: proj.width / 2 - cx * s,
      ty: proj.height / 2 - cy * s,
    };
    applyTransform(true);
  }

  function resetView() {
    ui.worldTransform = { scale: 1, tx: 0, ty: 0 };
    applyTransform(true);
  }

  if (ui.worldPrevTransform) {
    const prev = ui.worldPrevTransform;
    ui.worldPrevTransform = null;
    groupEl.style.transition = "none";
    groupEl.style.transformOrigin = "0 0";
    groupEl.style.transform = `translate(${prev.tx.toFixed(1)}px, ${prev.ty.toFixed(1)}px) scale(${prev.scale.toFixed(3)})`;
    requestAnimationFrame(() => {
      requestAnimationFrame(() => applyTransform(true));
    });
  } else {
    applyTransform(false);
  }

  container.querySelector("#world-zoom-in").addEventListener("click", () => {
    const cur = ui.worldTransform;
    const nextScale = Math.min(6, cur.scale * 1.38);
    const ratio = nextScale / cur.scale;
    cur.tx = proj.width / 2 - (proj.width / 2 - cur.tx) * ratio;
    cur.ty = proj.height / 2 - (proj.height / 2 - cur.ty) * ratio;
    cur.scale = nextScale;
    applyTransform(true);
  });

  container.querySelector("#world-zoom-out").addEventListener("click", () => {
    const cur = ui.worldTransform;
    const nextScale = Math.max(1, cur.scale / 1.38);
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

  container.querySelector("#world-zoom-reset").addEventListener("click", resetView);
  container.querySelector("#world-zoom-selected").addEventListener("click", () => {
    const pos = projectPoint(proj, selected.lon, selected.lat);
    focusCoords(pos.x, pos.y, 3.6);
  });

  viewportEl.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const cur = ui.worldTransform;
      const factor = e.deltaY < 0 ? 1.18 : 0.85;
      const nextScale = Math.max(1, Math.min(6, cur.scale * factor));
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
    startTx = ui.worldTransform.tx;
    startTy = ui.worldTransform.ty;
    viewportEl.classList.add("panning");
  });

  window.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const rect = viewportEl.getBoundingClientRect();
    const scaleX = proj.width / Math.max(rect.width, 1);
    const scaleY = proj.height / Math.max(rect.height, 1);
    ui.worldTransform.tx = startTx + (e.clientX - startX) * scaleX;
    ui.worldTransform.ty = startTy + (e.clientY - startY) * scaleY;
    applyTransform(false);
  });

  window.addEventListener("pointerup", () => {
    if (!dragging) return;
    dragging = false;
    viewportEl.classList.remove("panning");
  });

  function selectAndZoom(uid) {
    const target = allUnis.find((u) => u.id === uid);
    if (!target) return;
    ui.worldPrevTransform = { ...ui.worldTransform };
    ui.worldSelectedId = target.id;
    ui.worldPhotoIdx = 0;
    const pos = projectPoint(proj, target.lon, target.lat);
    ui.worldTransform = {
      scale: 3.6,
      tx: proj.width / 2 - pos.x * 3.6,
      ty: proj.height / 2 - pos.y * 3.6,
    };
    rerender();
  }

  container.querySelectorAll("[data-world-pin]").forEach((pin) => {
    pin.addEventListener("click", (e) => {
      e.stopPropagation();
      selectAndZoom(pin.dataset.worldPin);
    });
    pin.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        selectAndZoom(pin.dataset.worldPin);
      }
    });
  });

  container.querySelectorAll("[data-iso]").forEach((pathEl) => {
    pathEl.addEventListener("click", () => {
      const iso = pathEl.dataset.iso;
      const match = allUnis.find((u) => u.iso === iso);
      if (match) selectAndZoom(match.id);
      else focusCoords(Number(pathEl.dataset.lx), Number(pathEl.dataset.ly), 2.5);
    });
  });

  container.querySelectorAll("[data-world-select]").forEach((btn) => {
    btn.addEventListener("click", () => selectAndZoom(btn.dataset.worldSelect));
  });

  container.querySelector("#world-quick-select").addEventListener("change", (e) => {
    selectAndZoom(e.target.value);
  });

  container.querySelectorAll("[data-world-continent]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextContinent = btn.dataset.worldContinent;
      ui.worldPrevTransform = { ...ui.worldTransform };
      ui.worldContinentFilter = nextContinent;
      if (nextContinent === "all") {
        ui.worldTransform = { scale: 1, tx: 0, ty: 0 };
      } else {
        const view = CONTINENT_VIEWS[nextContinent];
        if (view) {
          const pos = projectPoint(proj, view.lon, view.lat);
          ui.worldTransform = {
            scale: view.scale,
            tx: proj.width / 2 - pos.x * view.scale,
            ty: proj.height / 2 - pos.y * view.scale,
          };
        }
        const inRegion = allUnis.filter((u) => u.continent === nextContinent);
        if (inRegion.length && !inRegion.some((u) => u.id === ui.worldSelectedId)) {
          ui.worldSelectedId = inRegion[0].id;
          ui.worldPhotoIdx = 0;
        }
      }
      rerender();
    });
  });

  container.querySelectorAll("[data-world-match]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.worldMatchFilter = btn.dataset.worldMatch;
      rerender();
    });
  });

  container.querySelectorAll("[data-world-photo]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.worldPhotoIdx = Number(btn.dataset.worldPhoto) || 0;
      rerender();
    });
  });

  container.querySelector("#world-open-lightbox")?.addEventListener("click", () => {
    if (onOpenPhotoLightbox && activePhoto) {
      onOpenPhotoLightbox({
        src: activePhoto.src,
        university: `${selected.flag} ${selected.name}`,
        caption: activePhoto.caption,
        credit: activePhoto.credit,
      });
    }
  });

  container.querySelector("#world-go-brazil-btn").addEventListener("click", () => onNavigate("mapa"));
  container.querySelector("#world-jump-br-detail")?.addEventListener("click", () => onNavigate("mapa"));
}
