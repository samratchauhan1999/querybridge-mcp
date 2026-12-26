"use strict";

/**
 * Physically-grounded 2D Canvas snowfall engine for QueryBridge.
 *
 * Models:
 *  - Depth-stratified particle distribution (z in [0.18, 1.0]) with perspective & bokeh.
 *  - Porosity-dependent terminal velocity (dense grains fall straighter & faster;
 *    dendritic flakes fall slower with stronger lateral flutter).
 *  - Coherent layered wind field (laminar shear + smooth passing gusts + micro-turbulence).
 *  - Aerodynamic drag relaxation toward terminal + wind velocity.
 *  - Subtle, damped tumble/rocking oscillation and gentle mouse slipstream displacement.
 *  - Theme-aware lighting: moonlit silver-white on Night Snow (dark),
 *    rim-shadowed bright flakes on Snow Day (light).
 */
(function () {
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const canvas = document.getElementById("snow-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  let width = 0;
  let height = 0;
  let dpr = 1;
  let flakes = [];
  const enabled = !reducedMotion;
  let rafId = null;
  let lastTs = 0;
  let simTime = 0;

  // Smooth pointer slipstream state
  const pointer = { x: -9999, y: -9999, vx: 0, vy: 0, active: false, lastMove: 0 };

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Viewport-proportional density, restrained for readability & low CPU
    const target = Math.max(48, Math.min(135, Math.round((width * height) / 11500)));
    while (flakes.length < target) flakes.push(spawnFlake(true));
    if (flakes.length > target) flakes.length = target;
  }

  function spawnFlake(randomY) {
    // Power curve biases population toward distant small flakes (realistic depth distribution)
    const z = 0.18 + Math.pow(Math.random(), 1.55) * 0.82;
    const isCrystal = z > 0.76 && Math.random() < 0.24;
    const density = 0.55 + Math.random() * 0.75; // 0.55 = fluffy dendrite, 1.3 = denser grain

    // Physical radius (px) scales with depth
    const radius = isCrystal
      ? 3.2 + z * 3.8
      : 0.7 + z * 2.55;

    // Terminal velocity approximates Stokes/quadratic balance: larger & denser sink faster
    const vTerm = (18 + Math.pow(radius, 0.85) * 19) * density * (0.55 + z * 0.55);

    return {
      x: Math.random() * (width + 120) - 60,
      y: randomY ? Math.random() * height : -18 - Math.random() * 40,
      z,
      radius,
      density,
      isCrystal,
      vTerm,
      vx: 0,
      vy: vTerm * (0.7 + Math.random() * 0.3),
      // Flutter / pendulum rocking parameters
      flutterAmp: (1.2 + (1.35 - density) * 2.4) * (10 + z * 16),
      flutterFreq: 0.55 + Math.random() * 1.15,
      flutterFreq2: 1.7 + Math.random() * 1.4,
      phase: Math.random() * Math.PI * 2,
      // Crystal rotation / tumble
      angle: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * (isCrystal ? 0.55 : 0.9),
      // Micro-turbulence seed
      noiseSeed: Math.random() * 1000,
      // Subtle copper glint for a tiny share of Night Snow foreground flakes
      warmGlint: Math.random() < 0.08,
      alpha: 0.22 + z * 0.62,
    };
  }

  // Coherent atmospheric wind field: base breeze + layered low-frequency gusts + altitude shear
  function sampleWind(y, z, t) {
    const baseBreeze = 10; // gentle eastward drift (px/s)
    const gustSlow = Math.sin(t * 0.19) * 18;
    const gustMed = Math.sin(t * 0.51 + 1.3) * 8;
    const gustMicro = Math.sin(t * 1.37 + 0.4) * 3;
    const shear = 0.72 + (1 - Math.min(1, y / Math.max(1, height))) * 0.48;
    return (baseBreeze + gustSlow + gustMed + gustMicro) * shear * (0.45 + z * 0.65);
  }

  function drawCrystal(x, y, r, angle, alpha, theme, warmGlint) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.lineCap = "round";

    if (theme === "dark") {
      ctx.strokeStyle = warmGlint
        ? `rgba(244, 198, 168, ${alpha * 0.85})`
        : `rgba(232, 238, 248, ${alpha * 0.82})`;
    } else {
      // Soft slate-white rim so daylight crystals remain visible on pale overcast sky
      ctx.strokeStyle = `rgba(116, 138, 164, ${alpha * 0.58})`;
    }
    ctx.lineWidth = Math.max(0.7, r * 0.13);

    for (let i = 0; i < 6; i++) {
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(0, -r);
      // Side dendritic barbs
      const b1 = -r * 0.52;
      const b2 = -r * 0.76;
      const s1 = r * 0.3;
      const s2 = r * 0.18;
      ctx.moveTo(0, b1);
      ctx.lineTo(-s1, b1 - s1 * 0.7);
      ctx.moveTo(0, b1);
      ctx.lineTo(s1, b1 - s1 * 0.7);
      ctx.moveTo(0, b2);
      ctx.lineTo(-s2, b2 - s2 * 0.65);
      ctx.moveTo(0, b2);
      ctx.lineTo(s2, b2 - s2 * 0.65);
      ctx.stroke();
      ctx.rotate(Math.PI / 3);
    }

    // Crisp bright center
    ctx.fillStyle = theme === "dark"
      ? `rgba(255, 255, 255, ${alpha * 0.9})`
      : `rgba(255, 255, 255, ${alpha * 0.95})`;
    ctx.beginPath();
    ctx.arc(0, 0, Math.max(0.8, r * 0.17), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawFlake(f, theme) {
    if (f.isCrystal) {
      drawCrystal(f.x, f.y, f.radius, f.angle, f.alpha, theme, f.warmGlint);
      return;
    }

    const r = f.radius;
    if (theme === "dark") {
      // Soft radial optical bokeh for foreground; crisp speck for distant flakes
      const g = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, r * 1.9);
      if (f.warmGlint && f.z > 0.65) {
        g.addColorStop(0, `rgba(250, 212, 186, ${f.alpha * 0.85})`);
        g.addColorStop(0.55, `rgba(232, 152, 108, ${f.alpha * 0.25})`);
        g.addColorStop(1, "rgba(232, 152, 108, 0)");
      } else {
        g.addColorStop(0, `rgba(244, 247, 252, ${f.alpha})`);
        g.addColorStop(0.55, `rgba(218, 226, 238, ${f.alpha * 0.32})`);
        g.addColorStop(1, "rgba(218, 226, 238, 0)");
      }
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(f.x, f.y, r * 1.9, 0, Math.PI * 2);
      ctx.fill();
    } else {
      // Snow Day: faint cool-blue/slate shadow halo + crisp white core
      const g = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, r * 1.85);
      g.addColorStop(0, `rgba(255, 255, 255, ${Math.min(1, f.alpha + 0.18)})`);
      g.addColorStop(0.45, `rgba(176, 194, 214, ${f.alpha * 0.48})`);
      g.addColorStop(1, "rgba(130, 152, 178, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(f.x, f.y, r * 1.85, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function step(dt) {
    simTime += dt;
    const pointerFresh = pointer.active && performance.now() - pointer.lastMove < 220;
    const dragFactor = Math.min(1, dt * 2.4); // smooth aerodynamic drag relaxation

    for (let i = 0; i < flakes.length; i++) {
      const f = flakes[i];
      const windX = sampleWind(f.y, f.z, simTime);
      const flutter =
        Math.sin(simTime * f.flutterFreq + f.phase) * f.flutterAmp +
        Math.sin(simTime * f.flutterFreq2 + f.phase * 1.7) * (f.flutterAmp * 0.28);
      const eddyX = Math.sin(simTime * 0.9 + f.noiseSeed + f.y * 0.012) * 5.5 * f.z;
      const eddyY = Math.cos(simTime * 0.7 + f.noiseSeed + f.x * 0.008) * 4.5 * f.z;

      const targetVx = windX + flutter + eddyX;
      const targetVy = f.vTerm + eddyY;

      // Exponential aerodynamic drag toward local terminal equilibrium
      f.vx += (targetVx - f.vx) * dragFactor;
      f.vy += (targetVy - f.vy) * (dragFactor * 0.9);

      // Gentle cursor air-displacement slipstream (scaled by depth so foreground reacts most)
      if (pointerFresh) {
        const dx = f.x - pointer.x;
        const dy = f.y - pointer.y;
        const distSq = dx * dx + dy * dy;
        const rad = 95 * (0.55 + f.z * 0.55);
        if (distSq < rad * rad && distSq > 1) {
          const dist = Math.sqrt(distSq);
          const influence = (1 - dist / rad) * 0.14 * f.z;
          f.vx += pointer.vx * influence + (dx / dist) * 18 * influence;
          f.vy += pointer.vy * influence * 0.5;
        }
      }

      f.x += f.vx * dt;
      f.y += f.vy * dt;
      f.angle += (f.spin + f.vx * 0.0035) * dt;

      // Wrap horizontally with margin so gusts never clip visibly at edges
      if (f.x < -70) f.x = width + 60;
      else if (f.x > width + 70) f.x = -60;

      if (f.y > height + 24) {
        flakes[i] = spawnFlake(false);
      }
    }
    pointer.vx *= 0.82;
    pointer.vy *= 0.82;
  }

  function frame(ts) {
    if (!enabled) return;
    if (!lastTs) lastTs = ts;
    const dt = Math.min(0.05, Math.max(0.001, (ts - lastTs) / 1000));
    lastTs = ts;

    step(dt);
    ctx.clearRect(0, 0, width, height);
    const theme = currentTheme();
    for (let i = 0; i < flakes.length; i++) {
      drawFlake(flakes[i], theme);
    }
    rafId = requestAnimationFrame(frame);
  }

  function start() {
    if (rafId !== null) return;
    lastTs = 0;
    canvas.style.opacity = "1";
    rafId = requestAnimationFrame(frame);
  }

  function stop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    canvas.style.opacity = "0";
    ctx.clearRect(0, 0, width, height);
  }

  window.addEventListener("resize", resize);
  window.addEventListener("mousemove", (e) => {
    if (pointer.active) {
      pointer.vx = Math.max(-240, Math.min(240, (e.clientX - pointer.x) * 6));
      pointer.vy = Math.max(-160, Math.min(160, (e.clientY - pointer.y) * 4));
    }
    pointer.x = e.clientX;
    pointer.y = e.clientY;
    pointer.active = true;
    pointer.lastMove = performance.now();
  }, { passive: true });
  window.addEventListener("mouseleave", () => { pointer.active = false; });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      if (rafId !== null) { cancelAnimationFrame(rafId); rafId = null; }
    } else if (enabled) {
      start();
    }
  });

  resize();
  if (enabled) start();
})();
