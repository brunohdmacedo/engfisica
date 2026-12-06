/**
 * EngFísica Brasil — Interactive Engineering Physics Background Canvas
 * Renders oscilloscope blueprint grid, coupled EM/quantum wave packets,
 * 3D-projected atomic orbitals, crystal lattice dipole network, floating
 * authentic equations, and interactive diffraction ripples on click.
 * 100% offline, zero external dependencies.
 */

const STORAGE_KEY = "engfisica_bg_mode";
const VALID_MODES = ["dynamic", "subtle", "off"];

const EQUATIONS = [
  "iℏ ∂ψ/∂t = Ĥψ",
  "∇ × E = −∂B/∂t",
  "∇ · E = ρ / ε₀",
  "E = ℏω = hc / λ",
  "F = q(E + v × B)",
  "Δx · Δp ≥ ℏ / 2",
  "dS ≥ δQ / T",
  "n₁ sin θ₁ = n₂ sin θ₂",
  "I = I₀(e^(qV/kT) − 1)",
  "σ = E · ε",
];

function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function getPalette(theme, intensity) {
  const isLight = theme === "light";
  const scale = (a) => clamp(a * intensity, 0, 1);

  if (isLight) {
    return {
      isLight: true,
      cyan: (a) => `rgba(2, 132, 199, ${scale(a).toFixed(3)})`,
      indigo: (a) => `rgba(79, 70, 229, ${scale(a).toFixed(3)})`,
      emerald: (a) => `rgba(5, 150, 105, ${scale(a).toFixed(3)})`,
      grid: (a) => `rgba(51, 65, 85, ${scale(a).toFixed(3)})`,
      text: (a) => `rgba(15, 23, 42, ${scale(a * 0.82).toFixed(3)})`,
    };
  }
  return {
    isLight: false,
    cyan: (a) => `rgba(56, 189, 248, ${scale(a).toFixed(3)})`,
    indigo: (a) => `rgba(129, 140, 248, ${scale(a).toFixed(3)})`,
    emerald: (a) => `rgba(16, 185, 129, ${scale(a).toFixed(3)})`,
    grid: (a) => `rgba(148, 163, 184, ${scale(a).toFixed(3)})`,
    text: (a) => `rgba(203, 213, 225, ${scale(a).toFixed(3)})`,
  };
}

