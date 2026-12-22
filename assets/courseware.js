/* courseware-gen runtime — 无外链、无 eval、声明式 data-* 驱动 */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var root = document.documentElement;
  var NUM = function (v, d) { var n = Number(v); return isFinite(n) ? n : (d || 0); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  function readStore(key, fallback) { try { var v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; } }
  function writeStore(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) { } }

  /* ---------- 表达式编译器：支持 x、参数、四则、幂、常用函数，禁止 eval ---------- */
  var FUNCS = {
    sin: Math.sin, cos: Math.cos, tan: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan,
    sinh: Math.sinh, cosh: Math.cosh, tanh: Math.tanh, exp: Math.exp, ln: Math.log,
    log: Math.log10, sqrt: Math.sqrt, abs: Math.abs, sign: Math.sign,
    floor: Math.floor, ceil: Math.ceil, round: Math.round, pow: Math.pow,
    min: Math.min, max: Math.max, atan2: Math.atan2
  };
  var CONSTS = { pi: Math.PI, e: Math.E, tau: 2 * Math.PI };
  function compileExpr(src) {
    var s = String(src == null ? 'x' : src).replace(/\s+/g, '')
      .replace(/π/g, 'pi').replace(/−/g, '-').replace(/×/g, '*').replace(/÷/g, '/');
    var toks = [], i = 0;
    while (i < s.length) {
      var c = s[i];
      if (/[0-9.]/.test(c)) { var j = i; while (j < s.length && /[0-9.]/.test(s[j])) j++; toks.push({ t: 'num', v: parseFloat(s.slice(i, j)) }); i = j; continue; }
      if (/[a-zA-Z_]/.test(c)) { var k = i; while (k < s.length && /[a-zA-Z_0-9]/.test(s[k])) k++; toks.push({ t: 'id', v: s.slice(i, k) }); i = k; continue; }
      if ('+-*/^(),'.indexOf(c) >= 0) { toks.push({ t: c }); i++; continue; }
      throw new Error('表达式含非法字符：' + c);
    }
    var ts = [];
    for (var m = 0; m < toks.length; m++) {
      var p = ts[ts.length - 1], t = toks[m];
      var pIsValue = p && (p.t === 'num' || p.t === ')' || (p.t === 'id' && !FUNCS[p.v]));
      var tStart = t.t === 'num' || t.t === 'id' || t.t === '(';
      if (pIsValue && tStart) ts.push({ t: '*' });
      ts.push(t);
    }
    var pos = 0;
    var peek = function () { return ts[pos]; };
    function eat(t) { if (!peek() || peek().t !== t) throw new Error('表达式括号不匹配'); pos++; }
    function parsePrimary() {
      var t = peek();
      if (!t) throw new Error('表达式不完整');
      if (t.t === 'num') { pos++; var v = t.v; return function () { return v; }; }
      if (t.t === 'id') {
        pos++;
        if (peek() && peek().t === '(') {
          pos++; var args = [];
          if (!peek() || peek().t !== ')') { for (;;) { args.push(parseExpr(0)); if (peek() && peek().t === ',') { pos++; continue; } break; } }
          eat(')');
          var f = FUNCS[t.v], fns = args.slice();
          if (!f) throw new Error('未知函数：' + t.v);
          return function (vars) { var vals = fns.map(function (a) { return a(vars); }); return f.apply(null, vals); };
        }
        if (CONSTS[t.v] !== undefined) { var c = CONSTS[t.v]; return function () { return c; }; }
        var name = t.v;
        return function (vars) { return vars[name] === undefined ? 0 : vars[name]; };
      }
      if (t.t === '(') { pos++; var inner = parseExpr(0); eat(')'); return inner; }
      throw new Error('表达式语法错误：' + t.t);
    }
    function parseUnary() {
      var t = peek();
      if (t && (t.t === '+' || t.t === '-')) { pos++; var v = parseUnary(); return t.t === '-' ? function (q) { return -v(q); } : v; }
      return parsePrimary();
    }
    function parseExpr(minPrec) {
      var left = parseUnary();
      for (;;) {
        var t = peek(); if (!t || t.t === ')' || t.t === ',') break;
        var prec = { '+': 1, '-': 1, '*': 2, '/': 2, '^': 4 }[t.t];
        if (!prec || prec < minPrec) break;
        pos++;
        var right = parseExpr(t.t === '^' ? prec : prec + 1);
        (function (op, L, R) { left = function (vars) {
          var a = L(vars), b = R(vars);
          if (op === '+') return a + b; if (op === '-') return a - b;
          if (op === '*') return a * b; if (op === '/') return a / b;
          return Math.pow(a, b);
        }; })(t.t, left, right);
      }
      return left;
    }
    var fn = parseExpr(0);
    if (pos !== ts.length) throw new Error('表达式尾部多余内容');
    return fn;
  }

  /* ---------- 函数图像：data-plot + data-param 滑块 + data-preset 预设 ---------- */
  var plots = new Map();
  function plotState(el) { if (!plots.has(el)) plots.set(el, { params: {}, preset: {} }); return plots.get(el); }
  /* 配置可以写在 data-plot 属性里，也可以写在容器内的 <script type="application/json"> 里
     （后者不受引号与 '>' 影响，长配置更好读）。首次读取后缓存，避免重绘时子节点已被冲掉。 */
  function readCfg(el) {
    var st = plotState(el);
    if ('base' in st) return st.base;
    var raw = el.getAttribute('data-plot') || '';
    if (raw.trim().charAt(0) !== '{') {
      var sc = el.querySelector('script[type="application/json"]');
      if (sc) raw = sc.textContent || '';
    }
    try { st.base = JSON.parse(raw || '{}'); } catch (e) { st.base = null; }
    return st.base;
  }
  function renderPlot(el) {
    var st = plotState(el);
    var base = readCfg(el);
    if (!base) { el.innerHTML = '<p class="small muted">图像配置不是合法 JSON（检查 data-plot 或 script 子节点）</p>'; return; }
    var cfg = Object.assign({}, base, st.preset);
    var params = Object.assign({}, cfg.params || {}, st.params);
    var f, lines;
    try { f = compileExpr(cfg.fn || 'x'); } catch (e) { el.innerHTML = '<p class="small muted">图像表达式有误：' + esc(e.message) + '</p>'; return; }
    lines = (cfg.series || []).map(function (s) { return { f: compileExpr(s.fn || 'x'), color: s.color || '#5179a5', label: s.label || '' }; });
    var a = NUM(cfg.domain && cfg.domain[0], -5), b = NUM(cfg.domain && cfg.domain[1], 5);
    if (b <= a) b = a + 1;
    var W = 720, H = 330, pad = 35;
    var sample = function (g) { var out = []; for (var i = 0; i <= 240; i++) { var x = a + (b - a) * i / 240; try { var y = g(Object.assign({ x: x }, params)); if (isFinite(y)) out.push(y); } catch (e) { } } return out; };
    var all = sample(f); lines.forEach(function (s) { all = all.concat(sample(s.f)); });
    var peak = all.reduce(function (m, v) { return Math.max(m, Math.abs(v)); }, 0);
    var ylim = NUM(cfg.ylim, 0) || Math.max(1, Math.ceil(peak * 1.15 * 10) / 10);
    var X = function (x) { return pad + (x - a) / (b - a) * (W - 2 * pad); };
    var Y = function (y) { return H / 2 - y / ylim * (H / 2 - pad); };
    var svg = '<svg class="plot-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(cfg.title || '函数图像') + '">';
    svg += '<rect width="' + W + '" height="' + H + '" fill="var(--surface-3)"/>';
    for (var gx = 0; gx <= 10; gx++) { var px = pad + gx * (W - 2 * pad) / 10; svg += '<line x1="' + px.toFixed(1) + '" y1="20" x2="' + px.toFixed(1) + '" y2="310" stroke="#dce3d9" stroke-width="1"/>'; }
    for (var gy = 0; gy <= 6; gy++) { var py = 20 + gy * 290 / 6; svg += '<line x1="35" y1="' + py.toFixed(1) + '" x2="685" y2="' + py.toFixed(1) + '" stroke="#dce3d9" stroke-width="1"/>'; }
    var zeroY = Y(0);
    svg += '<line x1="35" y1="' + zeroY.toFixed(1) + '" x2="685" y2="' + zeroY.toFixed(1) + '" stroke="#9daea6" stroke-width="1.5"/>';
    if (a <= 0 && b >= 0) svg += '<line x1="' + X(0).toFixed(1) + '" y1="20" x2="' + X(0).toFixed(1) + '" y2="310" stroke="#9daea6" stroke-width="1.5"/>';
    function curve(g, color, width) {
      var d = '', started = false;
      for (var i = 0; i <= 600; i++) {
        var x = a + (b - a) * i / 600, y;
        try { y = g(Object.assign({ x: x }, params)); } catch (e) { started = false; continue; }
        if (!isFinite(y) || Y(y) < -60 || Y(y) > H + 60) { started = false; continue; }
        d += (started ? 'L' : 'M') + X(x).toFixed(2) + ' ' + Y(y).toFixed(2) + ' ';
        started = true;
      }
      return d ? '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="' + (width || 3.5) + '" stroke-linecap="round" stroke-linejoin="round"/>' : '';
    }
    function lineSeg(x1, y1, x2, y2, color, dash) {
      return '<line x1="' + X(x1).toFixed(1) + '" y1="' + Y(y1).toFixed(1) + '" x2="' + X(x2).toFixed(1) + '" y2="' + Y(y2).toFixed(1) + '" stroke="' + color + '" stroke-width="2.5"' + (dash ? ' stroke-dasharray="6 5"' : '') + '/>';
    }
    (cfg.lines || []).forEach(function (L) {
      var x, y, h = (b - a) / 2000, col = L.color || '#e76f51';
      try {
        if (L.type === 'tangent') {
          x = NUM(typeof L.at === 'string' ? params[L.at] : L.at, 0);
          y = f(Object.assign({ x: x }, params));
          var slope = (f(Object.assign({ x: x + h }, params)) - f(Object.assign({ x: x - h }, params))) / (2 * h);
          svg += lineSeg(x - (b - a) / 4, y - slope * (b - a) / 4, x + (b - a) / 4, y + slope * (b - a) / 4, col);
        } else if (L.type === 'secant') {
          var x1 = NUM(typeof L.from === 'string' ? params[L.from] : L.from, a), x2 = NUM(typeof L.to === 'string' ? params[L.to] : L.to, b);
          svg += lineSeg(x1, f(Object.assign({ x: x1 }, params)), x2, f(Object.assign({ x: x2 }, params)), col);
        } else if (L.type === 'vertical') {
          x = NUM(typeof L.at === 'string' ? params[L.at] : L.at, 0);
          svg += lineSeg(x, -ylim, x, ylim, col, true);
        } else if (L.type === 'horizontal') {
          var yy = NUM(L.y, 0); svg += lineSeg(a, yy, b, yy, col, true);
        }
      } catch (e) { }
    });
    lines.forEach(function (s) { svg += curve(s.f, s.color, 2.6); });
    svg += curve(f, cfg.color || '#167c75', 3.6);
    (cfg.marks || []).forEach(function (mk) {
      var x = NUM(typeof mk.x === 'string' ? params[mk.x] : mk.x, 0), y;
      try { y = NUM(mk.y, f(Object.assign({ x: x }, params))); } catch (e) { y = 0; }
      svg += '<circle cx="' + X(x).toFixed(1) + '" cy="' + Y(y).toFixed(1) + '" r="6" fill="' + (mk.color || '#e76f51') + '" stroke="#fff" stroke-width="2"/>';
      if (mk.label) svg += '<text x="' + (X(x) + 10).toFixed(1) + '" y="' + (Y(y) - 10).toFixed(1) + '" font-size="14" fill="#173b3f">' + esc(mk.label) + '</text>';
    });
    svg += '<text x="678" y="' + (Y(0) - 9).toFixed(1) + '" text-anchor="end" font-size="14" fill="#647477">' + esc(cfg.xlabel || 'x') + '</text>';
    svg += '<text x="' + (X(0) + 10).toFixed(1) + '" y="30" font-size="14" fill="#647477">' + esc(cfg.ylabel || 'y') + '</text>';
    svg += '</svg>';
    var legend = '';
    if (cfg.legend && cfg.legend.length) {
      legend = '<div class="plot-legend">' + cfg.legend.map(function (l) { return '<span><i style="background:' + esc(l.color || '#167c75') + '"></i>' + esc(l.label) + '</span>'; }).join('') + '</div>';
    }
    var readout = '';
    if (cfg.readout !== false) {
      var probe = NUM(typeof cfg.probe === 'string' ? params[cfg.probe] : cfg.probe, 1);
      var parts = [];
      try { parts.push((cfg.label || 'f') + '(' + probe.toFixed(2) + ') = <strong>' + f(Object.assign({ x: probe }, params)).toFixed(6) + '</strong>'); } catch (e) { }
      lines.forEach(function (s) { try { if (s.label) parts.push(esc(s.label) + ' = <strong>' + s.f(Object.assign({ x: probe }, params)).toFixed(6) + '</strong>'); } catch (e) { } });
      if (cfg.note) parts.push(esc(cfg.note));
      readout = '<div class="plot-readout">' + parts.join('　·　') + '</div>';
    }
    el.innerHTML = svg + legend + readout;
  }
  var plotNodes = $$('.plot-box, [data-plot]').filter(function (el) {
    var v = (el.getAttribute('data-plot') || '').trim();
    if (v.charAt(0) === '{') return true;
    return !!el.querySelector('script[type="application/json"]');
  });
  plotNodes.forEach(function (el, i) { if (!el.id) el.id = 'cw-plot-' + (i + 1); renderPlot(el); });

  $$('[data-param]').forEach(function (inp) {
    var targetId = inp.getAttribute('data-plot');
    var el = targetId ? document.getElementById(targetId) : null;
    if (!el) { var host = inp.closest('.lab,.card'); el = host && $('.plot-box', host); }
    if (!el) return;
    var name = inp.getAttribute('data-param');
    function apply() {
      plotState(el).params[name] = NUM(inp.value, 0);
      var out = inp.parentNode && $('[data-value-for="' + name + '"]', inp.parentNode);
      if (!out) out = $('[data-value-for="' + name + '"]');
      if (out) { var d = NUM(inp.getAttribute('data-decimals'), -1); out.textContent = d >= 0 ? NUM(inp.value).toFixed(d) : inp.value; }
      renderPlot(el);
    }
    inp.addEventListener('input', apply);
    inp.addEventListener('change', apply);
    apply();
  });

  $$('[data-preset]').forEach(function (btn) {
    var targetId = btn.getAttribute('data-plot');
    var el = targetId ? document.getElementById(targetId) : null;
    if (!el) { var host = btn.closest('.lab,.card'); el = host && $('.plot-box', host); }
    if (!el) return;
    btn.addEventListener('click', function () {
      var group = targetId ? $$('[data-preset][data-plot="' + targetId + '"]')
                           : $$('[data-preset]', btn.closest('.lab,.card') || document);
      group.forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');
      var cfg = {};
      try { cfg = JSON.parse(btn.getAttribute('data-preset') || '{}'); } catch (e) { }
      plotState(el).preset = cfg;
      renderPlot(el);
    });
    if (btn.classList.contains('active')) {
      try { plotState(el).preset = JSON.parse(btn.getAttribute('data-preset') || '{}'); renderPlot(el); } catch (e) { }
    }
  });

  /* ---------- 自测题（作答写入 localStorage，刷新 / 重开仍在） ---------- */
  var quizKey = document.body.getAttribute('data-progress-key') || 'cw-progress';
  var quizNodes = $$('[data-cw-quiz]');
  quizNodes.forEach(function (quiz, qi) {
    var items = $$('.quiz-item', quiz);
    var score = $('[data-cw-score]', quiz) || (quizNodes.length === 1 ? $('[data-cw-score]') : null);
    var gradable = items.filter(function (q) { return !!q.getAttribute('data-answer'); });
    // 题号用 quiz.id > data-quiz-id > 序号；同一页多份自测不会互相覆盖
    var qid = quiz.getAttribute('data-quiz-id') || quiz.id || ('q' + (qi + 1));
    var storeKey = quizKey + ':quiz:' + qid;
    var saved = readStore(storeKey, {});
    if (!saved || typeof saved !== 'object' || Array.isArray(saved)) saved = {};

    function persist() { writeStore(storeKey, saved); }

    function answerOf(item) { return item.getAttribute('data-answer'); }

    function markDone(item, btn) {
      var ans = answerOf(item), picked = btn ? btn.getAttribute('data-v') : null;
      item.dataset.done = '1';
      $$('.quiz-option', item).forEach(function (o) {
        o.disabled = true;
        if (o.getAttribute('data-v') === ans) o.classList.add('correct');
      });
      if (btn) btn.classList.add('chosen');
      var ok = !!btn && picked === ans;
      if (btn && !ok) btn.classList.add('wrong');
      var fb = $('.quiz-feedback', item);
      if (fb && btn) {
        fb.textContent = ok ? (fb.getAttribute('data-ok') || item.getAttribute('data-ok') || '回答正确。') : (fb.getAttribute('data-no') || item.getAttribute('data-no') || item.getAttribute('data-feedback') || '再想一想，正确答案已标出。');
        fb.style.color = ok ? 'var(--teal)' : 'var(--coral)';
        fb.style.display = 'block';
      }
      return ok;
    }

    function restore() {
      var dirty = false;
      items.forEach(function (item, idx) {
        if (!answerOf(item)) return;
        if (!Object.prototype.hasOwnProperty.call(saved, String(idx))) return;
        var want = String(saved[String(idx)]), btn = null;
        $$('.quiz-option', item).forEach(function (o) { if (o.getAttribute('data-v') === want) btn = o; });
        if (btn) markDone(item, btn);
        else { delete saved[String(idx)]; dirty = true; }   // 选项被改过，旧记录失效
      });
      if (dirty) persist();
    }

    function update() {
      var answered = items.filter(function (q) { return q.dataset.done; }).length;
      var correct = items.filter(function (q) { return q.dataset.done && $('.quiz-option.correct.chosen', q); }).length;
      if (score) score.textContent = correct + ' / ' + (gradable.length || items.length);
      var note = $('[data-cw-quiz-note]', quiz);
      if (note) {
        var total = gradable.length || items.length;
        note.textContent = '· 已答 ' + answered + ' 题' + (answered === total ? (correct === total ? ' · 全对，掌握得不错' : ' · 建议回看例题') : '');
      }
    }

    items.forEach(function (item, idx) {
      if (!answerOf(item)) return;
      $$('.quiz-option', item).forEach(function (btn) {
        btn.addEventListener('click', function () {
          if (item.dataset.done) return;
          saved[String(idx)] = btn.getAttribute('data-v') || '';
          persist();
          markDone(item, btn);
          update();
        });
      });
    });

    var reset = $('[data-cw-quiz-reset]', quiz);
    if (reset) reset.addEventListener('click', function () {
      items.forEach(function (item) {
        delete item.dataset.done;
        $$('.quiz-option', item).forEach(function (o) { o.disabled = false; o.classList.remove('correct', 'wrong', 'chosen'); });
        var fb = $('.quiz-feedback', item);
        if (fb) { fb.textContent = ''; fb.style.display = ''; fb.style.color = ''; }
      });
      saved = {};
      persist();
      update();
    });

    restore();
    update();
  });

  /* ---------- 章节完成进度（localStorage） ---------- */
  var progressKey = document.body.getAttribute('data-progress-key') || 'cw-progress';
  var done = readStore(progressKey, []);
  if (!Array.isArray(done)) done = [];
  var completeBtns = $$('[data-complete]');
  var checkable = completeBtns.map(function (b) { return b.getAttribute('data-complete'); });
  done = done.filter(function (id) { return checkable.indexOf(id) >= 0; });
  var navMarks = $$('[data-nav-for],[data-toc-for]');
  function renderProgress() {
    completeBtns.forEach(function (btn) {
      var id = btn.getAttribute('data-complete'), on = done.indexOf(id) >= 0;
      btn.classList.toggle('primary', on); btn.classList.toggle('secondary', !on);
      btn.textContent = on ? '✓ 本节已完成' : '标记本节已学完';
      var badge = $('[data-done-for="' + id + '"]');
      if (badge) badge.textContent = on ? '已完成 · 随时回来复习' : '';
    });
    navMarks.forEach(function (a) {
      var isNav = a.hasAttribute('data-nav-for');
      var id = a.getAttribute('data-nav-for') || a.getAttribute('data-toc-for');
      var on = done.indexOf(id) >= 0;
      a.classList.toggle('is-done', on);
      if (isNav) { var s = a.querySelector('span'); if (s) s.textContent = on ? '✓' : '§'; }
    });
    var total = checkable.length || $$('.lesson-section').length;
    $$('[data-cw-progress-text]').forEach(function (e) { e.textContent = done.length + ' / ' + total + ' 章'; });
    $$('[data-cw-progress-fill]').forEach(function (e) { e.style.width = (total ? Math.min(1, done.length / total) * 100 : 0) + '%'; });
  }
  completeBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var id = btn.getAttribute('data-complete'), at = done.indexOf(id);
      if (at >= 0) done.splice(at, 1); else done.push(id);
      writeStore(progressKey, done); renderProgress();
    });
  });
  renderProgress();

  /* ---------- 例题双轨：并排对照两种解答 ---------- */
  $$('[data-rigor-compare]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var on = !root.classList.contains('cw-compare');
      root.classList.toggle('cw-compare', on);
      $$('details.example').forEach(function (ex) { ex.classList.toggle('is-compare', on); if (on) ex.open = true; });
      $$('details.rigorous').forEach(function (d) { d.open = on; });
      $$('[data-rigor-compare]').forEach(function (b) {
        b.classList.toggle('active', on);
        b.textContent = on ? (b.getAttribute('data-off-label') || '退出对照') : (b.getAttribute('data-on-label') || '并排对照两种解答');
      });
    });
  });

  /* ---------- 展开/收起全部解析 ---------- */
  $$('[data-expand]').forEach(function (btn) {
    var scopeId = btn.getAttribute('data-expand');
    var scope = (scopeId && scopeId !== 'all') ? document.getElementById(scopeId) : document;
    if (!scope) scope = document;
    btn.addEventListener('click', function () {
      var ds = root.classList.contains('cw-compare') ? $$('details.rigorous', scope) : $$('details', scope);
      var open = ds.some(function (d) { return !d.open; });
      ds.forEach(function (d) { d.open = open; });
      btn.textContent = open ? (btn.getAttribute('data-close-label') || '收起全部解析') : (btn.getAttribute('data-open-label') || '展开全部解析');
    });
  });

  /* ---------- 结课清单（计数元素常写在 .checklist 之外，要向上找；勾选状态持久化） ---------- */
  var checkKey = document.body.getAttribute('data-progress-key') || 'cw-progress';
  var checkBoxesAll = $$('[data-checklist]');
  function countLabel(box) {
    var hit = $('[data-check-count]', box);
    if (hit) return hit;
    var host = box.parentNode;
    while (host && host.nodeType === 1) {
      var cand = $$('[data-check-count]', host).filter(function (e) {
        var owner = e.closest('[data-checklist]');
        return !owner || owner === box;
      })[0];
      if (cand) return cand;
      host = host.parentNode;
    }
    var all = $$('[data-check-count]');
    return (all.length === 1 && checkBoxesAll.length === 1) ? all[0] : null;
  }
  checkBoxesAll.forEach(function (box, bi) {
    var boxes = $$('input[type="checkbox"]', box), label = countLabel(box);
    var key = checkKey + ':check:' + (box.getAttribute('data-checklist-id') || bi);
    var saved = readStore(key, []);
    if (!Array.isArray(saved)) saved = [];
    saved.forEach(function (i) { if (boxes[i]) boxes[i].checked = true; });
    function update() {
      if (label) label.textContent = '完成 ' + boxes.filter(function (b) { return b.checked; }).length + ' / ' + boxes.length + ' 项';
    }
    box.addEventListener('change', function () {
      var on = [];
      boxes.forEach(function (b, i) { if (b.checked) on.push(i); });
      writeStore(key, on);
      update();
    });
    update();
  });

  /* ---------- 长公式横向滑动：真的溢出（>2px）才加 is-scroll（同时显示滚动条并右缘渐隐），滑到底撤掉 ---------- */
  var mathBoxes = $$('.formula, .equation');
  function mathScrollSync() {
    mathBoxes.forEach(function (el) {
      var max = el.scrollWidth - el.clientWidth;
      el.classList.toggle('is-scroll', max > 2);
      el.classList.toggle('is-end', max > 2 && el.scrollLeft >= max - 2);
    });
  }
  mathBoxes.forEach(function (el) { el.addEventListener('scroll', mathScrollSync, { passive: true }); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(mathScrollSync);

  /* ---------- 字号三档（唯一保留的显示控制） ---------- */
  var steps = [1, 1.12, 1.24], cur = 0;
  var savedScale = readStore('cw-font-scale', 1);
  var si = steps.indexOf(Number(savedScale)); if (si >= 0) cur = si;
  function applyFont() {
    root.style.setProperty('--font-scale', steps[cur]);
    $$('[data-font-toggle]').forEach(function (b) { b.textContent = ['A＋', 'A＋＋', 'A'][cur]; b.setAttribute('aria-label', '当前字号 ' + (cur + 1) + ' 档，点击切换'); });
    writeStore('cw-font-scale', steps[cur]);
    mathScrollSync();
  }
  $$('[data-font-toggle]').forEach(function (b) { b.addEventListener('click', function () { cur = (cur + 1) % steps.length; applyFont(); navFadeSync(); }); });
  applyFont();

  /* ---------- 滚动进度 / 目录高亮 / 回到顶部 ---------- */
  var sections = $$('.lesson-section[id]');
  var navLinks = $$('[data-cw-toc] a, [data-cw-bottom] a');
  var ticking = false;

  /* 底部导航：模块多时横向滑动；自动把当前章节滚到中间；右缘渐隐提示还能滑 */
  var bottomNav = $('[data-cw-bottom]');
  var navFade = null, navCur = '';
  function navFadeSync() {
    if (!bottomNav) return;
    var max = bottomNav.scrollWidth - bottomNav.clientWidth;
    if (max <= 2) { if (navFade) navFade.classList.remove('is-on'); return; }
    if (!navFade) {
      navFade = document.createElement('div');
      navFade.className = 'nav-fade';
      navFade.setAttribute('aria-hidden', 'true');
      document.body.appendChild(navFade);
    }
    navFade.style.height = bottomNav.getBoundingClientRect().height + 'px';
    navFade.classList.toggle('is-on', bottomNav.scrollLeft < max - 2);
  }
  function navReveal(id) {
    if (!bottomNav || !id || id === navCur) return;
    navCur = id;
    var a = $('[data-nav-for="' + id + '"]', bottomNav);
    if (!a) return;
    var max = bottomNav.scrollWidth - bottomNav.clientWidth;
    if (max > 2) {
      var target = Math.max(0, Math.min(max, a.offsetLeft - (bottomNav.clientWidth - a.offsetWidth) / 2));
      try { bottomNav.scrollTo({ left: target, behavior: 'smooth' }); } catch (e) { bottomNav.scrollLeft = target; }
    }
  }
  if (bottomNav) {
    bottomNav.addEventListener('scroll', navFadeSync, { passive: true });
    navFadeSync();
  }

  function onScroll() {
    var h = document.documentElement, max = h.scrollHeight - h.clientHeight;
    var pct = max > 0 ? Math.min(100, (window.scrollY || h.scrollTop) / max * 100) : 0;
    $$('[data-scroll-progress]').forEach(function (e) { e.style.width = pct + '%'; });
    var current = sections.length ? sections[0].id : '';
    sections.forEach(function (s) { if (s.getBoundingClientRect().top < 180) current = s.id; });
    navLinks.forEach(function (a) { a.classList.toggle('active', a.getAttribute('href') === '#' + current); });
    navReveal(current);
    ticking = false;
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  window.addEventListener('resize', function () { navFadeSync(); onScroll(); mathScrollSync(); });
  window.addEventListener('load', function () { navFadeSync(); mathScrollSync(); });
  onScroll();
  $$('[data-top]').forEach(function (b) { b.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); }); });

  /* ---------- 课堂配图放大（lightbox，data-zoom 触发；同 data-zoom-group 可左右切换） ---------- */
  var zoomImgs = $$('.figure img[data-zoom]');
  if (zoomImgs.length) {
    var mask = null, bigImg = null, bigCap = null, counter = null, prevBtn = null, nextBtn = null;
    var zlist = [], zcur = 0, zPrevFocus = null;

    function zoomCaption(el) {
      var fig = el.parentNode;
      while (fig && !(fig.classList && fig.classList.contains('figure'))) fig = fig.parentNode;
      if (fig) { var c = $('.figcap', fig); if (c) return c.textContent.replace(/\s+/g, ' ').trim(); }
      return el.getAttribute('alt') || '';
    }
    function zoomGroup(el) {
      var g = el.getAttribute('data-zoom-group');
      if (!g) return [el];
      return zoomImgs.filter(function (x) { return x.getAttribute('data-zoom-group') === g; });
    }
    function zoomEnsure() {
      if (mask) return;
      mask = document.createElement('div');
      mask.className = 'cw-lb';
      mask.setAttribute('role', 'dialog');
      mask.setAttribute('aria-modal', 'true');
      mask.setAttribute('aria-label', '放大查看课堂配图');
      function mkBtn(cls, label, text) {
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'cw-lb-btn ' + cls; b.setAttribute('aria-label', label); b.textContent = text;
        return b;
      }
      var closeBtn = mkBtn('cw-lb-close', '关闭', '×');
      prevBtn = mkBtn('cw-lb-prev', '上一张', '‹');
      nextBtn = mkBtn('cw-lb-next', '下一张', '›');
      var fig = document.createElement('figure');
      fig.className = 'cw-lb-fig';
      bigImg = document.createElement('img');
      bigImg.className = 'cw-lb-img'; bigImg.alt = '';
      bigCap = document.createElement('figcaption');
      bigCap.className = 'cw-lb-cap';
      var bar = document.createElement('div');
      bar.className = 'cw-lb-bar';
      counter = document.createElement('span');
      bar.appendChild(counter);
      fig.appendChild(bigImg); fig.appendChild(bigCap); fig.appendChild(bar);
      mask.appendChild(closeBtn); mask.appendChild(prevBtn); mask.appendChild(nextBtn); mask.appendChild(fig);
      document.body.appendChild(mask);
      closeBtn.addEventListener('click', zoomClose);
      prevBtn.addEventListener('click', function () { zoomGo(-1); });
      nextBtn.addEventListener('click', function () { zoomGo(1); });
      mask.addEventListener('click', function (e) { if (e.target === mask) zoomClose(); });
    }
    function zoomRender() {
      var el = zlist[zcur];
      if (!el) return;
      bigImg.src = el.currentSrc || el.src;
      bigImg.alt = zoomCaption(el);
      bigCap.textContent = zoomCaption(el);
      counter.textContent = zlist.length > 1 ? (zcur + 1) + ' / ' + zlist.length : '';
      prevBtn.disabled = zlist.length <= 1;
      nextBtn.disabled = zlist.length <= 1;
    }
    function zoomGo(d) {
      if (zlist.length <= 1) return;
      zcur = (zcur + d + zlist.length) % zlist.length;
      zoomRender();
    }
    function zoomOpen(el) {
      zlist = zoomGroup(el); zcur = Math.max(0, zlist.indexOf(el));
      zoomEnsure(); zoomRender();
      zPrevFocus = document.activeElement;
      mask.classList.add('is-open');
      root.classList.add('cw-lb-lock');
      $('.cw-lb-close', mask).focus();
    }
    function zoomClose() {
      if (!mask) return;
      mask.classList.remove('is-open');
      root.classList.remove('cw-lb-lock');
      bigImg.removeAttribute('src');
      if (zPrevFocus && zPrevFocus.focus) zPrevFocus.focus();
    }
    document.addEventListener('keydown', function (e) {
      if (!mask || !mask.classList.contains('is-open')) return;
      if (e.key === 'Escape') { e.preventDefault(); zoomClose(); }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); zoomGo(-1); }
      else if (e.key === 'ArrowRight') { e.preventDefault(); zoomGo(1); }
    });
    zoomImgs.forEach(function (img) {
      img.setAttribute('tabindex', '0');
      img.setAttribute('role', 'button');
      img.setAttribute('aria-label', '放大查看：' + (zoomCaption(img) || '课堂配图'));
      img.addEventListener('click', function () { zoomOpen(img); });
      img.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); zoomOpen(img); }
      });
    });
  }
})();
