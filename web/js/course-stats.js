/**
 * EngFísica Brasil — National Courses Analytics, Alumni Destinations (Anonymized)
 * and Demographic Infographics (Pie + Bar Charts for Gender, Race/Color, Admission Type).
 * Pure SVG offline infographics — zero external chart libraries.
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

function fmtNum(n) {
  return Number(n || 0).toLocaleString("pt-BR");
}

function polarToCartesian(cx, cy, r, angleDeg) {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  };
}

function describeArcSlice(cx, cy, rOuter, rInner, startAngle, endAngle) {
  const sweep = Math.min(359.99, Math.max(0.1, endAngle - startAngle));
  const endA = startAngle + sweep;
  const startOuter = polarToCartesian(cx, cy, rOuter, endA);
  const endOuter = polarToCartesian(cx, cy, rOuter, startAngle);
  const startInner = polarToCartesian(cx, cy, rInner, endA);
  const endInner = polarToCartesian(cx, cy, rInner, startAngle);
  const largeArc = sweep > 180 ? 1 : 0;

  return [
    `M ${startOuter.x.toFixed(2)} ${startOuter.y.toFixed(2)}`,
    `A ${rOuter} ${rOuter} 0 ${largeArc} 0 ${endOuter.x.toFixed(2)} ${endOuter.y.toFixed(2)}`,
    `L ${endInner.x.toFixed(2)} ${endInner.y.toFixed(2)}`,
    `A ${rInner} ${rInner} 0 ${largeArc} 1 ${startInner.x.toFixed(2)} ${startInner.y.toFixed(2)}`,
    "Z",
  ].join(" ");
}

function renderPieChartCard({ title, subtitle, items, centerTop, centerBottom }) {
  const clean = (items || []).filter((it) => Number(it.count) > 0);
  const total = clean.reduce((acc, it) => acc + Number(it.count), 0) || 1;

  let cursor = 0;
  const slices = clean.map((it) => {
    const val = Number(it.count);
    const pct = (val / total) * 100;
    const start = cursor;
    const angle = (val / total) * 360;
    cursor += angle;
    return {
      ...it,
      val,
      pct,
      d: describeArcSlice(110, 110, 92, 54, start, cursor),
    };
  });

  return `
    <div class="card chart-card">
      <div class="chart-card-head">
        <h4>${esc(title)}</h4>
        ${subtitle ? `<span class="small muted">${esc(subtitle)}</span>` : ""}
      </div>
      <div class="pie-chart-wrap">
        <svg class="pie-svg" viewBox="0 0 220 220" width="204" height="204" role="img" aria-label="${escAttr(title)}">
          ${slices
            .map(
              (s) => `
            <path class="pie-slice" d="${s.d}" fill="${s.color}" stroke="rgba(8,13,26,0.55)" stroke-width="1.5">
              <title>${esc(s.label)}: ${fmtNum(s.val)} (${s.pct.toFixed(1)}%)</title>
            </path>
          `
            )
            .join("")}
          <text x="110" y="104" text-anchor="middle" class="pie-center-val">${esc(centerTop)}</text>
          <text x="110" y="123" text-anchor="middle" class="pie-center-sub">${esc(centerBottom)}</text>
        </svg>
        <ul class="pie-legend">
          ${slices
            .map(
              (s) => `
            <li>
              <span class="pie-swatch" style="background:${s.color}"></span>
              <span class="pie-lbl">${esc(s.label)}</span>
              <span class="pie-val mono">${fmtNum(s.val)} <em>(${s.pct.toFixed(1)}%)</em></span>
            </li>
          `
            )
            .join("")}
        </ul>
      </div>
    </div>
  `;
}

function renderBarChartCard({ title, subtitle, items }) {
  const clean = (items || []).slice();
  const total = clean.reduce((acc, it) => acc + Number(it.count || 0), 0) || 1;
  const maxVal = Math.max(...clean.map((it) => Number(it.count || 0)), 1);

  return `
    <div class="card chart-card">
      <div class="chart-card-head">
        <h4>${esc(title)}</h4>
        ${subtitle ? `<span class="small muted">${esc(subtitle)}</span>` : ""}
      </div>
      <div class="stats-bar-list">
        ${clean
          .map((it) => {
            const val = Number(it.count || 0);
            const pctTotal = (val / total) * 100;
            const widthPct = Math.max(val > 0 ? 4 : 0, (val / maxVal) * 100);
            return `
              <div class="bar-row">
                <div class="bar-head">
                  <span style="display:flex;align-items:center;gap:6px;">
                    <span class="pie-swatch" style="background:${it.color}"></span>
                    <span>${esc(it.label)}</span>
                  </span>
                  <span class="mono small"><strong>${fmtNum(val)}</strong> <span class="muted">(${pctTotal.toFixed(1)}%)</span></span>
                </div>
                <div class="bar-track" style="height:10px;">
                  <div class="bar-fill" style="width:${widthPct.toFixed(1)}%;background:${it.color};"></div>
                </div>
              </div>
            `;
          })
          .join("")}
      </div>
    </div>
  `;
}

function aggregateDimension(unis, dimKey) {
  const map = new Map();
  for (const u of unis) {
    for (const item of u.demographics?.[dimKey] || []) {
      const cur = map.get(item.label) || { label: item.label, count: 0, color: item.color };
      cur.count += Number(item.count || 0);
      map.set(item.label, cur);
    }
  }
  return Array.from(map.values()).sort((a, b) => b.count - a.count);
}

function aggregateEmployers(unis) {
  const map = new Map();
  for (const u of unis) {
    for (const emp of u.egressosEmpresas || []) {
      const key = emp.company;
      const cur = map.get(key) || {
        company: emp.company,
        sector: emp.sector,
        area: emp.area,
        universities: [],
      };
      if (!cur.universities.includes(u.acronym)) {
        cur.universities.push(u.acronym);
      }
      map.set(key, cur);
    }
  }
  return Array.from(map.values()).sort((a, b) => b.universities.length - a.universities.length || a.company.localeCompare(b.company));
}

export function renderCourseStatsView(container, ctx) {
  const { courseStats, ui, onNavigate, rerender } = ctx;
  if (!courseStats?.universities?.length) {
    container.innerHTML = `<div class="card"><p class="muted">Carregando dados dos cursos...</p></div>`;
    return;
  }

  const allUnis = courseStats.universities;
  const filterId = ui.statsUniversityFilter || "all";
  const selectedUni = filterId === "all" ? null : allUnis.find((u) => u.id === filterId) || null;
  const scopeUnis = selectedUni ? [selectedUni] : allUnis;

  const totals = scopeUnis.reduce(
    (acc, u) => {
      acc.vagasAnuais += u.vagasAnuais;
      acc.ingressosAnuais += u.metrics.ingressosAnuais;
      acc.ingressosHistorico += u.metrics.ingressosHistorico;
      acc.ativos += u.metrics.ativos;
      acc.egressosTotal += u.metrics.egressosTotal;
      acc.egressosAnualMedio += u.metrics.egressosAnualMedio;
      return acc;
    },
    { vagasAnuais: 0, ingressosAnuais: 0, ingressosHistorico: 0, ativos: 0, egressosTotal: 0, egressosAnualMedio: 0 }
  );

  const taxaConclusao = totals.ingressosHistorico
    ? ((totals.egressosTotal / totals.ingressosHistorico) * 100).toFixed(1)
    : "0.0";

  // Pie infographic: Ingresso vs Egresso (and flow breakdown)
  const outrosFluxos = Math.max(0, totals.ingressosHistorico - totals.egressosTotal - totals.ativos);
  const flowPieItems = [
    { label: "Egressos (Formados)", count: totals.egressosTotal, color: "#10b981" },
    { label: "Estudantes Ativos no Curso", count: totals.ativos, color: "#38bdf8" },
    { label: "Outros fluxos / Evasão / Transf.", count: outrosFluxos, color: "#64748b" },
  ];

  const ratioDirectPie = [
    { label: "Ingressos Históricos (Total)", count: totals.ingressosHistorico, color: "#818cf8" },
    { label: "Egressos Formados (Total)", count: totals.egressosTotal, color: "#10b981" },
  ];

  const generoItems = aggregateDimension(scopeUnis, "genero");
  const corRacaItems = aggregateDimension(scopeUnis, "corRaca");
  const tipoIngressoItems = aggregateDimension(scopeUnis, "tipoIngresso");

  const allEmployers = aggregateEmployers(scopeUnis);
  const sectors = ["all", ...Array.from(new Set(allEmployers.map((e) => e.sector)))];
  const activeSector = sectors.includes(ui.statsEmployerSector) ? ui.statsEmployerSector : "all";
  const visibleEmployers =
    activeSector === "all" ? allEmployers : allEmployers.filter((e) => e.sector === activeSector);

  const scopeTitle = selectedUni
    ? `${selectedUni.acronym} — ${selectedUni.name} (${selectedUni.city}/${selectedUni.state})`
    : `Brasil — Consolidado das ${allUnis.length} Universidades Públicas de Engenharia Física`;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">📈 Dados, Egressos &amp; Demografia dos Cursos</h1>
        <p class="page-subtitle">${esc(scopeTitle)}</p>
      </div>
      <div class="header-actions">
        <button type="button" class="btn" id="stats-go-map-btn">🗺️ Ver no Mapa do Brasil</button>
      </div>
    </div>

    <!-- University Filter Bar -->
    <div class="card" style="padding:14px;margin-bottom:16px;">
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:10px;">
        <strong style="font-size:0.9rem;">Filtrar por curso / universidade:</strong>
        <select id="stats-univ-select" class="select" style="max-width:340px;" aria-label="Selecionar universidade">
          <option value="all" ${filterId === "all" ? "selected" : ""}>🇧🇷 Todos os 11 Cursos (Consolidado Brasil)</option>
          ${allUnis
            .map(
              (u) =>
                `<option value="${escAttr(u.id)}" ${filterId === u.id ? "selected" : ""}>${esc(u.acronym)} — ${esc(u.city)}/${esc(u.state)} (desde ${u.foundedYear})</option>`
            )
            .join("")}
        </select>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">
        <button type="button" class="chip ${filterId === "all" ? "active" : ""}" data-stats-univ="all">🇧🇷 Brasil (${allUnis.length})</button>
        ${allUnis
          .map(
            (u) =>
              `<button type="button" class="chip ${filterId === u.id ? "active" : ""}" data-stats-univ="${escAttr(u.id)}">${esc(u.acronym)}</button>`
          )
          .join("")}
      </div>
    </div>

    <!-- Main KPIs -->
    <div class="kpi-grid stats-kpi-4" style="margin-bottom:18px;">
      <div class="kpi-card">
        <span class="small muted">Ingressantes (Histórico)</span>
        <div class="kpi-value" style="color:var(--accent);">${fmtNum(totals.ingressosHistorico)}</div>
        <span class="small muted">~${fmtNum(totals.ingressosAnuais)} ingressos/ano (${fmtNum(totals.vagasAnuais)} vagas)</span>
      </div>
      <div class="kpi-card">
        <span class="small muted">Estudantes Ativos</span>
        <div class="kpi-value" style="color:var(--primary);">${fmtNum(totals.ativos)}</div>
        <span class="small muted">Matriculados atualmente</span>
      </div>
      <div class="kpi-card">
        <span class="small muted">Formados (Egressos)</span>
        <div class="kpi-value" style="color:var(--completed);">${fmtNum(totals.egressosTotal)}</div>
        <span class="small muted">~${fmtNum(totals.egressosAnualMedio)} formandos/ano em média</span>
      </div>
      <div class="kpi-card">
        <span class="small muted">Relação Egresso / Ingresso</span>
        <div class="kpi-value" style="color:var(--available);">${taxaConclusao}%</div>
        <span class="small muted">${fmtNum(totals.egressosTotal)} formados de ${fmtNum(totals.ingressosHistorico)} ingressos</span>
      </div>
    </div>

    <!-- Ingresso vs Egresso Pie Infographics -->
    <section style="margin-bottom:20px;">
      <h2 class="section-heading" style="margin-bottom:12px;">Relação Ingresso × Egresso e Fluxo Acadêmico</h2>
      <div class="dual-chart-grid">
        ${renderPieChartCard({
          title: "Infográfico de Pizza — Composição dos Ingressos",
          subtitle: "Distribuição histórica: Egressos, Ativos e Outros fluxos",
          items: flowPieItems,
          centerTop: `${taxaConclusao}%`,
          centerBottom: "egressos",
        })}
        ${renderPieChartCard({
          title: "Infográfico de Pizza — Quantidade Ingresso vs. Egresso",
          subtitle: "Proporção direta entre ingressantes e formados",
          items: ratioDirectPie,
          centerTop: fmtNum(totals.egressosTotal),
          centerBottom: "formados",
        })}
      </div>
    </section>

    <!-- Anonymized Alumni Employers -->
    <section class="card" style="margin-bottom:20px;">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;">
        <div>
          <h3 class="card-title" style="margin:0;">🏢 Onde atuam os egressos (Empresas e Instituições)</h3>
          <p class="small muted" style="margin:4px 0 0;">Dados agregados de atuação profissional — <strong>sem nomes de pessoas</strong>, exibindo apenas empresas, centros de pesquisa e setores.</p>
        </div>
        <span class="badge badge-completed">🔒 100% Anônimo (sem nomes)</span>
      </div>

      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;">
        ${sectors
          .map(
            (sec) =>
              `<button type="button" class="chip ${activeSector === sec ? "active" : ""}" data-emp-sector="${escAttr(sec)}">${
                sec === "all" ? `Todos os setores (${allEmployers.length})` : esc(sec)
              }</button>`
          )
          .join("")}
      </div>

      <div class="employer-grid">
        ${visibleEmployers
          .map(
            (emp) => `
          <div class="employer-card">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
              <strong>${esc(emp.company)}</strong>
              <span class="badge badge-in_progress" style="font-size:0.68rem;">${esc(emp.sector)}</span>
            </div>
            <div class="small muted" style="margin-top:4px;">${esc(emp.area)}</div>
            <div class="small muted" style="margin-top:6px;font-size:0.72rem;">Egressos: ${emp.universities.map((a) => `<span class="mono">${esc(a)}</span>`).join(" · ")}</div>
          </div>
        `
          )
          .join("")}
      </div>
    </section>

    <!-- Demographic Section 1: Gênero (Bar + Pie) -->
    <section style="margin-bottom:20px;">
      <h2 class="section-heading" style="margin-bottom:12px;">Perfil por Gênero (Barra e Pizza)</h2>
      <div class="dual-chart-grid">
        ${renderBarChartCard({
          title: "Gráfico de Barra — Gênero",
          subtitle: selectedUni ? selectedUni.acronym : "Todas as 11 universidades",
          items: generoItems,
        })}
        ${renderPieChartCard({
          title: "Gráfico de Pizza — Gênero",
          subtitle: `Base: ${fmtNum(totals.ativos)} estudantes ativos`,
          items: generoItems,
          centerTop: fmtNum(totals.ativos),
          centerBottom: "ativos",
        })}
      </div>
    </section>

    <!-- Demographic Section 2: Cor / Raça (Bar + Pie) -->
    <section style="margin-bottom:20px;">
      <h2 class="section-heading" style="margin-bottom:12px;">Perfil por Cor / Raça — Classificação IBGE/INEP (Barra e Pizza)</h2>
      <div class="dual-chart-grid">
        ${renderBarChartCard({
          title: "Gráfico de Barra — Cor / Raça",
          subtitle: selectedUni ? selectedUni.acronym : "Todas as 11 universidades",
          items: corRacaItems,
        })}
        ${renderPieChartCard({
          title: "Gráfico de Pizza — Cor / Raça",
          subtitle: `Base: ${fmtNum(totals.ativos)} estudantes ativos`,
          items: corRacaItems,
          centerTop: fmtNum(totals.ativos),
          centerBottom: "ativos",
        })}
      </div>
    </section>

    <!-- Demographic Section 3: Tipo de Ingresso / Modalidade (Bar + Pie) -->
    <section style="margin-bottom:20px;">
      <h2 class="section-heading" style="margin-bottom:12px;">Perfil por Tipo de Ingresso / Modalidade (Barra e Pizza)</h2>
      <div class="dual-chart-grid">
        ${renderBarChartCard({
          title: "Gráfico de Barra — Tipo de Ingresso e Cotas",
          subtitle: selectedUni ? selectedUni.acronym : "Todas as 11 universidades",
          items: tipoIngressoItems,
        })}
        ${renderPieChartCard({
          title: "Gráfico de Pizza — Tipo de Ingresso e Cotas",
          subtitle: `Base: ${fmtNum(totals.ativos)} estudantes ativos`,
          items: tipoIngressoItems,
          centerTop: fmtNum(totals.ativos),
          centerBottom: "ativos",
        })}
      </div>
    </section>

    <!-- Comparative Table Across All 11 Universities -->
    <section class="card" style="margin-bottom:16px;">
      <h3 class="card-title">
        <span>🏛️ Comparativo Completo — Todas as 11 Universidades</span>
        <span class="small muted">Clique em uma universidade para filtrar todos os gráficos acima</span>
      </h3>
      <div class="stats-table-wrap">
        <table class="stats-table">
          <thead>
            <tr>
              <th>Universidade</th>
              <th>Cidade/UF</th>
              <th>Início</th>
              <th>Vagas/ano</th>
              <th>Ingressos Hist.</th>
              <th>Ativos</th>
              <th>Egressos</th>
              <th>Egresso/Ingresso</th>
              <th>Ação</th>
            </tr>
          </thead>
          <tbody>
            ${allUnis
              .map((u) => {
                const rate = u.metrics.ingressosHistorico
                  ? ((u.metrics.egressosTotal / u.metrics.ingressosHistorico) * 100).toFixed(1)
                  : "0.0";
                const isSel = filterId === u.id;
                return `
                  <tr class="${isSel ? "active-row" : ""}">
                    <td><strong>${esc(u.acronym)}</strong><div class="small muted">${esc(u.name)}</div></td>
                    <td>${esc(u.city)}/${esc(u.state)}</td>
                    <td class="mono">${u.foundedYear}</td>
                    <td class="mono">${u.vagasAnuais}</td>
                    <td class="mono">${fmtNum(u.metrics.ingressosHistorico)}</td>
                    <td class="mono" style="color:var(--primary);font-weight:600;">${fmtNum(u.metrics.ativos)}</td>
                    <td class="mono" style="color:var(--completed);font-weight:600;">${fmtNum(u.metrics.egressosTotal)}</td>
                    <td class="mono">${rate}%</td>
                    <td>
                      <button type="button" class="btn btn-sm" data-stats-univ="${escAttr(u.id)}">${isSel ? "✓ Filtrado" : "Analisar"}</button>
                    </td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      </div>
    </section>

    <div class="card" style="padding:13px 16px;">
      <p class="small muted" style="margin:0;">
        <strong>ℹ️ Nota metodológica e fontes:</strong> ${esc(courseStats.metadata?.methodology || "")}
        Consulte também os microdados oficiais no <a href="https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior" target="_blank" rel="noopener">Censo da Educação Superior (INEP/MEC)</a> e no <a href="https://emec.mec.gov.br/" target="_blank" rel="noopener">e-MEC</a>.
      </p>
    </div>
  `;

  container.querySelector("#stats-univ-select").addEventListener("change", (e) => {
    ui.statsUniversityFilter = e.target.value;
    rerender();
  });

  container.querySelectorAll("[data-stats-univ]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.statsUniversityFilter = btn.dataset.statsUniv;
      rerender();
    });
  });

  container.querySelectorAll("[data-emp-sector]").forEach((btn) => {
    btn.addEventListener("click", () => {
      ui.statsEmployerSector = btn.dataset.empSector;
      rerender();
    });
  });

  container.querySelector("#stats-go-map-btn").addEventListener("click", () => {
    if (selectedUni) ui.mapSelectedId = selectedUni.id;
    onNavigate("mapa");
  });
}