export function initPhysicsBackground(canvasEl) {
  if (!canvasEl || !canvasEl.getContext) {
    return {
      setMode() {},
      getMode() { return "off"; },
      setTheme() {},
      cycleMode() { return "off"; },
      destroy() {},
    };
  }

  const ctx = canvasEl.getContext("2d", { alpha: true });
  const prefersReduced =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let savedMode = null;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (VALID_MODES.includes(raw)) savedMode = raw;
  } catch {
    savedMode = null;
  }

  let mode = savedMode || (prefersReduced ? "subtle" : "dynamic");
  let theme = document.documentElement.getAttribute("data-theme") || "dark";
  document.documentElement.setAttribute("data-bg", mode);

  let width = 0;
  let height = 0;
  let dpr = 1;
  let rafId = null;
  let destroyed = false;
  let simTime = 0;
  let lastFrameTs = 0;

  const pointer = {
    x: 0,
    y: 0,
    active: false,
    smoothX: 0,
    smoothY: 0,
  };

  let particles = [];
  let eqSprites = [];
  const ripples = [];

  function initParticles() {
    const targetCount = width >= 900 ? 32 : 18;
    const prev = particles;
    particles = [];
    for (let i = 0; i < targetCount; i += 1) {
      if (prev[i]) {
        prev[i].x = clamp(prev[i].x, 0, width);
        prev[i].y = clamp(prev[i].y, 0, height);
        particles.push(prev[i]);
      } else {
        const angle = (i * 2.39996) % (Math.PI * 2);
        const speed = 10 + (i % 5) * 3.5;
        particles.push({
          x: ((i * 197.3) % Math.max(width, 320)),
          y: ((i * 131.7) % Math.max(height, 320)),
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed,
          r: i % 4 === 0 ? 2.4 : 1.65,
          charge: i % 3 === 0 ? 1 : i % 3 === 1 ? -1 : 0,
        });
      }
    }
  }

  function initEquations() {
    const anchors = [
      [0.09, 0.14],
      [0.34, 0.09],
      [0.64, 0.12],
      [0.86, 0.36],
      [0.14, 0.44],
      [0.47, 0.48],
      [0.77, 0.66],
      [0.11, 0.86],
      [0.43, 0.89],
      [0.71, 0.90],
    ];
    eqSprites = EQUATIONS.map((formula, idx) => {
      const [ax, ay] = anchors[idx % anchors.length];
      return {
        formula,
        ax,
        ay,
        phase: idx * 0.92,
        ampX: 10 + (idx % 4) * 5,
        ampY: 6 + (idx % 3) * 4,
        depth: 0.45 + (idx % 4) * 0.18,
        accentIdx: idx % 3,
      };
    });
  }

  function resize() {
    width = window.innerWidth || document.documentElement.clientWidth || 1280;
    height = window.innerHeight || document.documentElement.clientHeight || 720;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvasEl.width = Math.max(1, Math.floor(width * dpr));
    canvasEl.height = Math.max(1, Math.floor(height * dpr));
    canvasEl.style.width = `${width}px`;
    canvasEl.style.height = `${height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    if (!pointer.active) {
      pointer.x = width * 0.52;
      pointer.y = height * 0.45;
      pointer.smoothX = pointer.x;
      pointer.smoothY = pointer.y;
    }
    initParticles();
    if (!eqSprites.length) initEquations();
  }

  function drawGrid(pal) {
    const step = 56;
    ctx.lineWidth = 1;
    ctx.strokeStyle = pal.grid(0.055);
    ctx.beginPath();
    for (let x = 0; x <= width; x += step) {
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, height);
    }
    for (let y = 0; y <= height; y += step) {
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(width, y + 0.5);
    }
    ctx.stroke();

    // Oscilloscope reticles (+) every 224px
    const major = step * 4;
    ctx.strokeStyle = pal.cyan(0.16);
    ctx.beginPath();
    for (let x = major; x < width; x += major) {
      for (let y = major; y < height; y += major) {
        ctx.moveTo(x - 4, y + 0.5);
        ctx.lineTo(x + 5, y + 0.5);
        ctx.moveTo(x + 0.5, y - 4);
        ctx.lineTo(x + 0.5, y + 5);
      }
    }
    ctx.stroke();

    // Subtle calibration ticks along left & bottom edges
    ctx.strokeStyle = pal.grid(0.14);
    ctx.beginPath();
    for (let y = 28; y < height; y += 28) {
      const len = y % 112 === 0 ? 9 : 4;
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(len, y + 0.5);
    }
    for (let x = 28; x < width; x += 28) {
      const len = x % 112 === 0 ? 9 : 4;
      ctx.moveTo(x + 0.5, height);
      ctx.lineTo(x + 0.5, height - len);
    }
    ctx.stroke();
  }

  function drawWaves(pal, t) {
    const px = pointer.smoothX;
    const py = pointer.smoothY;
    const baseStep = width >= 900 ? 10 : 14;

    const specs = [
      {
        yRatio: 0.34,
        amp: Math.min(34, height * 0.055),
        k: 0.011,
        omega: 1.45,
        phase: 0,
        stroke: pal.cyan(0.26),
        width: 1.6,
        envCenter: (t * 0.08) % 1,
        envSigma: 0.34,
      },
      {
        yRatio: 0.58,
        amp: Math.min(30, height * 0.048),
        k: 0.014,
        omega: -1.15,
        phase: 1.8,
        stroke: pal.indigo(0.24),
        width: 1.45,
        envCenter: (1 - ((t * 0.06) % 1)),
        envSigma: 0.36,
      },
      {
        yRatio: 0.79,
        amp: Math.min(20, height * 0.032),
        k: 0.021,
        omega: 2.05,
        phase: 3.1,
        stroke: pal.emerald(0.18),
        width: 1.25,
        envCenter: 0.5,
        envSigma: 0.45,
      },
    ];

    for (const w of specs) {
      const baseY = height * w.yRatio;
      ctx.beginPath();
      ctx.lineWidth = w.width;
      ctx.strokeStyle = w.stroke;

      for (let x = 0; x <= width + baseStep; x += baseStep) {
        const nx = x / Math.max(width, 1);
        const packet = Math.exp(-Math.pow((nx - w.envCenter) / w.envSigma, 2) * 0.85);
        const carrier = Math.sin(x * w.k - t * w.omega + w.phase);
        const harmonic = 0.35 * Math.sin(x * w.k * 2.1 + t * w.omega * 0.7);

        let cursorRipple = 0;
        if (pointer.active) {
          const dx = x - px;
          const dy = baseY - py;
          const dist2 = dx * dx + dy * dy;
          if (dist2 < 62500) {
            const dist = Math.sqrt(dist2);
            cursorRipple = Math.sin(dist * 0.09 - t * 4.5) * Math.exp(-dist / 120) * 14;
          }
        }

        const y = baseY + (carrier + harmonic) * w.amp * (0.35 + 0.65 * packet) + cursorRipple;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
  }

  function drawOrbitals(pal, t) {
    const orbitals = [
      { cx: width * 0.84, cy: height * 0.22, rx: Math.min(92, width * 0.13), speed: 0.65, color: pal.cyan },
      { cx: width * 0.16, cy: height * 0.78, rx: Math.min(84, width * 0.12), speed: -0.52, color: pal.indigo },
    ];
    if (width > 1100) {
      orbitals.push({ cx: width * 0.48, cy: height * 0.16, rx: 64, speed: 0.44, color: pal.emerald });
    }

    const pxShift = pointer.active ? (pointer.smoothX - width * 0.5) * 0.015 : 0;
    const pyShift = pointer.active ? (pointer.smoothY - height * 0.5) * 0.015 : 0;

    for (const orb of orbitals) {
      const cx = orb.cx + pxShift;
      const cy = orb.cy + pyShift;
      const ry = orb.rx * 0.36;

      // Glowing nucleus
      const grad = ctx.createRadialGradient(cx, cy, 1, cx, cy, orb.rx * 0.35);
      grad.addColorStop(0, orb.color(0.32));
      grad.addColorStop(1, orb.color(0));
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, orb.rx * 0.35, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = orb.color(0.5);
      ctx.beginPath();
      ctx.arc(cx, cy, 3.2, 0, Math.PI * 2);
      ctx.fill();

      // 3 tilted orbital rings + electrons
      for (let i = 0; i < 3; i += 1) {
        const tilt = (i * Math.PI) / 3 + t * 0.08 * orb.speed;
        const theta = t * orb.speed * (1.2 + i * 0.28) + i * 2.1;

        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(tilt);

        ctx.strokeStyle = orb.color(0.16);
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.ellipse(0, 0, orb.rx, ry, 0, 0, Math.PI * 2);
        ctx.stroke();

        // Fading electron trail arc
        ctx.strokeStyle = orb.color(0.42);
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.ellipse(0, 0, orb.rx, ry, 0, theta - 0.55, theta);
        ctx.stroke();

        const ex = Math.cos(theta) * orb.rx;
        const ey = Math.sin(theta) * ry;
        ctx.fillStyle = orb.color(0.75);
        ctx.beginPath();
        ctx.arc(ex, ey, 2.7, 0, Math.PI * 2);
        ctx.fill();

        ctx.restore();
      }
    }
  }

  function updateAndDrawLattice(pal, dt, speedScale) {
    const linkDist = 135;
    const pointerDist = 160;
    const n = particles.length;

    if (dt > 0) {
      for (let i = 0; i < n; i += 1) {
        const p = particles[i];
        p.x += p.vx * dt * speedScale;
        p.y += p.vy * dt * speedScale;

        if (p.x < -12) p.x = width + 12;
        else if (p.x > width + 12) p.x = -12;
        if (p.y < -12) p.y = height + 12;
        else if (p.y > height + 12) p.y = -12;

        if (pointer.active) {
          const dx = pointer.smoothX - p.x;
          const dy = pointer.smoothY - p.y;
          const d2 = dx * dx + dy * dy;
          if (d2 > 25 && d2 < 28900) {
            const d = Math.sqrt(d2);
            const force = ((170 - d) / 170) * 28 * dt * speedScale;
            p.x += (dx / d) * force * 0.45;
            p.y += (dy / d) * force * 0.45;
          }
        }
      }
    }

    ctx.lineWidth = 1;
    for (let i = 0; i < n; i += 1) {
      const a = particles[i];
      for (let j = i + 1; j < n; j += 1) {
        const b = particles[j];
        const dx = a.x - b.x;
        const dy = a.y - b.y;
        const d2 = dx * dx + dy * dy;
        if (d2 < linkDist * linkDist) {
          const alpha = (1 - Math.sqrt(d2) / linkDist) * 0.22;
          ctx.strokeStyle = (i + j) % 2 === 0 ? pal.cyan(alpha) : pal.indigo(alpha);
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }

      if (pointer.active) {
        const dx = a.x - pointer.smoothX;
        const dy = a.y - pointer.smoothY;
        const d2 = dx * dx + dy * dy;
        if (d2 < pointerDist * pointerDist) {
          const alpha = (1 - Math.sqrt(d2) / pointerDist) * 0.34;
          ctx.strokeStyle = pal.emerald(alpha);
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(pointer.smoothX, pointer.smoothY);
          ctx.stroke();
        }
      }

      ctx.fillStyle = a.charge > 0 ? pal.cyan(0.55) : a.charge < 0 ? pal.indigo(0.55) : pal.emerald(0.5);
      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawEquations(pal, t) {
    ctx.save();
    ctx.font = '600 12.5px "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.textBaseline = "middle";
    const px = pointer.active ? pointer.smoothX - width * 0.5 : 0;
    const py = pointer.active ? pointer.smoothY - height * 0.5 : 0;

    for (let i = 0; i < eqSprites.length; i += 1) {
      const eq = eqSprites[i];
      if (width < 640 && i % 2 === 1) continue;
      const x = clamp(
        eq.ax * width + Math.sin(t * 0.24 + eq.phase) * eq.ampX - px * 0.018 * eq.depth,
        16,
        Math.max(24, width - 170)
      );
      const y = clamp(
        eq.ay * height + Math.cos(t * 0.2 + eq.phase) * eq.ampY - py * 0.014 * eq.depth,
        24,
        Math.max(30, height - 24)
      );
      const pulse = 0.14 + 0.04 * Math.sin(t * 0.8 + eq.phase);
      ctx.fillStyle =
        eq.accentIdx === 0
          ? pal.cyan(pulse)
          : eq.accentIdx === 1
          ? pal.indigo(pulse)
          : pal.text(pulse);
      ctx.fillText(eq.formula, x, y);
    }
    ctx.restore();
  }

  function drawRipples(pal, dt) {
    for (let i = ripples.length - 1; i >= 0; i -= 1) {
      const r = ripples[i];
      r.age += dt;
      if (r.age >= r.life) {
        ripples.splice(i, 1);
        continue;
      }
      const p = r.age / r.life;
      const radius = 8 + p * 130;
      const alpha = (1 - p) * 0.42;

      ctx.strokeStyle = pal.cyan(alpha);
      ctx.lineWidth = 1.6 * (1 - p * 0.5);
      ctx.beginPath();
      ctx.arc(r.x, r.y, radius, 0, Math.PI * 2);
      ctx.stroke();

      if (radius > 24) {
        ctx.strokeStyle = pal.indigo(alpha * 0.72);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(r.x, r.y, radius * 0.62, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }

  function renderFrame(dt) {
    ctx.clearRect(0, 0, width, height);
    if (mode === "off") return;

    const intensity = mode === "subtle" ? 0.48 : 1.0;
    const speedScale = mode === "subtle" ? 0.45 : 1.0;
    simTime += dt * speedScale;

    if (pointer.active) {
      pointer.smoothX += (pointer.x - pointer.smoothX) * 0.14;
      pointer.smoothY += (pointer.y - pointer.smoothY) * 0.14;
    }

    const pal = getPalette(theme, intensity);
    drawGrid(pal);
    drawWaves(pal, simTime);
    drawOrbitals(pal, simTime);
    updateAndDrawLattice(pal, dt, speedScale);
    drawEquations(pal, simTime);
    drawRipples(pal, dt);
  }

  function loop(ts) {
    if (destroyed) return;
    if (mode === "off" || document.hidden || (prefersReduced && mode !== "dynamic")) {
      rafId = null;
      return;
    }
    const dt = lastFrameTs ? Math.min((ts - lastFrameTs) / 1000, 0.05) : 0.016;
    lastFrameTs = ts;
    renderFrame(dt);
    rafId = window.requestAnimationFrame(loop);
  }

  function startLoop() {
    if (destroyed) return;
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    lastFrameTs = 0;
    if (mode === "off") {
      ctx.clearRect(0, 0, width, height);
      return;
    }
    if (prefersReduced && mode !== "dynamic") {
      renderFrame(0);
      return;
    }
    if (!document.hidden) {
      rafId = window.requestAnimationFrame(loop);
    }
  }

  function setMode(nextMode) {
    mode = VALID_MODES.includes(nextMode) ? nextMode : "dynamic";
    document.documentElement.setAttribute("data-bg", mode);
    try {
      localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      // Ignore storage quota issues
    }
    startLoop();
    return mode;
  }

  function setTheme(nextTheme) {
    theme = nextTheme || "dark";
    if (mode !== "off") renderFrame(0);
  }

  function cycleMode() {
    const idx = VALID_MODES.indexOf(mode);
    const next = VALID_MODES[(idx + 1) % VALID_MODES.length];
    return setMode(next);
  }

  function onPointerMove(e) {
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.active = true;
  }

  function onPointerDown(e) {
    if (mode === "off") return;
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.active = true;
    if (ripples.length >= 4) ripples.shift();
    ripples.push({ x: e.clientX, y: e.clientY, age: 0, life: 0.85 });
    if (prefersReduced && mode !== "dynamic") {
      renderFrame(0);
    }
  }

  function onPointerLeave() {
    pointer.active = false;
  }

  function onVisibilityChange() {
    if (document.hidden) {
      if (rafId !== null) {
        window.cancelAnimationFrame(rafId);
        rafId = null;
      }
    } else {
      startLoop();
    }
  }

  window.addEventListener("resize", resize, { passive: true });
  window.addEventListener("pointermove", onPointerMove, { passive: true });
  window.addEventListener("pointerdown", onPointerDown, { passive: true });
  window.addEventListener("pointerleave", onPointerLeave, { passive: true });
  document.addEventListener("visibilitychange", onVisibilityChange);

  resize();
  startLoop();

  return {
    setMode,
    getMode: () => mode,
    setTheme,
    cycleMode,
    destroy() {
      destroyed = true;
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointerleave", onPointerLeave);
      document.removeEventListener("visibilitychange", onVisibilityChange);
    },
  };
}
