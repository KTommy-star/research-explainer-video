/* ============================================================
   Research Explainer Video — deterministic timeline engine
   Usage (renderer): await window.__ready; window.__setTime(t)
   Usage (preview):  index.html?play=1  or  index.html?t=12.5
   ============================================================ */
(function () {
  "use strict";

  const W = 1920, H = 1080;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const seg = (t, a, d) => clamp((t - a) / d);
  const easeOut = (u) => 1 - Math.pow(1 - u, 3);
  const easeInOut = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
  const easeOutCubic = easeOut;
  const easeInCubic = (u) => u * u * u;
  const easeOutQuint = (u) => 1 - Math.pow(1 - u, 5);
  const fmt = (n, dec) => { dec = dec || 0; const v = dec > 0 ? Number(n) : Math.round(n); return v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }); };
  function mulberry32(a) { return function () { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const $ = (sel, root) => (root || document).querySelector(sel);
  function el(tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  // Author names: "Name^{1,2}" or "Name^1" -> superscript markers (shared by paper + outro)
  function fmtName(s) {
    return esc(s).replace(/\^\{([^}]*)\}/g, "<sup>$1</sup>").replace(/\^([A-Za-z0-9*]+)/g, "<sup>$1</sup>");
  }

  /* ---------- rich text runs -> word spans ---------- */
  function buildRuns(container, runs) {
    container.innerHTML = "";
    const words = [];
    (runs || []).forEach((run) => {
      const cls = (run.s || "").split(/\s+/).filter(Boolean).join(" ");
      const parts = String(run.t).split("\n");
      parts.forEach((part, pi) => {
        if (pi > 0) container.appendChild(el("br"));
        const ws = part.split(" ");
        ws.forEach((w, wi) => {
          if (w === "") return;
          const sp = el("span", "w" + (cls ? " " + cls : ""));
          sp.textContent = w;
          container.appendChild(sp);
          words.push(sp);
          if (wi < ws.length - 1) container.appendChild(document.createTextNode(" "));
        });
      });
    });
    return words;
  }
  function revealWords(words, lt, t0, opts) {
    const o = Object.assign({ stagger: 0.065, dur: 0.55, dist: 26, blur: 10 }, opts || {});
    words.forEach((w, k) => {
      const p = seg(lt, t0 + k * o.stagger, o.dur);
      const e = easeOut(p);
      w.style.opacity = e.toFixed(3);
      w.style.transform = "translateY(" + (o.dist * (1 - e)).toFixed(2) + "px)";
      w.style.filter = "blur(" + (o.blur * (1 - e)).toFixed(2) + "px)";
    });
  }
  function revealEl(node, lt, t0, dur, dist) {
    dur = dur || 0.45; dist = dist == null ? 16 : dist;
    const p = seg(lt, t0, dur), e = easeOut(p);
    node.style.opacity = e.toFixed(3);
    node.style.transform = "translateY(" + (dist * (1 - e)).toFixed(2) + "px)";
    return e;
  }

  /* ---------- theme (derived from the actual paper / project) ---------- */
  // Neutral fallback theme — deliberately NOT the palette of the reference film the grammar was distilled from
  // (a new paper must never inherit the reference identity). A project passes its own palette via meta.theme.
  const DEFAULT_THEME = {
    dark: { bg0: "#0f141b", bg1: "#080c11", deep: "#141b25", mid: "#1b2532", glow: "#26384a", ink: "#f3f1ea",
            accent1: "#7cc4ff", accent2: "#ffb27c", accent3: "#ff8a8a", muted: "#9aa7b8" },
    light: { bg: "#f4f2ec", wash1: "#e9eef5", wash2: "#f7ecdf", wash3: "#e8eef0", ink: "#141a24", inkSoft: "#46546a",
             accent1: "#1f5f8b", accent2: "#b0622a", accent3: "#b0413e", navy: "#141d2c", track: "#dde1e8", dot: "rgba(20,26,36,.10)" },
    chips: {
      T: ["#DDE1E5", "#2E3A46"], C: ["#E6E8EA", "#3E4A55"], S: ["#D6E7E3", "#1F5F55"], A: ["#F4E4CC", "#7E5620"],
      E: ["#F6DBD6", "#8E3A2F"], H: ["#E5DEF0", "#5E4A82"], V: ["#DCE2F4", "#3B4FA8"], X: ["#ECE7C8", "#635A20"]
    },
    fx: { curtainDark: "#1b2634", curtainDark2: "#141d28", curtainLight: "#f4f2ec", curtainLight2: "#edeae2",
          stripe: ["#cfe2ff", "#9fc4f5", "#7fb0ea"], tunnelBg: "12,18,26", tunnelGold: "255,210,160", tunnelCyan: "150,205,255",
          flashDark: "#aab8c8", flashLight: "#FFFFFF", star: "205,220,240", starGlow: "140,190,245" }
  };
  function hexRgb(h) {
    h = String(h || "").trim();
    if (h[0] === "#") { if (h.length === 4) h = "#" + h[1] + h[1] + h[2] + h[2] + h[3] + h[3]; const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    const m = h.match(/(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/); return m ? [+m[1], +m[2], +m[3]] : [128, 128, 128];
  }
  function mixHex(a, b, w) {
    const A = hexRgb(a), B = hexRgb(b);
    return "#" + [0, 1, 2].map((i) => Math.round(A[i] * (1 - w) + B[i] * w).toString(16).padStart(2, "0")).join("");
  }
  function rgbStr(c) { return c[0] + "," + c[1] + "," + c[2]; }
  function normalizeTheme(user) {
    const u = user || {};
    return {
      dark: Object.assign({}, DEFAULT_THEME.dark, u.dark || {}),
      light: Object.assign({}, DEFAULT_THEME.light, u.light || {}),
      chips: Object.assign({}, DEFAULT_THEME.chips, u.chips || {}),
      fx: Object.assign({}, DEFAULT_THEME.fx, u.fx || {}),
      fonts: Object.assign({}, u.fonts || {})
    };
  }
  function applyTheme(story) {
    const t = normalizeTheme(story && story.meta && story.meta.theme);
    state.theme = t;
    const d = t.dark, l = t.light, fx = t.fx;
    const rs = document.getElementById("stage").style;
    rs.setProperty("--dk-edge", d.bg0); rs.setProperty("--dk-edge2", d.bg1); rs.setProperty("--dk-deep", d.deep); rs.setProperty("--dk-mid", d.mid); rs.setProperty("--dk-glow", d.glow);
    rs.setProperty("--ink-d", d.ink); rs.setProperty("--mint", d.accent1); rs.setProperty("--amber", d.accent2); rs.setProperty("--coral", d.accent3); rs.setProperty("--muted-d", d.muted);
    rs.setProperty("--paper", l.bg); rs.setProperty("--lt-wash1", l.wash1); rs.setProperty("--lt-wash2", l.wash2); rs.setProperty("--lt-wash3", l.wash3);
    rs.setProperty("--ink-l", l.ink); rs.setProperty("--ink-l-soft", l.inkSoft); rs.setProperty("--green", l.accent1); rs.setProperty("--gold-d", l.accent2); rs.setProperty("--red-d", l.accent3);
    rs.setProperty("--navy-bar", l.navy); rs.setProperty("--gauge-track", l.track); rs.setProperty("--lt-dot", l.dot || "rgba(30,39,64,.10)");
    ["T", "C", "S", "A", "E", "H", "V", "X"].forEach((k) => { const c = t.chips[k] || DEFAULT_THEME.chips[k]; rs.setProperty("--chip-" + k + "-bg", c[0]); rs.setProperty("--chip-" + k + "-fg", c[1]); });
    if (t.fonts.faces && t.fonts.faces.length) {
      state.fontLoads = [];
      t.fonts.faces.forEach((fc) => {
        try {
          const ff = new FontFace(fc.family, "url(" + fc.url + ")", { weight: fc.weight || "normal", style: fc.style || "normal" });
          state.fontLoads.push(ff.load().then((l) => document.fonts.add(l)).catch(() => {}));
        } catch (e) {}
      });
    }
    if (t.fonts.sans) rs.setProperty("--font-sans", t.fonts.sans);
    if (t.fonts.serif) rs.setProperty("--font-serif", t.fonts.serif);
    if (t.fonts.mono) rs.setProperty("--font-mono", t.fonts.mono);
    rs.setProperty("--hud2", t.fonts.hud2 || mixHex(d.accent1, l.navy, 0.55));
    const stp = fx.stripe || DEFAULT_THEME.fx.stripe;
    rs.setProperty("--stripe-grad", "linear-gradient(90deg," + stp[0] + " 0%," + stp[1] + " 60%," + stp[2] + " 100%)");
    rs.setProperty("--curtain-dark", "linear-gradient(180deg," + fx.curtainDark + " 0%," + fx.curtainDark2 + " 100%)");
    rs.setProperty("--curtain-light", "linear-gradient(180deg," + fx.curtainLight + " 0%," + fx.curtainLight2 + " 100%)");
    document.getElementById("wrap").style.background = d.bg0;
    state.colors = { a1: hexRgb(d.accent1), a2: hexRgb(d.accent2), a3: hexRgb(d.accent3), ink: hexRgb(d.ink),
                     l1: hexRgb(l.accent1), l2: hexRgb(l.accent2), l3: hexRgb(l.accent3) };
  }

  /* ---------- builtin theme-aware motifs (zero-asset visual cast for any paper mechanism) ---------- */
  const MOTIF_NAMES = ["flow", "branch", "stack", "grid", "lens"];
  function motifSVG(name) {
    const col = "currentColor";
    if (name === "flow") {
      return `<svg viewBox="0 0 760 760" fill="none">
        <g class="m-float"><rect x="60" y="330" width="150" height="96" rx="22" stroke="${col}" stroke-width="3" fill="color-mix(in srgb, ${col} 10%, transparent)"/>
        <rect x="305" y="170" width="150" height="96" rx="22" stroke="${col}" stroke-width="3" fill="color-mix(in srgb, ${col} 14%, transparent)"/>
        <rect x="305" y="490" width="150" height="96" rx="22" stroke="${col}" stroke-width="3" fill="color-mix(in srgb, ${col} 8%, transparent)"/>
        <rect x="550" y="330" width="150" height="96" rx="22" fill="${col}" opacity=".9"/></g>
        <path class="m-line" d="M210 378 C260 378 260 218 305 218" stroke="${col}" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
        <path class="m-line" d="M210 378 C260 378 260 538 305 538" stroke="${col}" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" opacity=".6"/>
        <path class="m-line" d="M455 218 C510 218 500 378 550 378" stroke="${col}" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
        <path class="m-line" d="M455 538 C510 538 500 378 550 378" stroke="${col}" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" opacity=".6"/>
        <g class="m-dots"><circle class="m-pulse m-p1" cx="0" cy="0" r="8" fill="${col}"/></g></svg>`;
    }
    if (name === "branch") {
      return `<svg viewBox="0 0 760 760" fill="none">
        <g class="m-float"><circle cx="150" cy="380" r="34" stroke="${col}" stroke-width="4"/><circle cx="150" cy="380" r="12" fill="${col}"/>
        <circle cx="610" cy="210" r="30" stroke="${col}" stroke-width="4" fill="color-mix(in srgb, ${col} 16%, transparent)"/>
        <circle cx="610" cy="550" r="30" stroke="${col}" stroke-width="4" fill="color-mix(in srgb, ${col} 10%, transparent)"/>
        <circle cx="392" cy="380" r="14" fill="${col}"/></g>
        <path class="m-line" d="M184 380 L378 380" stroke="${col}" stroke-width="5" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
        <path class="m-line m-line2" d="M392 380 C470 380 430 210 580 210" stroke="${col}" stroke-width="5" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"/>
        <path class="m-line m-line3" d="M392 380 C470 380 430 550 580 550" stroke="${col}" stroke-width="4" stroke-linecap="round" stroke-dasharray="10 12" opacity=".55"/>
        <g class="m-rot"><circle cx="392" cy="380" r="86" stroke="${col}" stroke-width="2.4" stroke-dasharray="4 14" opacity=".55"/></g></svg>`;
    }
    if (name === "stack") {
      return `<svg viewBox="0 0 760 760" fill="none">
        <g class="m-stack">
          ${[0,1,2,3].map((i)=>`<g class="m-plate" style="--i:${i}"><path d="M380 250 L610 350 L380 450 L150 350 Z" stroke="${col}" stroke-width="3.4" fill="color-mix(in srgb, ${col} ${i===0?26:8+i*3}%, transparent)"/><path d="M150 350 L150 374 L380 474 L610 374 L610 350" stroke="${col}" stroke-width="2" opacity=".5"/></g>`).join("")}
        </g>
        <g class="m-rot"><circle cx="380" cy="430" r="300" stroke="${col}" stroke-width="2" stroke-dasharray="2 16" opacity=".45"/></g></svg>`;
    }
    if (name === "grid") {
      const tiles=[]; for(let r=0;r<5;r++) for(let c=0;c<6;c++){ const on=(r===1&&c===4)||(r===2&&c===2)||(r===3&&c===1)||(r===4&&c===3); tiles.push(`<rect class="m-tile" style="--r:${r};--c:${c}" x="${120+c*88}" y="${150+r*88}" width="66" height="66" rx="14" stroke="${col}" stroke-width="2.6" fill="${on?"color-mix(in srgb, "+col+" 34%, transparent)":"transparent"}" opacity="${on?1:.55}"/>`); }
      return `<svg viewBox="0 0 760 760" fill="none"><g class="m-float">${tiles.join("")}</g>
        <g class="m-rot"><circle cx="468" cy="282" r="58" stroke="${col}" stroke-width="4" stroke-dasharray="70 300" stroke-linecap="round"/></g></svg>`;
    }
    if (name === "lens") {
      return `<svg viewBox="0 0 760 760" fill="none">
        <g class="m-float"><circle cx="380" cy="380" r="210" stroke="${col}" stroke-width="4" fill="color-mix(in srgb, ${col} 8%, transparent)"/>
        <circle cx="380" cy="380" r="132" stroke="${col}" stroke-width="2.4" stroke-dasharray="3 12" opacity=".6"/>
        <circle cx="380" cy="380" r="54" stroke="${col}" stroke-width="3.4" fill="color-mix(in srgb, ${col} 22%, transparent)"/><circle cx="380" cy="380" r="14" fill="${col}"/></g>
        <g class="m-rot"><path d="M380 380 L380 170 A210 210 0 0 1 540 250 Z" fill="color-mix(in srgb, ${col} 18%, transparent)"/>
        <circle cx="540" cy="250" r="9" fill="${col}"/></g>
        <g class="m-rot2"><circle cx="380" cy="380" r="286" stroke="${col}" stroke-width="2" stroke-dasharray="2 18" opacity=".5"/></g></svg>`;
    }
    return "";
  }
  function motifEl(name, accent, labels) {
    let inner = motifSVG(name);
    if (labels && labels.length) {
      const lab = labels.map((l) => "<text x='" + (l.x == null ? 40 : l.x) + "' y='" + (l.y == null ? 60 : l.y) + "' fill='currentColor' font-family='InterVar, Inter, Helvetica Neue, Arial, sans-serif' font-size='" + (l.size || 30) + "' font-weight='700' letter-spacing='0.01em' opacity='.92'>" + esc(l.t) + "</text>").join("");
      inner = inner.replace("</svg>", "<g class='m-labels'>" + lab + "</g></svg>");
    }
    return el("div", "motifwrap c-" + (accent || "mint"), inner);
  }
  function updateMotifs(root, lt) {
    const w = root.querySelector(".motifwrap"); if (!w) return;
    w.querySelectorAll(".m-rot").forEach((n) => n.setAttribute("transform", "rotate(" + (lt * 16).toFixed(2) + " 380 380)"));
    w.querySelectorAll(".m-rot2").forEach((n) => n.setAttribute("transform", "rotate(" + (-lt * 9).toFixed(2) + " 380 380)"));
    w.querySelectorAll(".m-float").forEach((n) => n.setAttribute("transform", "translate(0," + (Math.sin(lt * 1.2) * 9).toFixed(2) + ")"));
    w.querySelectorAll(".m-line").forEach((n, i) => { const u = (lt * 0.55 + i * 0.17) % 1; n.setAttribute("stroke-dashoffset", (1 - easeInOut(clamp(u * 1.25))).toFixed(3)); });
    w.querySelectorAll(".m-plate").forEach((n) => { const i = +n.style.getPropertyValue("--i"); n.setAttribute("transform", "translate(0," + (-i * 46 + Math.sin(lt * 1.1 + i * 0.7) * 4).toFixed(1) + ")"); });
    w.querySelectorAll(".m-tile").forEach((n) => { const r = +n.style.getPropertyValue("--r"), c = +n.style.getPropertyValue("--c"); const ph = (lt * 0.6 + r * 0.21 + c * 0.13) % 1; n.setAttribute("opacity", (0.32 + 0.55 * Math.max(0, Math.sin(ph * Math.PI))).toFixed(3)); });
    const pl = w.querySelector(".m-pulse");
    if (pl) { const u = (lt * 0.45) % 1; const p = u < 0.5 ? { x: 185 + u * 2 * 130, y: 378 } : { x: 315, y: 378 - Math.sin((u - 0.5) * 2 * Math.PI) * 0 }; if (u < 0.5) { pl.setAttribute("cx", (185 + u * 2 * 140).toFixed(1)); pl.setAttribute("cy", "378"); } else { pl.setAttribute("cx", (315 + (u - 0.5) * 2 * 220).toFixed(1)); pl.setAttribute("cy", (378 - (u - 0.5) * 2 * 130).toFixed(1)); } }
  }
  function isMotif(art) { return typeof art === "string" && art.indexOf("builtin:motif:") === 0; }
  function motifName(art) { return art.split(":")[2] || "flow"; }

  /* ---------- shared SVG builders ---------- */
  function brandMarkSVG(color) {
    return "<svg class='brandmark' viewBox='0 0 48 48' fill='none'>" +
      "<circle cx='24' cy='24' r='19' stroke='" + color + "' stroke-width='3.2' stroke-dasharray='26 14' stroke-linecap='round'/>" +
      "<circle cx='24' cy='24' r='6' fill='" + color + "'/>" +
      "<circle cx='24' cy='24' r='12.5' stroke='" + color + "' stroke-width='2.4' stroke-dasharray='5 9' stroke-linecap='round' opacity='.75'/></svg>";
  }
  function hudSVG(id, cx, cy, withGradient) {
    const c1 = state.colors.a1, c2 = state.colors.a2;
    const r1 = (a) => "rgba(" + rgbStr(c1) + "," + a + ")", r2 = (a) => "rgba(" + rgbStr(c2) + "," + a + ")";
    return `<svg class='hud-svg' viewBox='0 0 1920 1080' fill='none'>
      <defs>
        <linearGradient id='${id}g' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0' stop-color='${state.theme.dark.accent1}'/><stop offset='1' stop-color='var(--hud2)'/>
        </linearGradient>
      </defs>
      <g transform='translate(${cx},${cy})'>
        <circle r='228' stroke='${r1(0.20)}' stroke-width='1.6'/>
        <circle r='286' stroke='${r1(0.30)}' stroke-width='1.6' stroke-dasharray='2 12'/>
        <g class='hud-rot-a'><circle r='352' stroke='${r1(0.38)}' stroke-width='2.2' stroke-dasharray='16 12'/><circle r='352' stroke='${r1(0.16)}' stroke-width='18' stroke-dasharray='2 30'/></g>
        <circle r='430' stroke='${r1(0.17)}' stroke-width='1.4'/>
        <g class='hud-rot-b'><circle r='498' stroke='${r2(0.28)}' stroke-width='2' stroke-dasharray='4 26'/><circle r='498' stroke='${r1(0.12)}' stroke-width='1.2'/></g>
        <g class='hud-rot-c'><circle r='306' stroke='url(#${id}g)' stroke-width='5' stroke-linecap='round' stroke-dasharray='440 1480'/><circle class='hud-dot' cx='306' cy='0' r='7' fill='${r1(1)}'/></g>
      </g></svg>`;
  }
  function updateHud(root, lt) {
    const a = $(".hud-rot-a", root), b = $(".hud-rot-b", root), c = $(".hud-rot-c", root);
    if (a) a.setAttribute("transform", "rotate(" + (lt * 3.0).toFixed(2) + ")");
    if (b) b.setAttribute("transform", "rotate(" + (-lt * 2.0 + 20).toFixed(2) + ")");
    if (c) c.setAttribute("transform", "rotate(" + (42 + lt * 10.5).toFixed(2) + ")");
  }

  /* ============================================================
     SCENE RENDERERS
     ============================================================ */
  const R = {};

  /* ---------- HERO ---------- */
  R.hero = function (sc) {
    const root = el("div", "scene");
    let logos = "";
    if (sc.topLogos && sc.topLogos.length) {
      logos = "<div class='toplogos'>" + sc.topLogos.map((l, i) =>
        "<div class='toplogo'>" + (l.img ? "<img class='tlimg' src='" + l.img + "' alt=''>" : "<div class='tl-mark'>" + esc(l.mark || "R") + "</div>") + "<div><div class='tl-name'>" + esc(l.name) + "</div><div class='tl-sub'>" + esc(l.sub || "") + "</div></div>" + (i < sc.topLogos.length - 1 ? "<div class='tl-div'></div>" : "") + "</div>"
      ).join("") + "</div>";
    }
    const heroMotif = isMotif(sc.art);
    root.innerHTML = logos +
      (heroMotif
        ? "<div class='hudwrap'>" + hudSVG("hero" + sc.start, 1390, 560) + "</div><div class='hero-motif'></div>"
        : "<div class='hero-art'><img src='" + sc.art + "' alt=''><div class='hero-sheen'></div><div class='hero-shade'></div></div>") +
      "<div class='hero-copy'></div>" +
      (sc.footnote !== undefined || (sc.phases && sc.phases.some((p) => p.footnote !== undefined)) ? "<div class='hero-foot'></div>" : "");
    const copy = $(".hero-copy", root);
    const phases = (sc.phases && sc.phases.length) ? sc.phases : [{ at: 0, eyebrow: sc.eyebrow, title: sc.title, keywords: sc.keywords, footnote: sc.footnote }];
    const phaseNodes = phases.map((ph) => {
      const box = el("div", "hero-phase");
      box.style.position = "absolute"; box.style.left = "0"; box.style.top = "0"; box.style.width = "1000px";
      let html = "";
      if (ph.eyebrow) html += "<div class='eyebrow hero-eyebrow c-" + (ph.eyebrowColor || "mint") + "'>" + esc(ph.eyebrow) + "</div>";
      html += "<div class='hero-title runs'></div>";
      if (ph.subtitle) html += "<div class='hero-sub runs'></div>";
      if (ph.keywords && ph.keywords.length && !(ph.wires && ph.wires.length)) html += "<div class='hero-kw'>" + ph.keywords.map((k) => "<div class='kw c-" + (k.c || "mint") + "'><div class='lbl'>" + esc(k.l) + "</div><div class='bar'><i></i></div></div>").join("") + "</div>";
      box.innerHTML = html;
      copy.appendChild(box);
      const words = buildRuns($(".hero-title", box), ph.title);
      const subWords = ph.subtitle ? buildRuns($(".hero-sub", box), typeof ph.subtitle === "string" ? [{ t: ph.subtitle }] : ph.subtitle) : [];
      const eyebrow = $(".hero-eyebrow", box);
      const kwEls = Array.from(box.querySelectorAll(".kw"));
      return { ph, box, words, subWords, eyebrow, kwEls };
    });
    // optional phase "wires": curved connectors from the hero subject to labelled endpoints (e.g. "One checkpoint → three choices")
    const wireNodes = [];
    phases.forEach((ph) => {
      if (!ph.wires || !ph.wires.length) return;
      const n = ph.wires.length, ox = 1118, oy = 560, ex = 1584, ys = [];
      for (let i = 0; i < n; i++) ys.push(oy + (i - (n - 1) / 2) * 176);
      const wrap = el("div", "hero-wires"); wrap.style.opacity = 0;
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 1920 1080"); svg.setAttribute("fill", "none");
      svg.innerHTML = ph.wires.map((w, i) => {
        const col = w.c === "amber" ? "var(--amber)" : w.c === "coral" ? "var(--coral)" : "var(--mint)";
        const y = ys[i];
        return "<path class='hw-line hw-line-" + i + "' d='M " + ox + " " + oy + " C " + (ox + 150) + " " + oy + " " + (ex - 250) + " " + y + " " + (ex - 34) + " " + y + "' stroke='" + col + "' stroke-width='4' stroke-linecap='round' pathLength='1' stroke-dasharray='1 1' stroke-dashoffset='1'/>" +
          "<circle class='hw-dot hw-dot-" + i + "' cx='" + ex + "' cy='" + y + "' r='11' fill='" + col + "' opacity='0'/>" +
          "<circle class='hw-dot hw-dot-" + i + "' cx='" + ex + "' cy='" + y + "' r='21' fill='none' stroke='" + col + "' stroke-width='3' opacity='0'/>";
      }).join("");
      wrap.appendChild(svg);
      const labs = ph.wires.map((w, i) => {
        const L = el("div", "hw-label c-" + (w.c || "mint"), esc(w.l));
        L.style.left = (ex + 36) + "px"; L.style.top = (ys[i] - 22) + "px"; L.style.opacity = 0;
        wrap.appendChild(L); return L;
      });
      root.appendChild(wrap);
      wireNodes.push({ ph, wrap, labs });
    });
    const foot = $(".hero-foot", root);
    const img = $(".hero-art img", root), shade = $(".hero-shade", root), sheen = $(".hero-sheen", root);
    const hm = $(".hero-motif", root);
    if (hm) hm.appendChild(motifEl(motifName(sc.art), (sc.keywords && sc.keywords[0] && sc.keywords[0].c) || "mint", sc.motifLabels));
    const dur = sc.end - sc.start;
    return {
      root,
      update(lt) {
        const pIn = easeOut(seg(lt, 0, 0.8));
        if (img) {
          img.style.opacity = pIn.toFixed(3);
          const pull = phases.length > 1 ? 0.03 * easeInOut(seg(lt, phases[1].at - 0.05, 1.0)) : 0;
          img.style.transform = "scale(" + (1.06 - 0.03 * pIn + 0.014 * (lt / dur) - pull).toFixed(4) + ") translate(" + ((Math.sin(lt * 0.35) * 7 + 10 * (1 - pIn))).toFixed(2) + "px," + (Math.cos(lt * 0.28) * 4).toFixed(2) + "px)";
        }
        if (shade) shade.style.opacity = pIn.toFixed(3);
        if (hm) { hm.style.opacity = pIn.toFixed(3); updateMotifs(hm, lt); updateHud(root, lt); }
        if (sheen) {
          const ps = seg(lt, 1.05, 2.3);
          const hs = Math.sin(Math.PI * ps);
          sheen.style.opacity = (0.85 * hs).toFixed(3);
          sheen.style.transform = "translateX(" + (-38 + 122 * easeInOut(ps)).toFixed(2) + "%) skewX(-14deg)";
        }
        let activeIdx = 0;
        phaseNodes.forEach((n, idx) => {
          if (lt >= phases[idx].at) activeIdx = idx;
          const nextAt = idx + 1 < phases.length ? phases[idx + 1].at : Infinity;
          const pin = easeOut(seg(lt, n.ph.at, 0.42));
          const pout = idx + 1 < phases.length ? easeInOut(seg(lt, nextAt - 0.28, 0.26)) : 0;
          const vis = pin * (1 - pout);
          n.box.style.display = vis <= 0.001 ? "none" : "block";
          if (vis <= 0.001) return;
          n.box.style.opacity = vis.toFixed(3);
          n.box.style.filter = "blur(" + (9 * pout).toFixed(2) + "px)";
          n.box.style.transform = "translateY(" + (-18 * pout).toFixed(2) + "px)";
          const lt2 = lt - n.ph.at;
          if (n.eyebrow) revealEl(n.eyebrow, lt2, 0.06, 0.4, 10);
          revealWords(n.words, lt2, 0.12, { stagger: 0.07, dur: 0.58 });
          if (n.subWords && n.subWords.length) revealWords(n.subWords, lt2, 0.44, { stagger: 0.06, dur: 0.55 });
          n.kwEls.forEach((k, i) => {
            const e = revealEl(k, lt2, 0.82 + i * 0.14, 0.45, 18);
            const bar = $(".bar i", k);
            const base = 0.36 + 0.08 * Math.sin(lt * 1.3 + i * 1.7);
            bar.style.width = (e * base * 100).toFixed(1) + "%";
          });
        });
        wireNodes.forEach((wn) => {
          const idx = phases.indexOf(wn.ph);
          const nextAt = idx + 1 < phases.length ? phases[idx + 1].at : Infinity;
          const pin = easeOut(seg(lt, wn.ph.at, 0.4));
          const pout = idx + 1 < phases.length ? easeInOut(seg(lt, nextAt - 0.28, 0.26)) : 0;
          const vis = pin * (1 - pout);
          wn.wrap.style.opacity = vis <= 0.001 ? "0" : vis.toFixed(3);
          if (vis <= 0.001) return;
          const lt2 = lt - wn.ph.at;
          wn.ph.wires.forEach((w, i) => {
            const t0 = 0.62 + i * 0.2, p = easeInOut(seg(lt2, t0, 0.7));
            const ln = wn.wrap.querySelector(".hw-line-" + i); if (ln) ln.setAttribute("stroke-dashoffset", (1 - p).toFixed(3));
            const de = easeOut(seg(lt2, t0 + 0.62, 0.3));
            wn.wrap.querySelectorAll(".hw-dot-" + i).forEach((d, k) => d.setAttribute("opacity", (de * (k === 0 ? 1 : 0.5)).toFixed(3)));
            const le = easeOut(seg(lt2, t0 + 0.55, 0.45));
            wn.labs[i].style.opacity = le.toFixed(3);
            wn.labs[i].style.transform = "translateX(" + (12 * (1 - le)).toFixed(2) + "px)";
          });
        });
        if (foot) {
          const cur = phases[activeIdx];
          const txt = (cur.footnote !== undefined ? cur.footnote : sc.footnote) || "";
          if (foot.textContent !== txt) foot.textContent = txt;
          foot.style.display = txt ? "block" : "none";
          if (txt) revealEl(foot, lt, phases[activeIdx].at + 0.95, 0.5, 10);
        }
      },
    };
  };

  /* ---------- CHAPTER (dark, phases) ---------- */
  R.chapter = function (sc) {
    const root = el("div", "scene");
    const accent = sc.accent || "mint";
    // art
    if (isMotif(sc.art)) {
      root.appendChild(el("div", "hudwrap", hudSVG("ch" + sc.start, 1390, 560)));
      const mw = el("div", "ch-motif");
      mw.appendChild(motifEl(motifName(sc.art), accent, sc.motifLabels));
      root.appendChild(mw);
    } else if (sc.art === "builtin:cards") {
      root.appendChild(el("div", "hudwrap", hudSVG("ch" + sc.start, 1390, 560)));
      const c3 = el("div", "cards3d",
        "<div class='stageglow'></div>" +
        "<div class='stack'>" +
        "<div class='slab b'></div><div class='slab m'></div><div class='slab t'></div>" +
        "<div class='topcard'><div class='plus'></div></div></div>");
      c3.style.setProperty("--chap-accent", accent === "amber" ? "var(--amber)" : accent === "coral" ? "var(--coral)" : "var(--mint)");
      root.appendChild(c3);
    } else if (sc.art) {
      const a = el("div", "ch-art", "<img src='" + sc.art + "' alt=''><div class='fade'></div>");
      root.appendChild(a);
      root.appendChild(el("div", "hudwrap", hudSVG("ch" + sc.start, 1440, 520)));
    } else {
      root.appendChild(el("div", "hudwrap", hudSVG("ch" + sc.start, 1500, 560)));
    }
    const copy = el("div", "ch-copy");
    root.appendChild(copy);
    const phases = sc.phases || [{ at: 0, eyebrow: sc.eyebrow, title: sc.title, subtitle: sc.subtitle, items: sc.items, itemsAt: sc.itemsAt, caption: sc.caption }];
    const phNodes = phases.map((ph, idx) => {
      const box = el("div", "ch-phase");
      box.style.position = "absolute"; box.style.left = "0"; box.style.top = "0"; box.style.width = "880px";
      let html = "";
      if (ph.eyebrow) html += "<div class='eyebrow ch-eyebrow c-" + (ph.accent || accent) + "'>" + esc(ph.eyebrow) + "</div>";
      html += "<div class='ch-title runs" + (ph.small ? " small" : "") + "'></div>";
      if (ph.subtitle) html += "<div class='ch-sub runs c-" + (ph.subColor || accent) + "'></div>";
      if (ph.items && ph.items.length) {
        html += "<div class='ch-items'>" + ph.items.map((it) => "<div class='ch-item c-" + (it.c || accent) + "'><div class='it-rail'><span class='it-ico'></span></div><div class='it-body'><div class='it-eyebrow'>" + esc(it.eyebrow || "") + "</div><div class='it-text'>" + esc(it.text || "") + "</div></div></div>").join("") + "</div>";
      }
      box.innerHTML = html;
      copy.appendChild(box);
      const words = buildRuns($(".ch-title", box), ph.title);
      const subWords = ph.subtitle ? buildRuns($(".ch-sub", box), typeof ph.subtitle === "string" ? [{ t: ph.subtitle }] : ph.subtitle) : [];
      const items = Array.from(box.querySelectorAll(".ch-item"));
      return { ph, box, words, subWords, items };
    });
    const arrow = sc.arrow; // optional
    const caption = sc.caption ? el("div", "ch-caption", esc(sc.caption)) : null;
    if (caption) { caption.style.opacity = 0; root.appendChild(caption); }
    let tabs = null;
    if (sc.series) {
      const labels = sc.series.labels || ["01", "02", "03"];
      const idx = Math.max(0, Math.min(labels.length - 1, (sc.series.index || 1) - 1));
      tabs = el("div", "ch-tabs c-" + accent, labels.map((l, i) => "<div class='tab" + (i === idx ? " on" : "") + "'><span>" + esc(l) + "</span><i></i></div>").join(""));
      tabs.style.opacity = 0; root.appendChild(tabs);
    }
    const artImg = $(".ch-art img", root);
    const chDur = sc.end - sc.start;
    const camPan = sc.camPan || [56, -14];
    return {
      root,
      update(lt) {
        updateHud(root, lt);
        updateMotifs(root, lt);
        const mw = $(".ch-motif", root); if (mw) mw.style.opacity = easeOut(seg(lt, 0, 0.9)).toFixed(3);
        // card stack
        const c3 = $(".cards3d", root);
        if (c3) {
          const slabs = Array.from(c3.querySelectorAll(".slab"));
          const zs = [-88, -58, -28];
          slabs.forEach((s, i) => {
            const t0 = 0.15 + i * 0.18;
            const e = easeOutQuint(seg(lt, t0, 0.85));
            const drop = (-560 * (1 - e)) + Math.sin(lt * 1.15 + i * 0.9) * 5;
            s.style.transform = "translateY(" + drop.toFixed(1) + "px) rotateX(56deg) rotateZ(-28deg) translateZ(" + zs[i] + "px)";
            s.style.opacity = (0.001 + 0.999 * e).toFixed(3);
          });
          const top = $(".topcard", c3), plus = $(".plus", c3);
          const e2 = easeOutQuint(seg(lt, 0.85, 0.8));
          const drop2 = (-640 * (1 - e2)) + Math.sin(lt * 1.15 + 2.6) * 6;
          const tf = "translateY(" + drop2.toFixed(1) + "px) rotateX(56deg) rotateZ(-28deg) translateZ(2px)";
          top.style.transform = tf; plus.style.opacity = e2.toFixed(3);
          $(".stack", c3).style.transform = "rotateY(" + (Math.sin(lt * 0.6) * 1.6).toFixed(2) + "deg) rotateX(" + (Math.cos(lt * 0.5) * 1.2).toFixed(2) + "deg)";
          $(".stageglow", c3).style.opacity = (0.75 + 0.2 * Math.sin(lt * 1.7)).toFixed(3);
        }
        if (artImg) {
          const p = easeOut(seg(lt, 0, 0.9));
          const u = chDur > 0 ? lt / chDur : 0;
          artImg.style.transform = "scale(" + (1.06 - 0.03 * easeOut(seg(lt, 0, 6)) + 0.012 * u).toFixed(4) + ") translate(" + (camPan[0] * (u - 0.5)).toFixed(1) + "px," + (camPan[1] * (u - 0.5)).toFixed(1) + "px)";
          artImg.style.opacity = p.toFixed(3);
        }
        phNodes.forEach((n, idx) => {
          const nextAt = idx + 1 < phases.length ? phases[idx + 1].at : Infinity;
          const pin = easeOut(seg(lt, n.ph.at, 0.42));
          const pout = idx + 1 < phases.length ? easeOut(seg(lt, nextAt - 0.26, 0.24)) : 0;
          const vis = pin * (1 - pout);
          n.box.style.display = vis <= 0.001 ? "none" : "block";
          if (vis <= 0.001) return;
          n.box.style.opacity = vis.toFixed(3);
          const lt2 = lt - n.ph.at;
          revealWords(n.words, lt2, 0.05, { stagger: 0.075, dur: 0.58 });
          if (n.subWords.length) revealWords(n.subWords, lt2, 0.5, { stagger: 0.06, dur: 0.55, dist: 18 });
          n.items.forEach((it, i) => {
            const at = n.ph.itemsAt ? n.ph.itemsAt[i] : 0.9 + i * 2.4;
            revealEl(it, lt2, at, 0.5, 20);
          });
        });
        if (caption) {
          const p = seg(lt, sc.captionAt == null ? 99 : sc.captionAt, 0.45);
          caption.style.opacity = easeOut(p).toFixed(3);
          caption.style.transform = "translateY(" + (14 * (1 - easeOut(p))).toFixed(2) + "px)";
        }
        if (tabs) {
          const e = easeOut(seg(lt, 0.55, 0.5));
          tabs.style.opacity = e.toFixed(3);
          tabs.style.transform = "translateY(" + (12 * (1 - e)).toFixed(2) + "px)";
          Array.from(tabs.querySelectorAll(".tab i")).forEach((bar, i) => {
            const on = tabs.querySelectorAll(".tab")[i].classList.contains("on");
            bar.style.width = (on ? 44 : 26).toFixed(0) + "px";
          });
        }
      },
    };
  };

  /* ---------- PAPER (light) ---------- */
  R.paper = function (sc) {
    const root = el("div", "scene");
    let fan = "";
    (sc.pages || []).forEach((p, i) => {
      fan += "<div class='pg' data-i='" + i + "'><img src='" + p + "' alt=''></div>";
    });
    root.innerHTML = (sc.watermark ? "<div class='lt-mark'>" + esc(sc.watermark) + "</div>" : "") +
      "<div class='paperfan'>" + fan + "</div>" +
      "<div class='lt-copy'>" +
      "<div class='eyebrow lt-eyebrow'>" + esc(sc.eyebrow || "") + "</div>" +
      "<div class='lt-title runs'></div>" +
      (sc.authors ? "<div class='lt-authors'>" + sc.authors.map((a) => "<span>" + fmtName(a) + "</span>").join("") + "</div>" : "") +
      (sc.stats ? "<div class='lt-stats'>" + sc.stats.map((s) => "<div class='lt-stat'><div class='num c-" + (s.c || "green") + "'>0</div><div class='cap'>" + esc(s.l) + "</div></div>").join("") + "</div>" : "") +
      "</div>";
    const words = buildRuns($(".lt-title", root), sc.title);
    if (sc.titlePx) $(".lt-title", root).style.fontSize = sc.titlePx + "px";
    const eyebrow = $(".lt-eyebrow", root), authors = $(".lt-authors", root);
    const pgs = Array.from(root.querySelectorAll(".pg"));
    const statEls = Array.from(root.querySelectorAll(".lt-stat"));
    // layout pages: base transforms from sc.pages layout or defaults
    const layout = sc.pageLayout || [{ x: 150, y: 20, r: -3, z: 1 }, { x: 30, y: 60, r: 4, z: 2 }];
    return {
      root,
      update(lt) {
        if (eyebrow) revealEl(eyebrow, lt, 0.1, 0.4, 8);
        revealWords(words, lt, 0.16, { stagger: 0.055, dur: 0.55 });
        if (authors) revealEl(authors, lt, 0.85, 0.5, 14);
        pgs.forEach((pg, i) => {
          const L = layout[i] || layout[layout.length - 1];
          const e = easeOutQuint(seg(lt, 0.15 + i * 0.14, 1.1));
          const float = Math.sin(lt * 0.9 + i * 1.6) * 7;
          const dx = (1 - e) * 170;
          const dy = (1 - e) * 30 + float;
          pg.style.left = L.x + "px"; pg.style.top = L.y + "px";
          pg.style.zIndex = L.z;
          pg.style.opacity = e.toFixed(3);
          pg.style.transform = "translate(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px) rotate(" + (L.r + (1 - e) * 5).toFixed(2) + "deg)";
        });
        statEls.forEach((s, i) => {
          const st = sc.stats[i];
          const t0 = (sc.statsAt || 2.0) + i * 0.42;
          const e = easeOut(seg(lt, t0, 0.95));
          s.style.opacity = easeOut(seg(lt, t0 - 0.15, 0.4)).toFixed(3);
          s.style.transform = "translateY(" + (16 * (1 - easeOut(seg(lt, t0 - 0.15, 0.45)))).toFixed(2) + "px)";
          $(".num", s).textContent = fmt(st.v * e, st.d || 0);
        });
      },
    };
  };

  /* ---------- MATRIX (light) ---------- */
  R.matrix = function (sc) {
    const root = el("div", "scene");
    const title = el("div", "lt-title runs");
    title.style.cssText = "position:absolute;left:96px;top:152px;width:560px;font-size:86px;z-index:5";
    root.appendChild(title);
    const words = buildRuns(title, sc.title);
    const eyebrow = el("div", "eyebrow lt-eyebrow", esc(sc.eyebrow || ""));
    eyebrow.style.cssText = "position:absolute;left:96px;top:108px;z-index:5;margin:0";
    // note bottom-left focus
    let focusBox = null;
    if (sc.focus) {
      focusBox = el("div", "mx-focus", "<div class='fq'>" + esc(sc.focus.q || "") + "</div><div class='ft'>" + esc(sc.focus.title || "") + "</div><div class='fs'>" + esc(sc.focus.sub || "") + "</div>");
      focusBox.style.opacity = 0; root.appendChild(focusBox);
    }
    const gridwrap = el("div", "mx-gridwrap");
    const cols = "<div class='mx-cols'>" + sc.columns.map((c) => "<div class='mx-colh'>" + esc(c) + "</div>").join("") + "</div>";
    const rows = sc.rows.map((r) => {
      const cells = r.cells.map((cell) => {
        const toks = String(cell).trim().split(/\s+/).filter(Boolean);
        if (toks.length === 1 && (toks[0] === "-" || toks[0] === "—")) return "<div class='mx-cell'><span class='mx-dash'>—</span></div>";
        return "<div class='mx-cell'>" + toks.map((tk) => "<span class='chip " + tk + "'>" + tk + "</span>").join("") + "</div>";
      }).join("");
      return "<div class='mx-row'><div class='rl'>" + esc(r.label) + "</div><div class='cells'>" + cells + "</div></div>";
    }).join("");
    gridwrap.innerHTML = cols + rows;
    if (sc.legend && sc.legend.length) {
      const lg = el("div", "mx-legend", sc.legend.map((x) => "<span class='lg'><span class='chip " + esc(x.code) + "'>" + esc(x.code) + "</span>" + esc(x.label) + "</span>").join(""));
      gridwrap.appendChild(lg);
    }
    if (sc.note) {
      const nt = el("div", "mx-note", esc(sc.note));
      gridwrap.appendChild(nt);
    }
    const wrap = el("div", "mx-wrap", "");
    wrap.appendChild(gridwrap);
    root.appendChild(wrap);
    const rowEls = Array.from(gridwrap.querySelectorAll(".mx-row"));
    const rowStagger = sc.rowStagger == null ? 0.085 : sc.rowStagger;
    return {
      root,
      update(lt) {
        revealEl(eyebrow, lt, 0.05, 0.4, 8);
        revealWords(words, lt, 0.12, { stagger: 0.07, dur: 0.55 });
        wrap.style.opacity = easeOut(seg(lt, 0.35, 0.5)).toFixed(3);
        rowEls.forEach((r, i) => {
          const e = easeOut(seg(lt, 0.55 + i * rowStagger, 0.42));
          r.style.opacity = e.toFixed(3);
          r.style.transform = "translateX(" + (-16 * (1 - e)).toFixed(2) + "px)";
        });
        if (sc.focus) {
          const f = sc.focus;
          const fo = easeInOut(seg(lt, f.at, 0.6));
          rowEls.forEach((r, i) => {
            if (i === f.row) r.style.background = "linear-gradient(90deg, color-mix(in srgb, var(--amber) 20%, transparent), transparent)";
            else r.style.opacity = lerp(1, 0.18, fo).toFixed(3);
          });
          if (focusBox) {
            const e = easeOut(seg(lt, f.at + 0.25, 0.5));
            focusBox.style.opacity = e.toFixed(3);
            focusBox.style.transform = "translateY(" + (16 * (1 - e)).toFixed(2) + "px)";
          }
          wrap.style.opacity = easeOut(seg(lt, 0.35, 0.5)).toFixed(3);
        }
      },
    };
  };

  /* ---------- CHART (light) ---------- */
  R.chart = function (sc) {
    const root = el("div", "scene");
    const box = el("div", "chart");
    box.innerHTML =
      "<div class='chart-head'><div><div class='eyebrow lt-eyebrow' style='margin-bottom:22px'>" + esc(sc.eyebrow || "") + "</div><div class='chart-title runs'></div></div>" +
      "<div class='chart-meta'>" + (sc.meta || []).map((m, i) => "<div class='" + (i === 0 ? "" : "m2") + "'>" + esc(m) + "</div>").join("") + "</div></div>" +
      "<div class='chart-th'><div class='c1'>" + esc(sc.headers ? sc.headers[0] : "Route") + "</div><div class='c2'>" + esc(sc.headers ? sc.headers[1] : "Total steps") + "</div><div class='c3'>" + esc(sc.headers ? sc.headers[2] : "Passes") + "</div></div>" +
      "<div class='chart-rows'>" + sc.rows.map((r, i) => { if (r.steps == null && r.value != null) r.steps = r.value; if (r.passes == null && r.secondary != null) r.passes = r.secondary; return "<div class='crow' data-i='" + i + "'><div class='c1'><div class='key c-" + r.color + "'>" + esc(r.key || "") + "</div><div><div class='rl'>" + esc(r.label) + "</div>" + (r.sub ? "<div class='rs'>" + esc(r.sub) + "</div>" : "") + "</div></div><div class='c2'><div class='bar' style='background:" + (r.barColor || "var(--green)") + "'></div><div class='val" + (i === 0 ? " box" : "") + "'>0</div></div><div class='c3 c-" + r.color + "'>0</div></div>"; }).join("") + "</div>" +
      (sc.delta ? "<div class='delta'><div class='dl'>" + esc(sc.delta.label) + "</div><div class='dv'>" + esc(sc.delta.values[0]) + "</div><div class='dv'>" + esc(sc.delta.values[1]) + "</div></div>" : "");
    root.appendChild(box);
    const words = buildRuns($(".chart-title", box), sc.title);
    const eyebrow = $(".chart-head .eyebrow", box), meta = $(".chart-meta", box), th = $(".chart-th", box);
    const crowEls = Array.from(box.querySelectorAll(".crow"));
    const deltaEl = $(".delta", box);
    const scaleMax = sc.scaleMax || Math.max.apply(null, sc.rows.map((r) => r.steps).concat(sc.scale || [])) * 1.02;
    const maxBar = 960;
    return {
      root,
      update(lt) {
        revealEl(eyebrow, lt, 0.05, 0.4, 8);
        revealWords(words, lt, 0.12, { stagger: 0.07, dur: 0.55 });
        revealEl(meta, lt, 0.35, 0.5, 10);
        revealEl(th, lt, 0.5, 0.45, 8);
        crowEls.forEach((row, i) => {
          const r = sc.rows[i];
          const t0 = r.at == null ? 1.2 + i * 2.2 : r.at;
          const e = easeOut(seg(lt, t0, 0.45));
          row.style.opacity = e.toFixed(3);
          row.style.transform = "translateY(" + (14 * (1 - e)).toFixed(2) + "px)";
          const pb = easeInOut(seg(lt, t0 + 0.15, 1.05));
          const bar = $(".bar", row), val = $(".val", row), pass = $(".c3", row);
          bar.style.width = (pb * (r.steps / scaleMax) * maxBar).toFixed(1) + "px";
          val.textContent = fmt(r.steps * pb, r.decimals || 0);
          pass.textContent = fmt(r.passes * easeOut(seg(lt, t0 + 0.25, 1.0)), r.passDecimals || 0);
        });
        if (deltaEl) {
          const t0 = sc.delta.at == null ? 8.5 : sc.delta.at;
          const e = easeOut(seg(lt, t0, 0.55));
          deltaEl.style.opacity = e.toFixed(3);
          deltaEl.style.transform = "translateY(" + (30 * (1 - e)).toFixed(2) + "px)";
          deltaEl.style.display = e <= 0.001 ? "none" : "flex";
        }
      },
    };
  };

  /* ---------- GAUGE (light) ---------- */
  R.gauge = function (sc) {
    const root = el("div", "scene");
    const g = sc.gauge, st = sc.stat;
    const Rr = 188, C = 2 * Math.PI * Rr;
    const wrap = el("div", "g-wrap");
    wrap.innerHTML =
      "<div class='eyebrow lt-eyebrow' style='margin-bottom:22px'>" + esc(sc.eyebrow || "") + "</div>" +
      "<div class='g-title runs'></div>" +
      "<div class='g-ringwrap'><svg viewBox='0 0 460 460'>" +
      "<circle cx='230' cy='230' r='" + Rr + "' stroke='var(--gauge-track)' stroke-width='16' fill='none'/>" +
      "<circle class='g-arc' cx='230' cy='230' r='" + Rr + "' stroke='var(--green)' stroke-width='16' fill='none' stroke-linecap='round' transform='rotate(-90 230 230)' stroke-dasharray='0 " + C.toFixed(1) + "'/>" +
      "</svg><div class='g-center'><div class='g-num'>0</div><div class='g-den'>/ " + g.max + "</div>" + (g.note ? "<div class='g-note'>" + esc(g.note) + "</div>" : "") + "</div></div>" +
      "<div class='g-stat'><div class='lbl'>" + esc(st.label) + "</div><div class='g-bigline'><div class='g-big'>+" + st.from.toFixed(2) + "</div><div class='g-unit'>" + esc(st.unit) + "</div></div>" +
      "<div class='g-ci'><span class='ci-lbl'>" + esc(sc.ci.text) + "</span><span class='chipv'>" + esc(sc.ci.from) + "</span><span style='opacity:.6'>to</span><span class='chipv'>" + esc(sc.ci.to) + "</span></div></div>" +
      (sc.caption ? "<div class='g-caption'>" + esc(sc.caption) + "</div>" : "") +
      (sc.footnote ? "<div class='g-foot'>" + esc(sc.footnote) + "</div>" : "");
    root.appendChild(wrap);
    const words = buildRuns($(".g-title", wrap), sc.title);
    const eyebrow = $(".g-wrap > .eyebrow", wrap);
    const arc = $(".g-arc", wrap), num = $(".g-num", wrap), big = $(".g-big", wrap), den = $(".g-den", wrap), note = $(".g-note", wrap);
    const ci = $(".g-ci", wrap), cap = $(".g-caption", wrap), foot = $(".g-foot", wrap);
    return {
      root,
      update(lt) {
        revealEl(eyebrow, lt, 0.05, 0.4, 8);
        revealWords(words, lt, 0.12, { stagger: 0.07, dur: 0.55 });
        const p = easeInOut(seg(lt, g.at, g.dur));
        const curr = lerp(g.from, g.to, p);
        arc.setAttribute("stroke-dasharray", (curr / g.max * C).toFixed(1) + " " + C.toFixed(1));
        num.textContent = Math.round(curr);
        const ps = easeInOut(seg(lt, st.at, st.dur || 2.2));
        const v = lerp(st.from, st.to, ps);
        big.textContent = "+" + v.toFixed(2);
        den.style.opacity = easeOut(seg(lt, g.at - 0.2, 0.4)).toFixed(3);
        if (note) note.style.opacity = easeOut(seg(lt, g.at + 0.3, 0.5)).toFixed(3);
        ci.style.opacity = easeOut(seg(lt, sc.ci.at, 0.5)).toFixed(3);
        ci.style.transform = "translateY(" + (12 * (1 - easeOut(seg(lt, sc.ci.at, 0.5)))).toFixed(2) + "px)";
        if (cap) { const e = easeOut(seg(lt, sc.captionAt == null ? 6.5 : sc.captionAt, 0.55)); cap.style.opacity = e.toFixed(3); cap.style.transform = "translateY(" + (26 * (1 - e)).toFixed(2) + "px)"; }
        if (foot) revealEl(foot, lt, 0.6, 0.5, 6);
      },
    };
  };

  /* ---------- FORK (dark) ---------- */
  R.fork = function (sc) {
    const root = el("div", "scene");
    root.appendChild(el("div", "hudwrap", hudSVG("fk" + sc.start, 1180, 560)));
    const head = el("div", "fk-title");
    head.innerHTML = (sc.eyebrow ? "<div class='eyebrow fk-eyebrow c-" + (sc.eyebrowColor || "mint") + "' style='margin-bottom:24px'>" + esc(sc.eyebrow) + "</div>" : "") +
      "<div class='t1 runs'></div>" + (sc.subtitle ? "<div class='t2 runs'></div>" : "");
    root.appendChild(head);
    const words = buildRuns($(".t1", head), sc.title);
    const subWords = sc.subtitle ? buildRuns($(".t2", head), sc.subtitle) : [];
    const eyebrow = $(".fk-eyebrow", head);
    const cx = 960, y = 588;
    const x0 = 250, fx = 700, x1 = 1560;
    const ys = [470, 706];
    const dTrunk = "M " + x0 + " " + y + " L " + fx + " " + y;
    const dBranch = [
      "M " + fx + " " + y + " C " + (fx + 150) + " " + y + " " + (fx + 130) + " " + ys[0] + " " + (fx + 300) + " " + ys[0] + " L " + x1 + " " + ys[0],
      "M " + fx + " " + y + " C " + (fx + 150) + " " + y + " " + (fx + 130) + " " + ys[1] + " " + (fx + 300) + " " + ys[1] + " L " + x1 + " " + ys[1],
    ];
    const svg = "<svg class='fk-svg' viewBox='0 0 1920 1080' fill='none' style='opacity:0'>" +
      "<path class='fk-trunk' d='" + dTrunk + "' stroke='var(--muted-d)' stroke-width='3' pathLength='1' stroke-dasharray='1 1' stroke-dashoffset='1'/>" +
      sc.branches.map((b, i) => "<path class='fk-br fk-br-" + i + "' d='" + dBranch[i] + "' stroke='" + (b.color === "amber" ? "var(--amber)" : b.color === "coral" ? "var(--coral)" : "var(--mint)") + "' stroke-width='4' stroke-linecap='round' pathLength='1' stroke-dasharray='1 1' stroke-dashoffset='1'/>").join("") +
      "<circle class='fk-dot0' cx='" + x0 + "' cy='" + y + "' r='12' fill='var(--amber)'/>" +
      "<circle class='fk-dotf' cx='" + fx + "' cy='" + y + "' r='10' fill='var(--ink-d)'/>" +
      sc.branches.map((b, i) => "<circle class='fk-dot fk-dot-" + i + "' cx='" + x1 + "' cy='" + ys[i] + "' r='14' fill='" + (b.color === "amber" ? "var(--amber)" : b.color === "coral" ? "var(--coral)" : "var(--mint)") + "'/>").join("") +
      "</svg>";
    const svgWrap = el("div", "", svg);
    root.appendChild(svgWrap.firstChild);
    const labels = sc.branches.map((b, i) => {
      const l = el("div", "fk-label c-" + b.color, esc(b.label) + (b.sub ? "<small>" + esc(b.sub) + "</small>" : ""));
      l.style.left = (fx + 330) + "px"; l.style.top = (ys[i] + (i === 0 ? -96 : 24)) + "px"; l.style.opacity = 0;
      root.appendChild(l); return l;
    });
    const sl = el("div", "fk-label", esc(sc.startLabel || "Start") + "<small>" + esc(sc.startSub || "") + "</small>");
    sl.style.left = (x0 - 16) + "px"; sl.style.top = (y + 40) + "px"; sl.style.opacity = 0; root.appendChild(sl);
    const elx0 = $(".fk-dot0", root), elxf = $(".fk-dotf", root);
    const caps = (sc.captions && sc.captions.length ? sc.captions : (sc.caption ? [{ at: sc.captionAt == null ? 6 : sc.captionAt, text: sc.caption }] : []))
      .map((c) => { const e = el("div", "ch-caption", esc(c.text)); e.style.opacity = 0; root.appendChild(e); return { at: c.at == null ? 6 : c.at, e }; });
    const tDraw = sc.drawAt == null ? 1.2 : sc.drawAt;
    return {
      root,
      update(lt) {
        updateHud(root, lt);
        if (eyebrow) revealEl(eyebrow, lt, 0.05, 0.4, 8);
        revealWords(words, lt, 0.12, { stagger: 0.07, dur: 0.55 });
        if (subWords.length) revealWords(subWords, lt, 0.5, { stagger: 0.065, dur: 0.55 });
        const svg = $(".fk-svg", root);
        svg.style.opacity = easeOut(seg(lt, tDraw - 0.3, 0.3)).toFixed(3);
        const p0 = easeInOut(seg(lt, tDraw, 0.75));
        $(".fk-trunk", svg).setAttribute("stroke-dashoffset", (1 - p0).toFixed(3));
        sl.style.opacity = easeOut(seg(lt, tDraw + 0.3, 0.4)).toFixed(3);
        elx0.setAttribute("opacity", easeOut(seg(lt, tDraw, 0.3)).toFixed(3));
        elxf.setAttribute("opacity", easeOut(seg(lt, tDraw + 0.7, 0.25)).toFixed(3));
        sc.branches.forEach((b, i) => {
          const tb = tDraw + 0.8 + i * 0.38;
          const pb = easeInOut(seg(lt, tb, 0.85));
          $(".fk-br-" + i, svg).setAttribute("stroke-dashoffset", (1 - pb).toFixed(3));
          $(".fk-dot-" + i, svg).setAttribute("opacity", easeOut(seg(lt, tb + 0.75, 0.25)).toFixed(3));
          const e = revealEl(labels[i], lt, tb + 0.55, 0.45, 16);
          labels[i].style.opacity = e.toFixed(3);
        });
        caps.forEach((c, i) => {
          const nextAt = i + 1 < caps.length ? caps[i + 1].at : Infinity;
          const pin = easeOut(seg(lt, c.at, 0.5));
          const pout = easeInOut(seg(lt, nextAt, 0.3));
          c.e.style.opacity = (pin * (1 - pout)).toFixed(3);
          c.e.style.transform = "translateY(" + (14 * (1 - pin) - 10 * pout).toFixed(2) + "px)";
        });
      },
    };
  };

  /* ---------- LANES (dark flow) ---------- */
  R.lanes = function (sc) {
    const root = el("div", "scene");
    root.appendChild(el("div", "hudwrap", hudSVG("ln" + sc.start, 1480, 560)));
    const head = el("div", "ln-title", (sc.eyebrow ? "<div class='eyebrow fk-eyebrow c-" + (sc.eyebrowColor || "mint") + "' style='margin-bottom:24px'>" + esc(sc.eyebrow) + "</div>" : "") + "<div class='t1 runs'></div>" + (sc.subtitle ? "<div class='ln-sub'>" + esc(sc.subtitle) + "</div>" : ""));
    root.appendChild(head);
    const words = buildRuns($(".t1", head), sc.title), eyebrow = $(".fk-eyebrow", head);
    const laneYs = [520, 690], LX0 = 470, LX1 = 1610;
    const stepX = (si, n) => LX0 + (LX1 - LX0) * (n <= 1 ? 0 : si / (n - 1));
    const svgParts = [], boxes = [];
    sc.lanes.forEach((ln, li) => {
      const col = ln.color === "amber" ? "var(--amber)" : ln.color === "coral" ? "var(--coral)" : "var(--mint)";
      svgParts.push("<path class='ln-line ln-line-" + li + "' d='M " + LX0 + " " + laneYs[li] + " L " + LX1 + " " + laneYs[li] + "' stroke='" + col + "' stroke-width='4' stroke-linecap='round' pathLength='1' stroke-dasharray='1 1' stroke-dashoffset='1' opacity='.9'/>");
      ln.steps.forEach((st, si) => {
        const x = stepX(si, ln.steps.length);
        svgParts.push("<circle class='ln-node ln-node-" + li + "-" + si + "' cx='" + x + "' cy='" + laneYs[li] + "' r='9' fill='" + col + "' opacity='0'/>");
      });
    });
    // optional time axis: start / deadline rules + end rings (film: START CLOCK … DEADLINE)
    const AX = sc.axis || null;
    if (AX) {
      const y0 = laneYs[0] - 78, y1 = laneYs[laneYs.length - 1] + 86;
      svgParts.push("<path class='ln-axisline' d='M " + LX0 + " " + y0 + " V " + y1 + " M " + LX1 + " " + y0 + " V " + y1 + "' stroke='var(--muted-d)' stroke-width='2' opacity='.42'/>");
      sc.lanes.forEach((ln, li) => {
        const col = ln.color === "amber" ? "var(--amber)" : ln.color === "coral" ? "var(--coral)" : "var(--mint)";
        svgParts.push("<circle class='ln-end ln-end-" + li + "' cx='" + LX1 + "' cy='" + laneYs[li] + "' r='15' fill='none' stroke='" + col + "' stroke-width='4' opacity='0'/>"
          + "<circle class='ln-end ln-end-" + li + "' cx='" + LX1 + "' cy='" + laneYs[li] + "' r='6' fill='" + col + "' opacity='0'/>");
      });
    }
    const svg = "<svg class='ln-svg' viewBox='0 0 1920 1080' fill='none'>" + svgParts.join("") + "</svg>";
    const sw = el("div", "", svg); root.appendChild(sw.firstChild);
    const axisEls = [];
    if (AX) {
      const a0 = el("div", "ln-axis", esc(AX.start || "START")); a0.style.left = (LX0 - 2) + "px"; a0.style.top = (laneYs[0] - 122) + "px"; a0.style.opacity = 0; root.appendChild(a0);
      const a1 = el("div", "ln-axis", esc(AX.end || "DEADLINE")); a1.style.right = (1920 - LX1 - 2) + "px"; a1.style.top = (laneYs[0] - 122) + "px"; a1.style.opacity = 0; root.appendChild(a1);
      axisEls.push(a0, a1);
    }
    sc.lanes.forEach((ln, li) => {
      const lab = el("div", "ln-lbl c-" + ln.color, esc(ln.label)); lab.style.left = "96px"; lab.style.top = (laneYs[li] - 18) + "px"; lab.style.opacity = 0; root.appendChild(lab);
      ln.steps.forEach((st, si) => {
        const x = stepX(si, ln.steps.length);
        const bx = el("div", "ln-box", "<div class='bt'>" + esc(st.l) + "</div>" + (st.sub ? "<div class='bs c-" + ln.color + "'>" + esc(st.sub) + "</div>" : ""));
        bx.style.left = (x - 96) + "px"; bx.style.top = (laneYs[li] + 28) + "px"; bx.style.opacity = 0; root.appendChild(bx);
        boxes.push({ bx, lab, li, si, at: st.at });
      });
    });
    const caps = (sc.captions && sc.captions.length ? sc.captions : (sc.caption ? [{ at: sc.captionAt == null ? 5 : sc.captionAt, text: sc.caption }] : []))
      .map((c) => { const e = el("div", "ch-caption", esc(c.text)); e.style.opacity = 0; root.appendChild(e); return { at: c.at == null ? 5 : c.at, e }; });
    return {
      root,
      update(lt) {
        updateHud(root, lt);
        if (eyebrow) revealEl(eyebrow, lt, 0.05, 0.4, 8);
        revealWords(words, lt, 0.12, { stagger: 0.07, dur: 0.55 });
        if (sc.subtitle) revealEl($(".ln-sub", head), lt, 0.55, 0.45, 10);
        axisEls.forEach((a, i) => { const e = easeOut(seg(lt, 0.45 + i * 0.15, 0.5)); a.style.opacity = e.toFixed(3); });
        sc.lanes.forEach((ln, li) => {
          const t0 = (ln.at == null ? 1.0 + li * 0.5 : ln.at);
          const pl = easeInOut(seg(lt, t0, 1.5));
          $(".ln-line-" + li, root).setAttribute("stroke-dashoffset", (1 - pl).toFixed(3));
        });
        boxes.forEach((b) => {
          const t0 = b.at == null ? 1.0 + b.li * 0.5 + b.si * 0.45 : b.at;
          const e = easeOut(seg(lt, t0, 0.45));
          b.bx.style.opacity = e.toFixed(3);
          b.bx.style.transform = "translateY(" + (14 * (1 - e)).toFixed(2) + "px)";
          if (b.si === 0) b.lab.style.opacity = e.toFixed(3);
          const node = $(".ln-node-" + b.li + "-" + b.si, root); if (node) node.setAttribute("opacity", e.toFixed(3));
        });
        if (AX) sc.lanes.forEach((ln, li) => {
          const t0 = (ln.at == null ? 1.0 + li * 0.5 : ln.at);
          const e = easeOut(seg(lt, t0 + 1.3, 0.4));
          root.querySelectorAll(".ln-end-" + li).forEach((n) => n.setAttribute("opacity", (e * (n.getAttribute("r") === "15" ? 0.9 : 1)).toFixed(3)));
        });
        caps.forEach((c, i) => {
          const nextAt = i + 1 < caps.length ? caps[i + 1].at : Infinity;
          const pin = easeOut(seg(lt, c.at, 0.5));
          const pout = easeInOut(seg(lt, nextAt, 0.3));
          c.e.style.opacity = (pin * (1 - pout)).toFixed(3);
          c.e.style.transform = "translateY(" + (14 * (1 - pin) - 10 * pout).toFixed(2) + "px)";
        });
      },
    };
  };

  /* ---------- OUTRO (light) ---------- */
  R.outro = function (sc) {
    const root = el("div", "scene");
    const qrs = (sc.qr || []).map((q) => "<div class='ou-q'><div class='card'><img src='" + q.img + "' alt=''></div><div class='ql'>" + esc(q.label) + "</div><div class='qs'>" + esc(q.sub) + "</div></div>").join("");
    const foot = sc.footer ? "<div class='ou-foot'>" + sc.footer.map((f, i) => "<div class='fitem'>" + (f.logo ? "<img class='flogo' src='" + f.logo + "' alt=''>" : "<div class='dot'>" + esc(f.mark || "U") + "</div>") + "<div>" + esc(f.name) + "<small>" + esc(f.sub || "") + "</small></div></div>" + (i < sc.footer.length - 1 ? "<div class='fdiv'></div>" : "")).join("") + "</div>" : "";
    root.innerHTML =
      "<div class='ou-title'><div class='t1 runs'></div><div class='ou-sub'>" + esc(sc.subtitle).replace(/\n/g, "<br>") + "</div>" +
      "<div class='ou-authors'>" + (sc.authors || []).map((a) => "<span>" + fmtName(a) + "</span>").join("") + "</div>" +
      (sc.affiliations && sc.affiliations.length ? "<div class='ou-affil'>" + sc.affiliations.map((a) => "<span>" + esc(a) + "</span>").join("") + "</div>" : "") +
      (sc.legend && sc.legend.length ? "<div class='ou-legend'>" + sc.legend.map((a) => "<span>" + esc(a) + "</span>").join("") + "</div>" : "") +
      "</div>" +
      "<div class='ou-qr'>" + qrs + "</div>" +
      "<div class='ou-tricolor'><i style='background:var(--green)'></i><i style='background:var(--gold-d)'></i><i style='background:var(--red-d)'></i></div>" + foot;
    const words = buildRuns($(".ou-title .t1", root), sc.title);
    if (sc.titlePx) $(".ou-title .t1", root).style.fontSize = sc.titlePx + "px";
    const sub = $(".ou-sub", root), authors = $(".ou-authors", root);
    const qrEls = Array.from(root.querySelectorAll(".ou-q")), tri = $(".ou-tricolor", root), footEl = $(".ou-foot", root);
    const affil = $(".ou-affil", root), legend = $(".ou-legend", root);
    return {
      root,
      update(lt) {
        revealWords(words, lt, 0.1, { stagger: 0.055, dur: 0.55 });
        revealEl(sub, lt, 0.55, 0.5, 14);
        revealEl(authors, lt, 0.85, 0.5, 12);
        if (affil) revealEl(affil, lt, 1.02, 0.5, 10);
        if (legend) revealEl(legend, lt, 1.16, 0.5, 10);
        qrEls.forEach((q, i) => {
          const e = easeOut(seg(lt, 0.4 + i * 0.16, 0.6));
          q.style.opacity = e.toFixed(3);
          q.style.transform = "translateY(" + (22 * (1 - e)).toFixed(2) + "px) scale(" + (0.96 + 0.04 * e).toFixed(3) + ")";
        });
        tri.style.opacity = easeOut(seg(lt, 1.1, 0.5)).toFixed(3);
        if (footEl) { const e = easeOut(seg(lt, 0.08, 0.36)); footEl.style.transform = "translateY(" + (40 * (1 - e)).toFixed(2) + "px)"; footEl.style.opacity = e.toFixed(3); }
      },
    };
  };

  /* ============================================================
     ENGINE CORE
     ============================================================ */
  const state = { story: null, scenes: [], fx: {}, stars: [], lastT: 0 };

  function buildChrome() {
    const hdr = el("div", "hdr dark");
    hdr.innerHTML = "<div class='brandbox'>" + brandMarkSVG("currentColor") + "<span class='brandname'></span><span class='brandbar'></span><span class='brandsub'></span></div><div class='chapter'></div>";
    document.getElementById("scenes").appendChild(hdr);
    const ruler = el("div", "ruler dark");
    let ticks = "<div class='ticks'>";
    for (let i = 0; i < 145; i++) {
      const isMajor = i % 12 === 0;
      ticks += "<div class='tick' style='left:" + (i / 144 * 100).toFixed(3) + "%;height:" + (isMajor ? 22 : 10) + "px;width:" + (isMajor ? 2 : 1.2) + "px'></div>";
    }
    ticks += "</div><div class='fill'></div><div class='knob'></div>";
    ruler.innerHTML = ticks;
    document.getElementById("scenes").appendChild(ruler);
    state.fx.hdr = hdr; state.fx.ruler = ruler;
  }

  function initStars() {
    const rnd = mulberry32(20261219);
    state.stars = [];
    for (let i = 0; i < 210; i++) {
      state.stars.push({ x: rnd() * W, y: rnd() * H, r: 0.5 + rnd() * 1.5, a: 0.18 + rnd() * 0.55, sp: 0.4 + rnd() * 1.6, ph: rnd() * 6.28, big: rnd() > 0.9 });
    }
  }
  function drawStars(t) {
    const c = document.getElementById("stars"), ctx = c.getContext("2d");
    ctx.clearRect(0, 0, W, H);
    state.stars.forEach((s) => {
      const tw = 0.55 + 0.45 * Math.sin(t * s.sp + s.ph);
      const x = (s.x + t * 2.0 * (s.big ? 0.4 : 1)) % W;
      ctx.beginPath();
      ctx.fillStyle = "rgba(" + state.theme.fx.star + ", " + (s.a * tw).toFixed(3) + ")";
      ctx.arc(x, s.y, s.r, 0, 6.2832);
      ctx.fill();
      if (s.big) {
        ctx.beginPath();
        ctx.fillStyle = "rgba(" + state.theme.fx.starGlow + ", " + (0.05 * tw).toFixed(3) + ")";
        ctx.arc(x, s.y, s.r * 6, 0, 6.2832);
        ctx.fill();
      }
    });
  }

  function setupFX() {
    const fx = document.getElementById("fx");
    const flash = el("div"); flash.id = "fx-flash"; fx.appendChild(flash);
    const tun = document.createElement("canvas"); tun.id = "fx-tunnel"; tun.width = W; tun.height = H; fx.appendChild(tun);
    state.fx.flash = flash; state.fx.tun = tun;
  }

  function drawTunnel(t, b) {
    const cv = state.fx.tun, ctx = cv.getContext("2d");
    const t0 = b - 0.98, t1 = b + 0.42;
    if (t < t0 || t > t1) { cv.style.opacity = 0; return; }
    cv.style.opacity = 1;
    const fadeOut = 1 - easeOut(seg(t, b + 0.02, 0.34));
    const p = (t - t0) / (b - t0); // 0..1 at boundary
    const cx = 960, cy = 566;
    ctx.clearRect(0, 0, W, H);
    // dark bg enters quickly
    const bgA = easeOut(seg(t, t0, 0.14));
    ctx.fillStyle = "rgba(" + state.theme.fx.tunnelBg + ", " + (bgA * fadeOut).toFixed(3) + ")";
    ctx.fillRect(0, 0, W, H);
    const rnd = mulberry32(77);
    // rays
    const rayGrow = 0.25 + 1.55 * Math.pow(clamp(p * 1.15), 1.6);
    const rayA = clamp(p * 2.4) * clamp((1 - clamp((p - 0.62) / 0.3)) * 1.1) * fadeOut;
    if (rayA > 0.01) {
      for (let i = 0; i < 130; i++) {
        const ang = rnd() * 6.2832, lenF = 0.45 + rnd() * 0.85, wd = 1.2 + rnd() * 3.6, gold = rnd() > 0.45;
        const inner = 60 + 80 * rnd();
        const outer = inner + 1150 * rayGrow * lenF;
        const x1 = cx + Math.cos(ang) * inner, y1 = cy + Math.sin(ang) * inner;
        const x2 = cx + Math.cos(ang) * outer, y2 = cy + Math.sin(ang) * outer;
        ctx.strokeStyle = gold ? "rgba(" + state.theme.fx.tunnelGold + ", " + (0.55 * rayA).toFixed(3) + ")" : "rgba(" + state.theme.fx.tunnelCyan + ", " + (0.45 * rayA).toFixed(3) + ")";
        ctx.lineWidth = wd; ctx.lineCap = "round";
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      }
    }
    // rings
    const ringA = clamp(p * 3) * clamp((1 - clamp((p - 0.7) / 0.28)) * 1.2) * fadeOut;
    if (ringA > 0.01) {
      for (let k = 0; k < 4; k++) {
        const rr = 70 + (k + 1) * 80 + 900 * Math.pow(clamp(p * 1.1), 2.2) * (0.65 + 0.2 * k);
        ctx.strokeStyle = "rgba(" + state.theme.fx.tunnelCyan + ", " + (0.5 * ringA / (1 + k * 0.35)).toFixed(3) + ")";
        ctx.lineWidth = 4 - k * 0.6;
        ctx.beginPath(); ctx.arc(cx, cy, rr, 0, 6.2832); ctx.stroke();
      }
    }
    // core glow + whiteout
    const core = easeInCubic(seg(p, 0.15, 0.62));
    const gr = ctx.createRadialGradient(cx, cy, 0, cx, cy, 120 + 880 * core);
    const whiteRGB = rgbStr(hexRgb(state.theme.fx.flashLight));
    gr.addColorStop(0, "rgba(" + whiteRGB + "," + (0.95 * core * fadeOut + 0.06).toFixed(3) + ")");
    gr.addColorStop(0.35, "rgba(" + state.theme.fx.tunnelCyan + "," + (0.35 * core * fadeOut).toFixed(3) + ")");
    gr.addColorStop(1, "rgba(" + state.theme.fx.tunnelCyan + ",0)");
    ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
    const white = easeInCubic(seg(p, 0.52, 0.3)) * fadeOut;
    if (white > 0.003) { ctx.fillStyle = "rgba(" + whiteRGB + "," + white.toFixed(3) + ")"; ctx.fillRect(0, 0, W, H); }
    // after boundary, hold white then fade to let new scene show
    if (t > b) {
      const hold = 1 - easeOut(seg(t, b + 0.02, 0.34));
      if (hold > 0.003) { ctx.fillStyle = "rgba(" + whiteRGB + "," + (0.97 * hold).toFixed(3) + ")"; ctx.fillRect(0, 0, W, H); }
    }
  }

  function applyWhip(t) {
    const scenes = state.scenes;
    for (let j = 1; j < scenes.length; j++) {
      const sc = scenes[j]; if ((sc.trans || "cut") !== "whip") continue;
      const b = sc.start, dir = sc.whipDir === "right" ? -1 : 1;
      const t0 = b - 0.18, t1 = b + 0.34;
      if (t < t0 || t > t1) continue;
      const prev = state.rendered[j - 1], cur = state.rendered[j];
      if (!prev || !cur) continue;
      if (t < b) {
        const e = easeInCubic(clamp((t - t0) / (b - t0)));
        prev.root.style.display = "block"; prev.root.style.zIndex = 15;
        prev.root.style.transform = "translateX(" + (dir * 660 * e).toFixed(1) + "px) scale(" + (1 + 0.07 * e).toFixed(4) + ")";
        prev.root.style.filter = "blur(" + (11 * e).toFixed(2) + "px)";
      } else {
        const e = easeOut(clamp((t - b) / (t1 - b)));
        cur.root.style.zIndex = 16;
        cur.root.style.transform = "translateX(" + (-dir * 760 * (1 - e)).toFixed(1) + "px) scale(" + (1.08 - 0.08 * e).toFixed(4) + ")";
        cur.root.style.filter = "blur(" + (13 * (1 - e)).toFixed(2) + "px)";
      }
    }
  }

  function updateFX(t) {
    const scenes = state.scenes;
    // curtains & flashes
    let activeCurtain = null, flashA = 0, flashColor = "#fff";
    for (let j = 1; j < scenes.length; j++) {
      const sc = scenes[j], b = sc.start, tr = sc.trans || "cut";
      if (tr === "curtain") {
        const t0 = b - 0.32, t1 = b + 0.24;
        const u = (t - t0) / (t1 - t0);
        if (u > 0 && u < 1) {
          activeCurtain = { u: u, j: j, mode: sc.mode };
        }
      } else if (tr === "flash") {
        const d = 0.2;
        if (t > b - d && t < b + d) {
          const u = 1 - Math.abs(t - b) / d;
          flashA = Math.max(flashA, easeInOut(u) * 0.92);
          flashColor = sc.mode === "light" ? state.theme.fx.flashLight : state.theme.fx.flashDark;
        }
      } else if (tr === "whip") {
        const d = 0.15;
        if (t > b - d && t < b + d) {
          const u = 1 - Math.abs(t - b) / d;
          flashA = Math.max(flashA, easeInOut(u) * 0.5);
          flashColor = sc.mode === "light" ? state.theme.fx.flashLight : state.theme.fx.flashDark;
        }
      }
    }
    const fx = document.getElementById("fx");
    // curtain (single persistent element)
    let ce = state.fx.curtainEl;
    if (activeCurtain) {
      if (!ce) {
        ce = el("div", "curtain", "<div class='stripe'></div><div class='body'></div><div class='stripe'></div>");
        fx.appendChild(ce); state.fx.curtainEl = ce;
      }
      const Cw = 2.55 * W;
      const P = -Cw + easeInOut(activeCurtain.u) * (W + Cw);
      ce.querySelector(".body").style.background = activeCurtain.mode === "light" ? "var(--curtain-light)" : "var(--curtain-dark)";
      ce.style.transform = "translateX(" + P.toFixed(1) + "px) rotate(-12deg)";
      ce.style.zIndex = 30 + activeCurtain.j;
      ce.style.display = "flex";
    } else if (ce) {
      ce.style.display = "none";
    }
    state.fx.flash.style.opacity = flashA.toFixed(3);
    state.fx.flash.style.background = "radial-gradient(1000px 620px at 58% 44%, " + flashColor + " 0%, " + flashColor + " 55%, rgba(255,255,255,0) 100%)";
    // tunnel
    const tun = state.fx.tun;
    let tunneled = false;
    for (let j = 1; j < scenes.length; j++) {
      if (scenes[j].trans === "tunnel" && t > scenes[j].start - 1.0 && t < scenes[j].start + 0.44) {
        drawTunnel(t, scenes[j].start); tunneled = true; break;
      }
    }
    if (!tunneled) tun.style.opacity = 0;
  }

  function setTime(t) {
    const st = state.story; if (!st) return;
    t = clamp(t, 0, st.meta.duration - 0.0005);
    state.lastT = t;
    const scenes = state.scenes;
    let idx = 0;
    for (let i = 0; i < scenes.length; i++) if (t >= scenes[i].start) idx = i;
    const sc = scenes[idx];
    // backgrounds
    const dark = sc.mode !== "light";
    document.getElementById("bg-dark").style.opacity = dark ? 1 : 0;
    document.getElementById("bg-light").style.opacity = dark ? 0 : 1;
    document.getElementById("stars").style.display = dark ? "block" : "none";
    document.getElementById("vignette").style.display = dark ? "block" : "none";
    if (dark) drawStars(t);
    // scene visibility (reset any transition transforms first)
    state.rendered.forEach((r, i) => {
      r.root.style.transform = ""; r.root.style.filter = ""; r.root.style.zIndex = "";
      const on = i === idx;
      r.root.style.display = on ? "block" : "none";
      if (on) r.update(t - scenes[i].start, t);
    });
    applyWhip(t);
    // animated film grain (kills frozen frames, adds organic texture)
    const fr = Math.round(t * 60);
    document.getElementById("grain").style.backgroundPosition = ((fr * 73) % 160) + "px " + ((fr * 41) % 160) + "px";
    // slow ambient drift of the light-mode washes
    if (!dark) document.getElementById("bg-light").style.backgroundPosition = (t * 2.2).toFixed(1) + "px " + (t * 0.7).toFixed(1) + "px";
    // chrome
    const hdr = state.fx.hdr, ruler = state.fx.ruler;
    const chrome = sc.chrome !== false;
    hdr.style.display = chrome ? "flex" : "none";
    ruler.style.display = (chrome && sc.type !== "outro") ? "block" : "none";
    if (chrome) {
      hdr.className = "hdr " + (dark ? "dark" : "light");
      const bn = $(".brandname", hdr), bs = $(".brandsub", hdr), bb = $(".brandbar", hdr);
      bn.textContent = st.meta.brand || ""; bs.textContent = st.meta.brandSub || "";
      bb.style.display = bs.textContent ? "block" : "none";
      $(".brandbox", hdr).style.display = (st.meta.brand || st.meta.brandSub) ? "flex" : "none";
      $(".chapter", hdr).textContent = sc.chapter || "";
      ruler.className = "ruler " + (dark ? "dark" : "light");
      const prog = clamp(t / st.meta.duration, 0, 1) * 100;
      const fill = $(".fill", ruler);
      fill.style.width = "calc(" + prog.toFixed(3) + "% - 6px)";
      $(".knob", ruler).style.left = "calc(" + prog.toFixed(3) + "% - 1.5px)";
    }
    updateFX(t);
    // curtain needs scene switch hidden beneath: fine.
  }

  function build() {
    const st = state.story;
    const scenesEl = document.getElementById("scenes");
    // remove old scene nodes but keep chrome placeholders (we rebuild fully)
    scenesEl.innerHTML = "";
    buildChrome();
    state.rendered = [];
    state.scenes = st.scenes.map((sc) => Object.assign({ mode: "dark", trans: "cut" }, sc));
    state.scenes.forEach((sc) => {
      const renderer = R[sc.type];
      if (!renderer) { window.__error = "unknown scene type: " + sc.type + " (scene " + sc.id + ")"; throw new Error(window.__error); }
      const r = renderer(sc);
      r.root.style.display = "none";
      scenesEl.insertBefore(r.root, state.fx.hdr);
      state.rendered.push(r);
    });
    // re-append chrome to top
    scenesEl.appendChild(state.fx.hdr); scenesEl.appendChild(state.fx.ruler);
  }

  window.__init = async function (story) {
    state.story = story;
    state.story.meta.duration = story.meta.duration || Math.max.apply(null, story.scenes.map((s) => s.end));
    applyTheme(story);
    if (state.fontLoads && state.fontLoads.length) { try { await Promise.all(state.fontLoads); } catch (e) {} }
    initStars();
    setupFX();
    build();
    // preload images
    const imgs = Array.from(document.images);
    await Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => {}) : Promise.resolve())));
    await document.fonts.ready;
    window.__duration = state.story.meta.duration;
    window.__setTime = setTime;
    setTime(0);
    window.__ready = true;
    // preview modes
    const q = new URLSearchParams(location.search);
    if (q.get("play") != null) {
      const start = parseFloat(q.get("play") || "0") || 0;
      const t0 = performance.now();
      const loop = () => { const t = (start + (performance.now() - t0) / 1000) % window.__duration; setTime(t); requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    } else if (q.get("t") != null) {
      setTime(parseFloat(q.get("t")) || 0);
    }
  };

  // preview scaling (only when viewport != 1920x1080 and not in render mode)
  function fitPreview() {
    if (new URLSearchParams(location.search).get("render") != null) return;
    const wrap = document.getElementById("wrap");
    const s = Math.min(window.innerWidth / W, window.innerHeight / H);
    if (s < 1) { wrap.style.transform = "scale(" + s + ")"; wrap.style.left = ((window.innerWidth - W * s) / 2) + "px"; wrap.style.top = ((window.innerHeight - H * s) / 2) + "px"; }
  }
  window.addEventListener("resize", fitPreview);
  window.addEventListener("DOMContentLoaded", fitPreview);
})();
