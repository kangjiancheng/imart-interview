/*
 * chart-download.js: a "PNG" download button in the top-right corner of every
 * chart card (<figure> holding an <svg>). Plain ES2020, no dependencies, no network.
 *
 * Saving: inside a claude.ai Artifact (window.claude.use exists) the buttons appear
 * only once claude.use("downloads") resolves, and files go through downloads.save().
 * Anywhere else (local file, other hosts) they appear at once and save through
 * a temporary <a download>.
 *
 * Export: shapes are drawn from a styled SVG clone through an <img>; text is then
 * drawn on the canvas with the page's own loaded web fonts, at the glyph positions
 * the browser laid out, because an SVG inside an <img> cannot see page fonts.
 *
 * Per figure: data-dl-scale="1|2|3" sets the PNG resolution (default 2), and
 * data-chart-name="stem" sets the file name.
 *
 * Figures added to the page later get their buttons automatically.
 *
 * API: window.chartDownload.attach(root) adds buttons to figures under root at
 * once; window.chartDownload.toPngBlob(svg, { scale, padding,
 * background }) resolves a PNG Blob of any rendered <svg>.
 */
(() => {
  'use strict';
  if (window.chartDownload) return;

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const XML_NS = 'http://www.w3.org/XML/1998/namespace';
  const DEFAULTS = { scale: 2, padding: 24 };
  const MAX_CANVAS_AREA = 16777216; // iOS Safari's canvas ceiling (4096 x 4096)
  const MAX_CANVAS_SIDE = 16384;
  const FONT_WAIT_MS = 4000;
  // How far (viewBox units) a word's canvas width may differ from its laid-out width.
  const WORD_TOLERANCE = 0.12;

  // Inherited properties are written only where they differ from the parent;
  // non-inherited ones only where they differ from their initial value.
  const INHERITED = [
    'fill', 'fill-opacity', 'fill-rule', 'stroke', 'stroke-width', 'stroke-opacity',
    'stroke-dasharray', 'stroke-dashoffset', 'stroke-linecap', 'stroke-linejoin',
    'stroke-miterlimit', 'paint-order', 'visibility', 'marker-start', 'marker-mid',
    'marker-end', 'clip-rule', 'color', 'shape-rendering', 'image-rendering',
    'font-family', 'font-size', 'font-weight', 'font-style', 'letter-spacing', 'text-anchor',
  ];
  const NON_INHERITED = {
    opacity: '1', display: 'inline', 'clip-path': 'none', mask: 'none', filter: 'none',
    'stop-color': 'rgb(0, 0, 0)', 'stop-opacity': '1', 'flood-color': 'rgb(0, 0, 0)',
    'flood-opacity': '1', 'lighting-color': 'rgb(255, 255, 255)', 'vector-effect': 'none',
    'mix-blend-mode': 'normal', isolation: 'auto', 'dominant-baseline': 'auto', transform: 'none',
  };
  // The root svg keeps its own box: the page's display and CSS transform do not belong in the PNG.
  const ROOT_SKIP = new Set(['display', 'transform']);
  const SHAPES = new Set(['rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'path',
    'image', 'use', 'foreignObject']);
  const NOT_PAINTED = new Set(['defs', 'marker', 'symbol', 'pattern', 'clipPath', 'mask',
    'linearGradient', 'radialGradient', 'filter', 'metadata', 'title', 'desc']);
  const HAS_LETTER_SPACING = typeof CanvasRenderingContext2D !== 'undefined' &&
    'letterSpacing' in CanvasRenderingContext2D.prototype;

  const ICON = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">' +
    '<path d="M8 2.5v7.2M4.9 6.8 8 9.9l3.1-3.1M3 12.5h10" fill="none" stroke="currentColor" ' +
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  /* ── export ─────────────────────────────────────────────────────────────── */

  /**
   * Render an on-screen <svg> to a PNG Blob that matches what the page shows.
   * @param {SVGSVGElement} svg a rendered (not display:none) root <svg>
   * @param {{scale?: number, padding?: number, background?: string, stats?: object}} [opts]
   *   scale: canvas pixels per viewBox unit (default 2); padding: margin in viewBox
   *   units (default 24); background: CSS colour or 'transparent' (default: the card's);
   *   stats: an object that receives { runs, words, layers, scale } for diagnostics.
   * @returns {Promise<Blob>}
   */
  async function toPngBlob(svg, opts = {}) {
    if (!(svg instanceof SVGSVGElement)) throw new TypeError('toPngBlob needs an <svg> element');
    // Glyph positions are read only after the chart's web fonts load: a face that
    // arrives later would be drawn at the positions laid out with the fallback face.
    const fonts = fontsOf(svg);
    await loadFonts(fonts);
    const late = fonts.filter(([font, sample]) => !fontReady(font, sample));
    const blob = await exportOnce(svg, opts);
    // A face still loading after the wait that arrived during the export: export again.
    return late.some(([font, sample]) => fontReady(font, sample)) ? exportOnce(svg, opts) : blob;
  }

  async function exportOnce(svg, opts) {
    const rootCTM = svg.getScreenCTM();
    if (!rootCTM) throw new Error('The chart is not rendered, so it cannot be exported.');
    const rootInverse = rootCTM.inverse();
    const toRootOf = (el) => rootInverse.multiply(el.getScreenCTM());
    const pad = opts.padding ?? DEFAULTS.padding;
    const box = viewBoxOf(svg);
    const outW = box.w + 2 * pad, outH = box.h + 2 * pad;
    let scale = opts.scale ?? DEFAULTS.scale;
    scale = Math.min(scale, Math.sqrt(MAX_CANVAS_AREA / (outW * outH)),
      MAX_CANVAS_SIDE / outW, MAX_CANVAS_SIDE / outH);
    const background = opts.background ?? backgroundOf(svg);

    const runs = collectTextRuns(svg, toRootOf);
    const layers = paintLayers(svg, toRootOf);
    const styled = styledClone(svg);
    const markups = layers.map((layer) =>
      layerMarkup(styled, layers.length > 1 ? layer.shapes : null, box, scale));

    const canvas = document.createElement('canvas');
    canvas.width = Math.round(outW * scale);
    canvas.height = Math.round(outH * scale);
    const ctx = canvas.getContext('2d');
    const base = new DOMMatrix([scale, 0, 0, scale, scale * (pad - box.x), scale * (pad - box.y)]);
    // Nothing reads the canvas until toBlob: an early read moves Chrome's canvas to
    // another raster path, and later shape images would no longer match the screen.
    const render = async (viaBlobUrl) => {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (background && background !== 'transparent') {
        ctx.fillStyle = background;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
      let words = 0;
      for (let i = 0; i < layers.length; i++) {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        const rect = [pad * scale, pad * scale, box.w * scale, box.h * scale];
        await drawSvgImage(ctx, markups[i], rect, viaBlobUrl);
        ctx.save();
        ctx.beginPath();
        ctx.rect(...rect);
        ctx.clip();
        for (const run of runs) if (layers[i].texts.has(run.textEl)) words += drawRun(ctx, base, run);
        ctx.restore();
      }
      if (opts.stats) Object.assign(opts.stats, { runs: runs.length, words, layers: layers.length, scale });
      return new Promise((resolve, reject) => {
        canvas.toBlob((blob) => (blob ? resolve(blob)
          : reject(new Error('The browser could not encode the PNG.'))), 'image/png');
      });
    };
    try {
      return await render(false);
    } catch (err) {
      // A data: SVG image tainted the canvas (toBlob throws); blob: URLs are the second route.
      if (err && err.name === 'SecurityError') return render(true);
      throw err;
    }
  }

  function viewBoxOf(svg) {
    const vb = svg.viewBox && svg.viewBox.baseVal;
    if (vb && vb.width > 0 && vb.height > 0) return { x: vb.x, y: vb.y, w: vb.width, h: vb.height };
    // Without a viewBox, user units are the svg's untransformed CSS pixels.
    const r = svg.getBoundingClientRect();
    const m = svg.getScreenCTM();
    const k = (m && Math.hypot(m.a, m.b)) || 1;
    return { x: 0, y: 0, w: r.width / k, h: r.height / k };
  }

  function backgroundOf(svg) {
    for (let el = svg; el && el.nodeType === 1; el = el.parentElement) {
      const c = getComputedStyle(el).backgroundColor;
      if (c && c !== 'transparent' && !/^rgba\(.*,\s*0\)$/.test(c)) return c;
    }
    const surface = getComputedStyle(document.documentElement).getPropertyValue('--surface').trim();
    return surface || '#ffffff';
  }

  function isInsideUnpainted(el, svg) {
    for (let n = el.parentElement; n && n !== svg; n = n.parentElement) {
      if (NOT_PAINTED.has(n.localName)) return true;
    }
    return false;
  }

  /**
   * Split the chart into paint layers. Text is drawn on the canvas above the shapes
   * image, so a shape painted after a text and overlapping it starts a new layer;
   * almost every chart is a single layer.
   * @returns {{shapes: Set<Element>, texts: Set<Element>}[]}
   */
  function paintLayers(svg, toRootOf) {
    let layer = { shapes: new Set(), texts: new Set(), boxes: [] };
    const layers = [layer];
    for (const el of svg.querySelectorAll('*')) {
      if (isInsideUnpainted(el, svg)) continue;
      if (el.localName !== 'foreignObject' && el.closest('foreignObject')) continue;
      if (el.localName === 'text') {
        layer.texts.add(el);
        const b = boxInRoot(el, toRootOf);
        if (b) layer.boxes.push(b);
      } else if (SHAPES.has(el.localName) && !el.closest('text')) {
        const b = layer.boxes.length ? boxInRoot(el, toRootOf) : null;
        if (b && layer.boxes.some((t) => b.x1 > t.x0 && b.x0 < t.x1 && b.y1 > t.y0 && b.y0 < t.y1)) {
          layer = { shapes: new Set(), texts: new Set(), boxes: [] };
          layers.push(layer);
        }
        layer.shapes.add(el);
      }
    }
    return layers;
  }

  // Axis-aligned box in root viewBox units, widened by the stroke (and markers).
  function boxInRoot(el, toRootOf) {
    let bb, m;
    try { bb = el.getBBox(); m = toRootOf(el); } catch (err) { return null; } // not rendered
    if (!bb || (!bb.width && !bb.height)) return null;
    const cs = getComputedStyle(el);
    const sw = cs.stroke !== 'none' ? parseFloat(cs.strokeWidth) || 0 : 0;
    const markers = ['markerStart', 'markerMid', 'markerEnd'].some((p) => cs[p] && cs[p] !== 'none');
    const grow = sw * (markers ? 5 : 0.5);
    const xs = [], ys = [];
    for (const x of [bb.x, bb.x + bb.width]) {
      for (const y of [bb.y, bb.y + bb.height]) {
        xs.push(m.a * x + m.c * y + m.e);
        ys.push(m.b * x + m.d * y + m.f);
      }
    }
    const g = grow * (Math.hypot(m.a, m.b) || 1);
    return {
      x0: Math.min(...xs) - g, x1: Math.max(...xs) + g,
      y0: Math.min(...ys) - g, y1: Math.max(...ys) + g,
    };
  }

  // Normalise url("file:///page.html#id") to url(#id) so references resolve inside the image.
  const localUrls = (v) => v.replace(/url\((['"]?)[^#'")]*(#[^'")]+)\1\)/g, 'url($2)');

  /** Clone the svg once with every element's computed paint styles inlined. */
  function styledClone(svg) {
    const clone = svg.cloneNode(true);
    const originals = [svg, ...svg.querySelectorAll('*')];
    const copies = [clone, ...clone.querySelectorAll('*')];
    const styles = new Map();
    originals.forEach((el, i) => {
      const cs = getComputedStyle(el);
      styles.set(el, cs);
      const parent = el === svg ? null : styles.get(el.parentElement);
      const decl = [];
      for (const p of INHERITED) {
        const v = cs.getPropertyValue(p);
        if (v && (!parent || parent.getPropertyValue(p) !== v)) decl.push(`${p}:${localUrls(v)}`);
      }
      for (const [p, initial] of Object.entries(NON_INHERITED)) {
        const v = cs.getPropertyValue(p);
        if (!v || v === initial || (el === svg && ROOT_SKIP.has(p))) continue;
        decl.push(`${p}:${localUrls(v)}`);
        if (p === 'transform') {
          decl.push(`transform-origin:${cs.transformOrigin}`, `transform-box:${cs.transformBox}`);
        }
      }
      copies[i].setAttribute('style', decl.join(';'));
    });
    return { svg, clone, originals };
  }

  /** Markup of one layer: painted text removed, shapes outside `keep` hidden. */
  function layerMarkup({ svg, clone, originals }, keep, box, scale) {
    const layer = clone.cloneNode(true);
    const copies = [layer, ...layer.querySelectorAll('*')];
    const drop = [];
    originals.forEach((el, i) => {
      if (isInsideUnpainted(el, svg)) return;
      if (el.localName === 'text') drop.push(copies[i]);
      else if (keep && SHAPES.has(el.localName) && !keep.has(el)) copies[i].style.display = 'none';
    });
    drop.forEach((el) => el.remove());
    layer.setAttribute('viewBox', `${box.x} ${box.y} ${box.w} ${box.h}`);
    layer.setAttribute('width', String(box.w * scale));
    layer.setAttribute('height', String(box.h * scale));
    layer.setAttribute('xmlns', SVG_NS);
    return new XMLSerializer().serializeToString(layer);
  }

  async function drawSvgImage(ctx, markup, rect, viaBlobUrl) {
    let img = null;
    if (!viaBlobUrl) {
      try {
        img = await loadImage('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(markup));
      } catch (dataUrlError) {
        img = null; // some engines refuse data: SVG images; the blob: URL below is the second route
      }
    }
    if (!img) {
      const url = URL.createObjectURL(new Blob([markup], { type: 'image/svg+xml' }));
      try { img = await loadImage(url); } finally { URL.revokeObjectURL(url); }
    }
    ctx.drawImage(img, ...rect);
  }

  function loadImage(url) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error('The chart image did not load.'));
      img.src = url;
    });
  }

  /* ── text ───────────────────────────────────────────────────────────────── */

  /**
   * Read every painted text run: its string, per-character positions in the run's
   * text user space, the matrix from that space to the root viewBox, and its paint.
   */
  function collectTextRuns(svg, toRootOf) {
    const runs = [];
    for (const text of svg.querySelectorAll('text')) {
      if (isInsideUnpainted(text, svg) || isNotDisplayed(text, svg) || !text.getScreenCTM()) continue;
      const toRoot = toRootOf(text);
      const shifted = hasBaselineShift(text);
      if (text.children.length === 0 && !shifted) {
        pushRun(runs, { textEl: text, styleEl: text, layoutEl: text, data: text.textContent }, toRoot, svg);
        continue;
      }
      // A hidden copy in the same parent, each bare text node wrapped in a <tspan>,
      // lets every run report its own characters. Chrome leaves baseline shifts
      // (dominant-baseline, alignment-baseline, baseline-shift) out of character
      // positions, so a second copy with those reset measures the shift.
      const copy = hiddenCopy(text, false);
      const flat = shifted ? hiddenCopy(text, true) : null;
      try {
        copy.pairs.forEach((pair, i) => pushRun(runs, { textEl: text, ...pair,
          flatEl: flat && flat.pairs[i].layoutEl }, toRoot, svg));
      } finally {
        copy.el.remove();
        if (flat) flat.el.remove();
      }
    }
    return runs;
  }

  function hasBaselineShift(text) {
    for (const el of [text, ...text.querySelectorAll('*')]) {
      const cs = getComputedStyle(el);
      if (!/^(auto|alphabetic)$/.test(cs.dominantBaseline)) return true;
      if (!/^(auto|baseline|alphabetic)$/.test(cs.alignmentBaseline)) return true;
      if (!/^(0(px)?|baseline)$/.test(cs.baselineShift)) return true;
    }
    return false;
  }

  function hiddenCopy(text, flat) {
    const el = text.cloneNode(true);
    const pairs = [];
    wrapBareText(text, el, pairs);
    el.style.visibility = 'hidden';
    el.setAttribute('aria-hidden', 'true');
    if (flat) {
      for (const n of [el, ...el.querySelectorAll('*')]) {
        n.style.setProperty('dominant-baseline', 'auto');
        n.style.setProperty('alignment-baseline', 'auto');
        n.style.setProperty('baseline-shift', '0');
      }
    }
    text.after(el);
    return { el, pairs };
  }

  function wrapBareText(orig, copy, pairs) {
    const o = [...orig.childNodes], c = [...copy.childNodes];
    o.forEach((node, i) => {
      if (node.nodeType === Node.TEXT_NODE) {
        if (!node.data) return;
        const wrap = document.createElementNS(SVG_NS, 'tspan');
        copy.replaceChild(wrap, c[i]);
        wrap.appendChild(c[i]);
        pairs.push({ styleEl: orig, layoutEl: wrap, data: node.data });
      } else if (node.nodeType === Node.ELEMENT_NODE && !/^(title|desc)$/.test(node.localName)) {
        wrapBareText(node, c[i], pairs);
      }
    });
  }

  function isNotDisplayed(el, svg) {
    for (let n = el; n && n !== svg.parentElement; n = n.parentElement) {
      if (getComputedStyle(n).display === 'none') return true;
    }
    return false;
  }

  function pushRun(runs, { textEl, styleEl, layoutEl, flatEl, data }, toRoot, svg) {
    const cs = getComputedStyle(styleEl);
    if (cs.visibility !== 'visible') return;
    const n = layoutEl.getNumberOfChars();
    if (!n) return;
    let opacity = 1;
    for (let el = styleEl; el && el !== svg.parentElement; el = el.parentElement) {
      opacity *= parseFloat(getComputedStyle(el).opacity) || 0;
    }
    if (opacity === 0) return;
    const chars = applyTextTransform(renderedChars(data, n, keepsSpaces(styleEl, cs)), cs.textTransform);
    const starts = [], ends = [], rotations = [];
    let rotated = false;
    for (let i = 0; i < n; i++) {
      const a = layoutEl.getStartPositionOfChar(i);
      const b = layoutEl.getEndPositionOfChar(i);
      let ya = a.y, yb = b.y;
      if (flatEl) {
        const dy = layoutEl.getExtentOfChar(i).y - flatEl.getExtentOfChar(i).y;
        ya = flatEl.getStartPositionOfChar(i).y + dy;
        yb = flatEl.getEndPositionOfChar(i).y + dy;
      }
      starts.push([a.x, ya]);
      ends.push([b.x, yb]);
      const r = layoutEl.getRotationOfChar(i);
      rotations.push(r);
      if (r) rotated = true;
    }
    runs.push({
      textEl, chars, starts, ends, rotations: rotated ? rotations : null, toRoot, opacity,
      cs, font: fontString(cs, parseFloat(cs.fontSize)),
      // Chrome's canvas skips contextual alternates and kerning under 'auto';
      // the DOM text it must match applies them.
      textRendering: cs.textRendering === 'optimizeSpeed' ? 'optimizeSpeed' : 'optimizeLegibility',
      kerning: cs.fontKerning === 'none' ? 'none' : 'normal',
      letterSpacing: cs.letterSpacing, wordSpacing: cs.wordSpacing,
      fill: paintOf(cs.fill, cs.color), fillOpacity: parseFloat(cs.fillOpacity),
      stroke: paintOf(cs.stroke, cs.color), strokeOpacity: parseFloat(cs.strokeOpacity),
      strokeWidth: parseFloat(cs.strokeWidth) || 0, lineJoin: cs.strokeLinejoin,
      lineCap: cs.strokeLinecap, miterLimit: parseFloat(cs.strokeMiterlimit) || 4,
      dash: cs.strokeDasharray === 'none' ? [] : cs.strokeDasharray.split(/[\s,]+/).map(parseFloat),
      strokeFirst: strokeFirst(cs.paintOrder),
    });
  }

  const fontString = (cs, px) => [cs.fontStyle, cs.fontVariantCaps === 'small-caps' ? 'small-caps' : '',
    cs.fontWeight, `${px}px`, cs.fontFamily].filter(Boolean).join(' ');

  // A gradient or pattern paint on text falls back to its CSS colour.
  const paintOf = (v, color) => !v || v === 'none' ? null : v.startsWith('url(') ? color : v;

  function strokeFirst(order) {
    const toks = order === 'normal' ? [] : order.split(/\s+/);
    for (const t of ['fill', 'stroke', 'markers']) if (!toks.includes(t)) toks.push(t);
    return toks.indexOf('stroke') < toks.indexOf('fill');
  }

  function keepsSpaces(el, cs) {
    if (/^(preserve|preserve-spaces|break-spaces)$/.test(cs.whiteSpaceCollapse || '')) return true;
    if (/^(pre|pre-wrap|break-spaces)$/.test(cs.whiteSpace)) return true;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const v = n.getAttributeNS(XML_NS, 'space') || n.getAttribute('xml:space');
      if (v) return v === 'preserve';
    }
    return false;
  }

  /**
   * Turn a DOM text node into the n characters the browser addresses, trying the
   * whitespace-collapsing variants; the result has exactly n UTF-16 units.
   */
  function renderedChars(data, n, keep) {
    const variants = keep ? [data.replace(/[\n\r\t]/g, ' ')] : [
      data.replace(/[\n\r\t]/g, ' ').replace(/ {2,}/g, ' '),
      data.replace(/[\n\r]/g, '').replace(/\t/g, ' ').replace(/ {2,}/g, ' '),
    ];
    for (const v of variants) {
      for (const s of [v, v.replace(/^ /, ''), v.replace(/ $/, ''), v.trim()]) {
        if (s.length === n) return s;
      }
    }
    const squeezed = data.replace(/\s+/g, ' ').trim();
    return squeezed.length >= n ? squeezed.slice(0, n) : squeezed.padEnd(n, ' ');
  }

  // Case changes that would alter the length (ß -> SS) are skipped to keep positions aligned.
  function applyTextTransform(s, tt) {
    const sameLength = (from, to) => (to.length === from.length ? to : from);
    if (tt === 'uppercase') return s.replace(/./gsu, (c) => sameLength(c, c.toUpperCase()));
    if (tt === 'lowercase') return s.replace(/./gsu, (c) => sameLength(c, c.toLowerCase()));
    if (tt === 'capitalize') {
      return s.replace(/(^|\s)(\p{L})/gu, (m, sp, c) => sp + sameLength(c, c.toUpperCase()));
    }
    return s;
  }

  /**
   * [font, sample text] for every font the chart's painted text uses: only elements
   * with their own visible characters count, so no face the page skips is fetched.
   */
  function fontsOf(svg) {
    const wanted = new Map();
    for (const text of svg.querySelectorAll('text')) {
      if (isInsideUnpainted(text, svg)) continue;
      for (const el of [text, ...text.querySelectorAll('*')]) {
        if (/^(title|desc)$/.test(el.localName)) continue;
        let own = '';
        for (const node of el.childNodes) if (node.nodeType === Node.TEXT_NODE) own += node.data;
        if (!/\S/.test(own)) continue;
        const cs = getComputedStyle(el);
        const font = fontString(cs, parseFloat(cs.fontSize));
        wanted.set(font, ((wanted.get(font) || '') + own).slice(0, 256));
      }
    }
    return [...wanted];
  }

  function fontReady(font, sample) {
    if (!document.fonts) return true;
    try {
      return document.fonts.check(font, sample);
    } catch (invalidFont) {
      return true; // a font string the browser cannot parse never loads; nothing to wait for
    }
  }

  async function loadFonts(fonts) {
    if (!document.fonts || !fonts.length) return;
    const work = (async () => {
      await document.fonts.ready;
      await Promise.all(fonts.map(([font, sample]) =>
        document.fonts.load(font, sample).catch(() => [])));
    })();
    // A stuck font request must not stall the export; the fallback face is used then.
    let timer;
    await Promise.race([work, new Promise((resolve) => { timer = setTimeout(resolve, FONT_WAIT_MS); })]);
    clearTimeout(timer);
  }

  function drawRun(ctx, base, run) {
    const m = base.multiply(run.toRoot);
    // Under a plain uniform scale, text is drawn at device size with an identity matrix,
    // so small glyphs rasterise as the browser's own do (hinting, bitmap strikes)
    // instead of as scaled outlines. Rotated or skewed text keeps the full matrix.
    const k = m.b === 0 && m.c === 0 && m.a > 0 && Math.abs(m.a - m.d) < 1e-9 ? m.a : 1;
    if (k !== 1) ctx.setTransform(1, 0, 0, 1, 0, 0);
    else ctx.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
    const at = (x, y) => (k !== 1 ? [m.a * x + m.e, m.d * y + m.f] : [x, y]);
    ctx.font = k !== 1 ? fontString(run.cs, parseFloat(run.cs.fontSize) * k) : run.font;
    if ('fontKerning' in ctx) ctx.fontKerning = run.kerning;
    if ('textRendering' in ctx) ctx.textRendering = run.textRendering;
    const spaced = run.letterSpacing !== 'normal' && parseFloat(run.letterSpacing) !== 0;
    const wordSpaced = run.wordSpacing !== 'normal' && parseFloat(run.wordSpacing) !== 0;
    if (HAS_LETTER_SPACING) {
      ctx.letterSpacing = spaced ? `${parseFloat(run.letterSpacing) * k}px` : '0px';
      ctx.wordSpacing = wordSpaced ? `${parseFloat(run.wordSpacing) * k}px` : '0px';
    }
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    ctx.direction = 'ltr';
    ctx.lineJoin = run.lineJoin;
    ctx.lineCap = run.lineCap;
    ctx.miterLimit = run.miterLimit;
    ctx.lineWidth = run.strokeWidth * k;
    ctx.setLineDash(run.dash.every(Number.isFinite) ? run.dash.map((d) => d * k) : []);

    const pieces = placements(ctx, run, k, (spaced || wordSpaced) && !HAS_LETTER_SPACING);
    const doStroke = run.stroke && run.strokeWidth > 0;
    const steps = run.strokeFirst ? ['stroke', 'fill'] : ['fill', 'stroke'];
    for (const step of steps) {
      if (step === 'fill' && !run.fill) continue;
      if (step === 'stroke' && !doStroke) continue;
      ctx.globalAlpha = run.opacity * (step === 'fill' ? run.fillOpacity : run.strokeOpacity);
      if (step === 'fill') ctx.fillStyle = run.fill; else ctx.strokeStyle = run.stroke;
      for (const p of pieces) {
        const [x, y] = at(p.x, p.y);
        ctx.save();
        ctx.translate(x, y);
        if (p.rot) ctx.rotate(p.rot * Math.PI / 180);
        if (step === 'fill') ctx.fillText(p.text, 0, 0); else ctx.strokeText(p.text, 0, 0);
        ctx.restore();
      }
    }
    return pieces.filter((p) => p.whole).length;
  }

  const GRAPHEMES = typeof Intl !== 'undefined' && Intl.Segmenter
    ? new Intl.Segmenter(undefined, { granularity: 'grapheme' }) : null;

  function graphemesOf(s) {
    if (GRAPHEMES) return [...GRAPHEMES.segment(s)].map((g) => ({ i: g.index, text: g.segment }));
    return [...s.matchAll(/\P{M}\p{M}*|\p{M}+/gu)].map((m) => ({ i: m.index, text: m[0] }));
  }

  /**
   * Where to draw each piece of a run. Canvas advances differ slightly from the
   * browser's SVG text layout (about 0.25% in Chrome), so a long string drawn from
   * its first glyph drifts. Each word is drawn from its own laid-out start, keeping
   * its shaping and ligatures, when its canvas width matches the layout within
   * WORD_TOLERANCE; otherwise each grapheme goes exactly where the browser put it.
   */
  function placements(ctx, run, k, splitAll) {
    const { chars, starts, ends, rotations } = run;
    const out = [];
    const gs = graphemesOf(chars);
    const space = (g) => g && /^\s+$/.test(g.text);
    let from = -1;
    for (let j = 0; j <= gs.length; j++) {
      if (j < gs.length && !space(gs[j])) { if (from < 0) from = j; continue; }
      if (from < 0) continue;
      const word = gs.slice(from, j);
      let a = from, b = j - 1;
      // Neighbouring spaces join the piece only when they change its shaping
      // (contextual alternates such as a spaced em dash).
      const before = space(gs[from - 1]) ? gs[from - 1].text : '';
      const after = space(gs[j]) ? gs[j].text : '';
      if (before || after) {
        const alone = word.map((g) => g.text).join('');
        const joined = ctx.measureText(before + alone + after).width;
        const w = (t) => (t ? ctx.measureText(t).width : 0);
        const apart = w(alone) + w(before) + w(after);
        if (Math.abs(joined - apart) > 0.01 * k) { if (before) a--; if (after) b++; }
      }
      const first = gs[a].i, lastIdx = gs[b].i + gs[b].text.length - 1;
      const text = gs.slice(a, b + 1).map((g) => g.text).join('');
      from = -1;
      if (!splitAll && !rotations && straight(starts, ends, first, lastIdx)) {
        const layoutWidth = ends[lastIdx][0] - starts[first][0];
        if (Math.abs(layoutWidth * k - ctx.measureText(text).width) <= WORD_TOLERANCE * k) {
          out.push({ x: starts[first][0], y: starts[first][1], text, rot: 0, whole: true });
          continue;
        }
      }
      for (const g of word) {
        out.push({ x: starts[g.i][0], y: starts[g.i][1], text: g.text, rot: rotations ? rotations[g.i] : 0 });
      }
    }
    return out;
  }

  function straight(starts, ends, from, to) {
    const y = starts[from][1];
    for (let i = from; i <= to; i++) {
      if (Math.abs(starts[i][1] - y) > 0.01 || Math.abs(ends[i][1] - y) > 0.01) return false;
      if (ends[i][0] < starts[i][0] - 0.01 || (i > from && starts[i][0] < starts[i - 1][0] - 0.01)) return false;
    }
    return true;
  }

  /* ── buttons ────────────────────────────────────────────────────────────── */

  // 'pending' until the save route is known, then 'on' or 'off' for good.
  let mode = 'pending';
  let save = null; // (blob, filename) => Promise<'saved' | 'delivered'>
  const pendingRoots = [];
  const nameOwners = new Map(); // filename stem -> figure
  const timers = new WeakMap(); // button -> pending state reset
  const scales = new WeakMap(); // figure -> export scale after a too_large refusal
  const strips = new WeakMap(); // chart svg -> [button, card] whose strip keepClear sizes
  // A chart hidden at load (display:none panel) or resized later is checked again
  // whenever its svg changes size; the strip lives on the card, so this never loops.
  const resized = typeof ResizeObserver === 'function' ? new ResizeObserver((entries) => {
    for (const e of entries) {
      const pair = strips.get(e.target);
      if (pair) keepClear(pair[0], pair[1], e.target);
    }
  }) : null;
  let statusEl = null;

  /**
   * Add a download button to every <figure> with an <svg> under root. Idempotent;
   * inside an Artifact it waits until the downloads capability is known.
   * @param {ParentNode} [root=document]
   */
  function attach(root = document) {
    if (mode === 'pending') { pendingRoots.push(root); return; }
    if (mode === 'off') return;
    const own = root instanceof Element && root.closest('figure');
    const figures = own ? [own] : [...root.querySelectorAll('figure')];
    for (const fig of figures) {
      if (fig.classList.contains('has-dl') || fig.querySelector(':scope > .fig-dl')) continue;
      const svg = chartOf(fig);
      if (svg) addButton(fig, svg);
    }
  }

  function chartOf(fig) {
    for (const svg of fig.querySelectorAll('svg')) {
      if (!svg.parentElement.closest('svg, button, figcaption')) return svg;
    }
    return null;
  }

  function addButton(fig, svg) {
    const title = captionTitle(fig);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'fig-dl';
    btn.title = 'Download PNG';
    btn.setAttribute('aria-label', 'Download chart as PNG' + (title ? `: ${title}` : ''));
    btn.innerHTML = ICON + '<span class="fig-dl-label">PNG</span>';
    // The card is the figure child holding the svg. The button goes just before it,
    // absolutely positioned against the figure, so a scrolling card never moves it.
    let card = svg;
    while (card.parentElement && card.parentElement !== fig) card = card.parentElement;
    if (card === svg) fig.classList.add('has-dl-bare');
    else card.classList.add('fig-dl-card');
    fig.insertBefore(btn, card);
    fig.classList.add('has-dl');
    btn.addEventListener('click', () => onClick(btn, fig, svg));
    statusRegion();
    if (card === svg) return;
    if (resized) {
      strips.set(svg, [btn, card]);
      resized.observe(svg);
    } else {
      requestAnimationFrame(() => keepClear(btn, card, svg));
    }
  }

  // Widen the reserved strip when a page's card padding is too small for the button.
  function keepClear(btn, card, svg) {
    if (card === svg || !btn.offsetParent) return;
    const gap = () => svg.getBoundingClientRect().top - btn.getBoundingClientRect().bottom;
    let g = gap();
    if (g >= 4) return;
    const strip = parseFloat(getComputedStyle(card, '::before').height) || 0;
    card.style.setProperty('--fig-dl-strip', `${Math.ceil(strip + 4 - g)}px`);
    g = gap();
    // In a row flex card the strip sits beside the svg, not above it: pad the card instead.
    if (g < 4) card.style.paddingTop = `${Math.ceil(parseFloat(getComputedStyle(card).paddingTop) + 4 - g)}px`;
  }

  function captionTitle(fig) {
    const cap = fig.querySelector('figcaption');
    const el = cap && (cap.querySelector('b, strong') || cap);
    return el ? el.textContent.replace(/\s+/g, ' ').trim().replace(/[.:;,]$/, '') : '';
  }

  function slug(s, max) {
    // Latin accents are dropped; NFC then rebuilds kana voicing marks and Hangul syllables.
    const out = (s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').normalize('NFC').toLowerCase()
      .replace(/[^\p{L}\p{N}\p{M}]+/gu, '-').replace(/^-+|-+$/g, '');
    if (!max || out.length <= max) return out;
    const cut = out.slice(0, max);
    const dash = cut.lastIndexOf('-');
    return (dash > max * 0.5 ? cut.slice(0, dash) : cut).replace(/-+$/, '');
  }

  /** data-chart-name is the whole stem; otherwise page-title slug + chart slug. */
  function filenameFor(fig, svg) {
    const named = (fig.getAttribute('data-chart-name') || '').trim().replace(/\.png$/i, '');
    if (named && slug(named)) return named.replace(/[\\/:*?"<>|\u0000-\u001f]+/g, '-') + '.png';
    const chart = slug(fig.id, 60) || slug(captionTitle(fig), 60) ||
      slug(svg.getAttribute('aria-label'), 60) || 'chart';
    const stem = [slug(document.title, 40), chart].filter(Boolean).join('-');
    // Two charts with the same title get -2, -3 ... in the order they are first saved.
    let name = stem;
    for (let i = 2; nameOwners.has(name) && nameOwners.get(name) !== fig; i++) name = `${stem}-${i}`;
    nameOwners.set(name, fig);
    return name + '.png';
  }

  function setState(btn, state, message) {
    const label = btn.querySelector('.fig-dl-label');
    clearTimeout(timers.get(btn));
    btn.classList.remove('is-busy', 'is-done', 'is-error');
    btn.removeAttribute('aria-busy');
    btn.title = 'Download PNG';
    label.textContent = 'PNG';
    if (state === 'busy') {
      btn.classList.add('is-busy');
      btn.setAttribute('aria-busy', 'true');
      label.textContent = '\u2026';
    } else if (state === 'done') {
      btn.classList.add('is-done');
      label.textContent = '\u2713';
      timers.set(btn, setTimeout(() => setState(btn, 'idle'), 1600));
    } else if (state === 'error') {
      btn.classList.add('is-error');
      label.textContent = '\u2715';
      btn.title = message;
      timers.set(btn, setTimeout(() => setState(btn, 'idle'), 8000));
    }
    if (message) announce(message);
  }

  // One polite live region tells screen readers what a click did.
  // It is added with the first button: a region inserted together with its first
  // message is often not read.
  function statusRegion() {
    if (!statusEl) {
      statusEl = document.createElement('span');
      statusEl.className = 'fig-dl-status';
      statusEl.setAttribute('role', 'status');
      statusEl.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;' +
        'clip-path:inset(50%);white-space:nowrap;';
      document.body.appendChild(statusEl);
    }
    return statusEl;
  }

  function announce(message) {
    const region = statusRegion();
    region.textContent = '';
    setTimeout(() => { region.textContent = message; }, 50);
  }

  // A too_large fallback wins; then the figure's data-dl-scale (1 to 4); then the default.
  function scaleFor(fig) {
    if (scales.has(fig)) return scales.get(fig);
    const asked = parseFloat(fig.getAttribute('data-dl-scale'));
    return asked > 0 && asked <= 4 ? asked : DEFAULTS.scale;
  }

  async function onClick(btn, fig, svg) {
    if (btn.getAttribute('aria-busy') === 'true') return;
    setState(btn, 'busy');
    let blob;
    try {
      blob = await toPngBlob(svg, { scale: scaleFor(fig) });
    } catch (err) {
      setState(btn, 'error', `PNG export failed: ${(err && err.message) || err}`);
      return;
    }
    try {
      const status = await save(blob, filenameFor(fig, svg));
      if (status === 'delivered') setState(btn, 'idle');
      else setState(btn, 'done', 'Chart saved as PNG');
    } catch (err) {
      onSaveError(btn, fig, err);
    }
  }

  // Codes of the claude.ai downloads capability; an unknown code means unavailable.
  function onSaveError(btn, fig, err) {
    const code = err && err.code;
    if (code === 'declined') return setState(btn, 'idle');
    if (code === 'rate_limited') {
      return setState(btn, 'error', 'A save prompt is already open. Try again in a moment.');
    }
    if (code === 'too_large') {
      scales.set(fig, 1);
      return setState(btn, 'error', 'That PNG is too large here. Click again for a 1x PNG.');
    }
    if (code === 'rejected_extension' || code === 'extension_not_enabled') {
      return setState(btn, 'error', 'PNG downloads are not available here.');
    }
    if (!code || code === 'bad_request' || code === 'transform_error') {
      return setState(btn, 'error', `Saving failed: ${(err && err.message) || err}`);
    }
    mode = 'off';
    for (const b of document.querySelectorAll('.fig-dl')) b.hidden = true;
    for (const f of document.querySelectorAll('figure.has-dl')) f.classList.add('dl-off');
  }

  function saveWithAnchor(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.rel = 'noopener';
    a.hidden = true;
    document.body.appendChild(a);
    try { a.click(); } finally { a.remove(); }
    // Revoking at once can cancel the download in some browsers.
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    return Promise.resolve('saved');
  }

  async function start() {
    const claude = window.claude;
    if (claude && typeof claude.use === 'function') {
      let downloads = null;
      try {
        downloads = await claude.use('downloads');
      } catch (err) {
        // A rejected use() is treated like an absent capability: no buttons.
        downloads = null;
      }
      if (!downloads) { mode = 'off'; pendingRoots.length = 0; return; }
      save = async (blob, filename) => {
        const result = await downloads.save({ filename, data: blob });
        return result && result.status === 'delivered' ? 'delivered' : 'saved';
      };
    } else {
      save = saveWithAnchor;
    }
    mode = 'on';
    const roots = [document, ...pendingRoots.splice(0)];
    const run = () => {
      roots.forEach((r) => attach(r));
      watch();
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run, { once: true });
    else run();
  }

  // Figures that page scripts add or fill in later get their buttons without an attach() call.
  function watch() {
    if (typeof MutationObserver !== 'function' || !document.body) return;
    new MutationObserver((records) => {
      if (mode !== 'on') return;
      const figures = new Set();
      for (const record of records) {
        for (const node of record.addedNodes) {
          // Export's measuring copies are gone by now; the buttons themselves are skipped.
          if (node.nodeType !== 1 || !node.isConnected || node.closest('.fig-dl, .fig-dl-status')) continue;
          const own = node.closest('figure');
          if (own) figures.add(own);
          else for (const fig of node.querySelectorAll('figure')) figures.add(fig);
        }
      }
      figures.forEach((fig) => attach(fig));
    }).observe(document.body, { childList: true, subtree: true });
  }

  window.chartDownload = Object.freeze({ attach, toPngBlob });
  start();
})();
