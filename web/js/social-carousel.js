/**
 * EngFísica Brasil — Carrosséis de Vídeos do YouTube e Posts do Instagram (@brunohdmacedo)
 * 100% offline-first no carregamento inicial (miniaturas e cards em ./assets/social/);
 * player do YouTube (youtube-nocookie.com) carregado estritamente sob demanda ao clicar em "Assistir".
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

function formatDatePt(iso) {
  if (!iso || iso.length < 10) return "";
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

export function renderSocialCarouselsHtml(socialFeed) {
  const yt = socialFeed?.youtube || {
    channelName: "Bruno Macedo",
    handle: "@brunohdmacedo",
    url: "https://www.youtube.com/@brunohdmacedo",
    videos: [],
  };
  const ig = socialFeed?.instagram || {
    handle: "@brunohdmacedo",
    displayName: "Bruno H. D. Macedo",
    url: "https://www.instagram.com/brunohdmacedo/",
    avatar: "./icons/autor.png",
    posts: [],
  };

  const ytCards = (yt.videos || [])
    .map(
      (v) => `
      <article class="card social-yt-card">
        <button type="button" class="social-yt-thumb-btn" data-watch-yt="${escAttr(v.id)}" title="Assistir vídeo: ${escAttr(v.title)}">
          <img class="social-yt-thumb" src="${escAttr(v.thumbnail)}" alt="${escAttr(v.title)}" loading="lazy" />
          <span class="social-yt-play" aria-hidden="true">▶</span>
          ${v.publishedAt ? `<span class="social-yt-date mono">${esc(formatDatePt(v.publishedAt))}</span>` : ""}
        </button>
        <div class="social-card-body">
          <h4 class="social-card-title">${esc(v.title)}</h4>
          <div class="social-card-actions">
            <button type="button" class="btn btn-primary btn-sm" data-watch-yt="${escAttr(v.id)}">▶ Assistir</button>
            <a href="${escAttr(v.url)}" target="_blank" rel="noopener" class="btn btn-sm">YouTube ↗</a>
          </div>
        </div>
      </article>
    `
    )
    .join("");

  const igCards = (ig.posts || [])
    .map(
      (p) => `
      <article class="card social-ig-card">
        <div class="social-ig-head">
          <img class="social-ig-avatar" src="${escAttr(ig.avatar || "./icons/autor.png")}" alt="${escAttr(ig.handle)}" width="28" height="28" loading="lazy" />
          <div style="min-width:0;flex:1;">
            <div style="font-weight:700;font-size:0.82rem;line-height:1.15;">${esc(ig.handle)}</div>
            <div class="small muted" style="font-size:0.7rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(p.tag || "")}</div>
          </div>
          <span aria-hidden="true" style="font-size:1rem;">${p.icon || "📸"}</span>
        </div>
        <button type="button" class="social-ig-img-wrap" data-open-ig="${escAttr(p.id)}" title="Abrir embed oficial de ${escAttr(ig.handle)}">
          <img class="social-ig-img" src="${escAttr(p.image)}" alt="${escAttr(p.title)}" loading="lazy" />
          <span class="social-ig-badge">${p.kind === "reel" ? "🎬 Reel" : "📸 Post"}</span>
        </button>
        <div class="social-card-body">
          <p class="small muted social-ig-caption">${esc(p.caption)}</p>
          <div class="small mono" style="color:var(--primary);font-size:0.72rem;margin-top:4px;">${esc(p.hashtags || "")}</div>
          <div class="social-card-actions" style="margin-top:8px;">
            <button type="button" class="btn btn-primary btn-sm" data-open-ig="${escAttr(p.id)}">📸 Ver Embed</button>
            <a href="${escAttr(p.url || ig.url)}" target="_blank" rel="noopener" class="btn btn-sm">Instagram ↗</a>
          </div>
        </div>
      </article>
    `
    )
    .join("");

  return `
    <section class="site-section" id="comunidade" aria-label="YouTube e Instagram de Bruno H. D. Macedo">
      <div class="section-head">
        <h2 class="section-heading">📺 YouTube &amp; 📸 Instagram — ${esc(yt.handle)}</h2>
        <p class="muted" style="margin:6px 0 0;">Acompanhe StudyVlogs de Engenharia Física na UNILA, simulações científicas, mestrado PPGFISA e novidades dos projetos abertos.</p>
      </div>

      <!-- Carrossel 1: Canal do YouTube -->
      <div class="social-hub-block">
        <div class="social-hub-head">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span class="badge" style="background:rgba(239,68,68,0.16);border-color:rgba(239,68,68,0.5);color:#f87171;">▶ YouTube</span>
            <strong>${esc(yt.channelName)} (${esc(yt.handle)})</strong>
            <span class="small muted">${(yt.videos || []).length} vídeos recentes</span>
          </div>
          <div class="social-carousel-controls">
            <button type="button" class="btn btn-sm" data-carousel-prev="yt-carousel-track" aria-label="Vídeos anteriores">‹</button>
            <button type="button" class="btn btn-sm" data-carousel-next="yt-carousel-track" aria-label="Próximos vídeos">›</button>
            <a href="${escAttr(yt.url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Inscrever-se no YouTube →</a>
          </div>
        </div>
        <div class="social-carousel-track" id="yt-carousel-track" tabindex="0" aria-label="Carrossel de vídeos do YouTube">
          ${ytCards || `<div class="card"><p class="small muted" style="margin:0;">Acesse <a href="${escAttr(yt.url)}" target="_blank" rel="noopener">${esc(yt.url)}</a> para ver os vídeos.</p></div>`}
        </div>
      </div>

      <!-- Carrossel 2: Instagram @brunohdmacedo -->
      <div class="social-hub-block" style="margin-top:22px;">
        <div class="social-hub-head">
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <span class="badge" style="background:rgba(236,72,153,0.16);border-color:rgba(236,72,153,0.5);color:#f472b6;">📸 Instagram</span>
            <strong>${esc(ig.handle)}</strong>
            <span class="small muted">${(ig.posts || []).length} publicações reais · Embed oficial</span>
          </div>
          <div class="social-carousel-controls">
            <button type="button" class="btn btn-sm" data-carousel-prev="ig-carousel-track" aria-label="Posts anteriores">‹</button>
            <button type="button" class="btn btn-sm" data-carousel-next="ig-carousel-track" aria-label="Próximos posts">›</button>
            <a href="${escAttr(ig.url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Seguir ${esc(ig.handle)} →</a>
          </div>
        </div>
        <div class="social-carousel-track" id="ig-carousel-track" tabindex="0" aria-label="Carrossel de posts do Instagram">
          ${igCards}
        </div>
      </div>
    </section>
  `;
}

export function bindSocialCarousels(container, { socialFeed, onOpenVideo, onOpenInstagram } = {}) {
  if (!container) return;

  const scrollTrack = (trackId, dir) => {
    const track = container.querySelector(`#${trackId}`);
    if (!track) return;
    const step = Math.max(260, Math.round(track.clientWidth * 0.78));
    track.scrollBy({ left: dir * step, behavior: "smooth" });
  };

  container.querySelectorAll("[data-carousel-prev]").forEach((btn) => {
    btn.addEventListener("click", () => scrollTrack(btn.dataset.carouselPrev, -1));
  });
  container.querySelectorAll("[data-carousel-next]").forEach((btn) => {
    btn.addEventListener("click", () => scrollTrack(btn.dataset.carouselNext, 1));
  });

  const videos = socialFeed?.youtube?.videos || [];
  container.querySelectorAll("[data-watch-yt]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const vid = videos.find((v) => v.id === btn.dataset.watchYt);
      if (vid && onOpenVideo) onOpenVideo(vid);
    });
  });

  const posts = socialFeed?.instagram?.posts || [];
  container.querySelectorAll("[data-open-ig]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const post = posts.find((p) => p.id === btn.dataset.openIg);
      if (post && onOpenInstagram) onOpenInstagram(post);
    });
  });
}
