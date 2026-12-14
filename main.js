/* RASID project page. Everything here is an enhancement: the page reads fine without it. */
(function () {
  'use strict';
  var doc = document;
  doc.documentElement.className = 'js';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var io = 'IntersectionObserver' in window;
  function $$(sel, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(sel)); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  var MINUS = '−';
  function signed(v, dec) { var s = Math.abs(v).toFixed(dec); return (v < 0 && s !== (0).toFixed(dec) ? MINUS : '+') + s; }

  function onceVisible(els, threshold, fn) {
    if (!io || reduce) { els.forEach(fn); return; }
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { obs.unobserve(e.target); fn(e.target); } });
    }, { threshold: threshold, rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el) { obs.observe(el); });
  }

  /* The title's rosettes: the pattern draws in and signals run while the title is on screen.
     Pointing at a channel sends its report to the heart, and an answer goes out on the right. */
  var hero = doc.querySelector('.hero');
  if (hero && !reduce) {
    if (io) new IntersectionObserver(function (e) { hero.classList.toggle('live', e[0].isIntersecting); }, { threshold: 0.2 }).observe(hero);
    else hero.classList.add('live');
    /* A point fires once and is left to finish: no restarts while it runs. */
    var fire = function (rose, k) {
      var ch = rose.querySelector('.ro-ch[data-k="' + k + '"]');
      var lab = rose.querySelector('.ro-lab--on[data-k="' + k + '"]');
      if (!ch || ch.classList.contains('fire')) return false;
      [ch, lab].forEach(function (el) {
        if (!el) return;
        el.classList.add('fire');
        setTimeout(function () { el.classList.remove('fire'); }, 3400);
      });
      return true;
    };
    var left = hero.querySelector('.rosette--l'), right = hero.querySelector('.rosette--r');
    $$('.rosette', hero).forEach(function (rose) {
      var hit = rose.querySelector('.ro-hit'), cur = -1;
      if (!hit) return;
      var mark = function (k, on) {
        if (k < 0) return;
        $$('[data-k="' + k + '"].ro-halo, [data-k="' + k + '"].ro-lab--hov', rose).forEach(function (el) { el.classList.toggle('hov', on); });
      };
      /* The pointer lights the point it is nearest to, by angle around the centre. */
      hit.addEventListener('pointermove', function (e) {
        var r = rose.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
        var k = Math.hypot(dx, dy) < r.width * 0.1 ? -1 : Math.round(((Math.atan2(dx, -dy) * 180 / Math.PI + 360) % 360) / 60) % 6;
        if (k === cur) return;
        mark(cur, false); cur = k; mark(k, true);
        if (k < 0) return;
        if (fire(rose, k) && rose === left && right) {
          var out = (k + 4) % 6;
          setTimeout(function () { fire(right, out); }, 2400);   /* the report reaches the heart, an answer goes out */
        }
      });
      hit.addEventListener('pointerleave', function () { mark(cur, false); cur = -1; });
    });
  }

  /* Headings rise in, figures play their entrance once. */
  onceVisible($$('.reveal'), 0.2, function (el) { el.classList.add('is-in'); });
  onceVisible($$('.anim'), 0.3, function (el) { el.classList.add('is-in'); });

  /* Headline numbers count up once. */
  function ease(t) { return 1 - Math.pow(1 - t, 3); }
  var nums = $$('[data-count]');
  onceVisible(nums, 0.6, function (el) {
    var target = parseFloat(el.getAttribute('data-count'));
    var dec = parseInt(el.getAttribute('data-dec') || '0', 10);
    var suffix = el.getAttribute('data-suffix') || '';
    function out(v) { el.textContent = v.toFixed(dec) + suffix; }
    if (reduce) { out(target); return; }
    var t0 = null;
    requestAnimationFrame(function step(ts) {
      if (t0 === null) t0 = ts;
      var p = Math.min(1, (ts - t0) / 1000);
      out(target * ease(p));
      if (p < 1) requestAnimationFrame(step); else out(target);
    });
  });

  /* ---------- The story: the system diagram builds as you scroll ----------
     Scroll position maps to a place between two steps. The camera glides between
     the two framings (eased toward its target every frame, so wheel jumps feel smooth);
     a step's pieces pop in once the camera is most of the way there. */
  var story = doc.getElementById('story');
  if (story) {
    var stage = story.querySelector('.st-stage');
    var slide = story.querySelector('.dg-slide');
    var tpl = doc.getElementById('st-scene');
    if (tpl && tpl.content) slide.appendChild(tpl.content.cloneNode(true));
    var steps = $$('.st-step', story);
    var dots = $$('.st-dot', story);
    var ticks = $$('.st-track li', story);
    var fill = story.querySelector('.st-fill');
    var railMouse = story.querySelector('.st-rail .mouse');
    var parts = $$('[data-b]', slide).map(function (el) { return { el: el, b: parseInt(el.getAttribute('data-b'), 10) }; });
    var chapters = steps.map(function (li) {
      var mb = li.getAttribute('data-mbox');
      return { last: parseInt(li.getAttribute('data-last'), 10), box: li.getAttribute('data-box').split(',').map(Number),
               mbox: mb ? mb.split(',').map(Number) : null };
    });
    var N = chapters.length;
    var cur = null;

    /* camera for one step: centre (in slide pixels) and log of the scale */
    function cam(i) {
      var c = chapters[clamp(i, 0, N - 1)];
      var w = stage.clientWidth, h = stage.clientHeight;
      var box = (w < 640 && c.mbox) ? c.mbox : c.box;
      var isLast = i >= N - 1;
      var pad = isLast ? 1.03 : 1.1;
      var s = Math.min(w / (box[2] * pad), h / (box[3] * pad), 1.5);
      if (w < 640 && !isLast) s = Math.max(s, 0.7);
      return { x: box[0] + box[2] / 2, y: box[1] + box[3] / 2, l: Math.log(s) };
    }
    function smooth(t) { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); }
    var target = null, now = null, raf = 0;
    function paint() {
      var w = stage.clientWidth, h = stage.clientHeight, s = Math.exp(now.l);
      slide.style.transform = 'translate(' + (w / 2 - now.x * s).toFixed(1) + 'px,' + (h / 2 - now.y * s).toFixed(1) + 'px) scale(' + s.toFixed(4) + ')';
    }
    function loop() {
      raf = 0;
      var k = 0.14, done = true;
      ['x', 'y', 'l'].forEach(function (key) {
        var d = target[key] - now[key];
        if (Math.abs(d) > (key === 'l' ? 0.0008 : 0.3)) { now[key] += d * k; done = false; } else now[key] = target[key];
      });
      paint();
      if (!done) raf = requestAnimationFrame(loop);
    }
    function aim(t) {
      target = t;
      if (!now || reduce) { now = { x: t.x, y: t.y, l: t.l }; paint(); return; }
      if (!raf) raf = requestAnimationFrame(loop);
    }

    function show(i) {
      if (i === cur) return;
      var forward = cur === null || i > cur;
      cur = i;
      var last = i < 0 ? 0 : chapters[i].last;
      var prev = i <= 0 ? 0 : chapters[i - 1].last;
      var isEnd = i === N - 1;
      var order = 0;
      parts.forEach(function (p) {
        var on = p.b <= last;
        var fresh = on && p.b > prev;
        p.el.style.setProperty('--d', fresh && forward ? String((p.b - prev - 1) * 140 + (order++ % 6) * 25) : '0');
        p.el.classList.toggle('on', on);
        p.el.classList.toggle('past', on && !fresh && !isEnd);
      });
      steps.forEach(function (li, k) {
        li.classList.toggle('on', k === i);
        if (k === i) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
      });
      dots.forEach(function (d, k) { d.classList.toggle('on', k === i); });
      ticks.forEach(function (t, k) { t.classList.toggle('on', k === i); t.classList.toggle('done', k < i); });
      story.classList.toggle('at-end', isEnd);
      if (railMouse && !isEnd && !reduce) { railMouse.classList.remove('go'); void railMouse.offsetWidth; railMouse.classList.add('go'); }
    }

    var ticking = false;
    function update() {
      ticking = false;
      var r = story.getBoundingClientRect();
      var vh = window.innerHeight;
      var span = r.height - vh;
      var P = clamp(-r.top / span, 0, 1) * N;          /* 0 .. N */
      var i = Math.min(N - 1, Math.floor(P));
      var f = P - i;
      if (fill) fill.style.setProperty('--p', (P / N).toFixed(3));
      if (r.top > vh * 0.85) { show(-1); aim(cam(0)); return; }
      if (reduce || i >= N - 1) { show(i); aim(cam(i)); return; }
      /* hold on step i, then glide to step i + 1 over the last 45% of its stretch */
      var t = smooth((f - 0.55) / 0.45);
      var a = cam(i), b = cam(i + 1);
      aim({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, l: a.l + (b.l - a.l) * t });
      show(f > 0.82 ? i + 1 : i);
    }
    function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', function () { now = null; var c = cur; cur = null; show(c === null ? -1 : c); update(); });
    show(-1);
    update();
  }

  /* ---------- Experiments: the index follows the one you are reading ---------- */
  var expLinks = $$('.exp-index a');
  if (expLinks.length && io) {
    var expObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        expLinks.forEach(function (a) {
          var on = a.getAttribute('href') === '#' + e.target.id;
          a.classList.toggle('on', on);
          if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
        });
      });
    }, { rootMargin: '-40% 0px -55% 0px' });
    $$('.exp').forEach(function (el) { expObs.observe(el); });
  }

  /* ---------- Pinned tours: scroll position picks the step ----------
     The section is tall and its content sticks; each stretch of scroll is one step,
     so the highlighted step and the picture always change together. */
  function tour(section, n, onStep) {
    var cur = null, ticking = false, still = false;
    var inner = section.firstElementChild && section.firstElementChild.firstElementChild;
    /* if the window is too short to hold the pinned content, show everything in order instead */
    function fit() {
      section.classList.remove('static');
      onStep(0);  /* measure the pinned layout as it shows one step */
      still = !!inner && inner.offsetHeight > window.innerHeight - 8;
      section.classList.toggle('static', still);
      cur = null;
    }
    function update() {
      ticking = false;
      if (still) { if (cur !== -1) { cur = -1; onStep(-1); } return; }
      var r = section.getBoundingClientRect();
      var span = r.height - window.innerHeight;
      var i = span > 0 ? Math.min(n - 1, Math.floor(clamp(-r.top / span, 0, 0.9999) * n)) : 0;
      if (i !== cur) { cur = i; onStep(i); }
    }
    function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
    window.addEventListener('scroll', onScroll, { passive: true });
    var rt;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { fit(); update(); }, 120); });
    fit();
    update();
    /* scroll so that step i is showing (middle of its stretch) */
    return function go(i) {
      var r = section.getBoundingClientRect();
      var span = r.height - window.innerHeight;
      window.scrollTo({ top: window.scrollY + r.top + span * (i + 0.5) / n, behavior: reduce ? 'auto' : 'smooth' });
    };
  }

  /* RASID Community: the phone screen follows the step */
  var phScroll = doc.querySelector('.ph-scroll');
  if (phScroll) {
    var phItems = $$('.phone-steps li', phScroll);
    var screens = $$('.phone-screen img', phScroll);
    var goPhone = tour(phScroll, phItems.length, function (i) {
      screens.forEach(function (im) { im.classList.toggle('is-on', im.getAttribute('data-s') === String(Math.max(i, 0))); });
      phItems.forEach(function (li, k) {
        li.classList.toggle('is-on', k === i);
        var b = li.querySelector('button');
        if (k === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
      });
    });
    $$('.ph-step', phScroll).forEach(function (b) {
      b.addEventListener('click', function () { goPhone(parseInt(b.getAttribute('data-s'), 10)); });
    });
  }

  /* RASID Admin: a tour of the Dashboard, then the Analysis view, zooming to each callout */
  var adScroll = doc.querySelector('.coord-scroll');
  if (adScroll) {
    var adItems = $$('.coord-steps li', adScroll);
    var tabs = $$('[role="tab"]', adScroll);
    var views = $$('.br-view', adScroll);
    var pinsAll = $$('.pin', adScroll);
    function zoom(view, pin) {
      var st = view.querySelector('.br-stage'), im = view.querySelector('img');
      if (!pin) { st.style.transform = ''; st.style.setProperty('--k', '1'); return; }
      var W = view.clientWidth, H = view.clientHeight;
      var k = W < 640 ? 2.6 : 2.1;
      var px = parseFloat(pin.style.left) / 100 * W, py = parseFloat(pin.style.top) / 100 * H;
      var tx = clamp(W / 2 - px * k, W - W * k, 0), ty = clamp(H / 2 - py * k, H - H * k, 0);
      im.sizes = Math.round(W * k) + 'px';  /* fetch the sharper file for the zoomed view */
      st.style.setProperty('--k', String(k));
      st.style.transform = 'translate(' + tx.toFixed(1) + 'px,' + ty.toFixed(1) + 'px) scale(' + k + ')';
    }
    function showView(v) {
      tabs.forEach(function (t) {
        var on = t.getAttribute('data-v') === v;
        t.setAttribute('aria-selected', on ? 'true' : 'false');
        t.tabIndex = on ? 0 : -1;
      });
      views.forEach(function (el) { el.hidden = el.getAttribute('data-v') !== v; });
    }
    var adDots = $$('.coord-dots i', adScroll);
    var goAdmin = tour(adScroll, adItems.length, function (i) {
      if (i < 0) {  /* not pinned: both views, no zoom */
        views.forEach(function (el) { el.hidden = false; zoom(el, null); });
        pinsAll.forEach(function (p) { p.classList.remove('hot'); });
        return;
      }
      adDots.forEach(function (d, k) { d.classList.toggle('on', k === i); d.classList.toggle('done', k < i); });
      var li = adItems[i], v = li.getAttribute('data-v');
      var pinId = li.id ? li.id.replace('coord-', '') : null;
      showView(v);
      var view = adScroll.querySelector('.br-view[data-v="' + v + '"]');
      var pin = pinId ? view.querySelector('.pin[data-pin="' + pinId + '"]') : null;
      zoom(view, pin);
      pinsAll.forEach(function (p) { p.classList.toggle('hot', p === pin); });
      adItems.forEach(function (x, k) { x.classList.toggle('on', k === i); });
    });
    function firstOf(v) { for (var k = 0; k < adItems.length; k++) if (adItems[k].getAttribute('data-v') === v) return k; return 0; }
    tabs.forEach(function (t, k) {
      t.addEventListener('click', function () { goAdmin(firstOf(t.getAttribute('data-v'))); });
      t.addEventListener('keydown', function (ev) {
        var d = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
        if (!d) return;
        ev.preventDefault();
        var next = tabs[(k + d + tabs.length) % tabs.length];
        next.focus();
        goAdmin(firstOf(next.getAttribute('data-v')));
      });
    });
    pinsAll.forEach(function (p) {
      p.addEventListener('click', function () { goAdmin(parseInt(p.getAttribute('data-step'), 10)); });
    });
  }

  /* ---------- The damage map: two layers, ranks on hover ---------- */
  var mapFig = doc.getElementById('dmap');
  if (mapFig) {
    var segs = $$('.seg button', mapFig);
    var tip = mapFig.querySelector('.map-tip');
    var wrap = mapFig.querySelector('.map-wrap');
    var auto = null, touched = false;
    function layer(name, focus) {
      mapFig.setAttribute('data-layer', name);
      segs.forEach(function (b) {
        var on = b.getAttribute('data-layer') === name;
        b.setAttribute('aria-checked', on ? 'true' : 'false');
        b.tabIndex = on ? 0 : -1;
        if (on && focus) b.focus();
      });
    }
    function stopAuto() { touched = true; if (auto) { clearTimeout(auto); auto = null; } }
    layer('reports');
    segs.forEach(function (b, k) {
      b.addEventListener('click', function () { stopAuto(); layer(b.getAttribute('data-layer')); });
      b.addEventListener('keydown', function (ev) {
        var d = (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') ? 1 : (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') ? -1 : 0;
        if (!d) return;
        ev.preventDefault(); stopAuto();
        layer(segs[(k + d + segs.length) % segs.length].getAttribute('data-layer'), true);
      });
    });
    /* Once, when the map is first in view: show the official layer, then return. */
    if (io && !reduce) {
      var mapObs = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (!e.isIntersecting || touched) return;
          mapObs.disconnect();
          auto = setTimeout(function () {
            if (touched) return;
            layer('official');
            auto = setTimeout(function () { if (!touched) layer('reports'); auto = null; }, 3200);
          }, 1400);
        });
      }, { threshold: 0.6 });
      mapObs.observe(mapFig);
    }
    var hits = $$('.dm-hit path', mapFig);
    function showTip(p, x, y) {
      hits.forEach(function (h) { h.classList.toggle('hot', h === p); });
      tip.innerHTML = '<b></b><span class="r"></span><br><span class="o"></span>';
      tip.querySelector('b').textContent = p.getAttribute('data-n');
      tip.querySelector('.r').textContent = 'Citizen reports: #' + p.getAttribute('data-rr') + ' of 11';
      tip.querySelector('.o').textContent = 'Official inspections: #' + p.getAttribute('data-ro') + ' of 11';
      tip.hidden = false;
      var w = wrap.clientWidth;
      var half = tip.offsetWidth / 2;
      tip.style.left = clamp(x, half, w - half) + 'px';
      tip.style.top = Math.max(y, tip.offsetHeight + 16) + 'px';
    }
    function hideTip() { tip.hidden = true; hits.forEach(function (h) { h.classList.remove('hot'); }); }
    hits.forEach(function (p) {
      p.addEventListener('pointermove', function (ev) {
        stopAuto();
        var r = wrap.getBoundingClientRect();
        showTip(p, ev.clientX - r.left, ev.clientY - r.top);
      });
      p.addEventListener('pointerleave', hideTip);
      p.addEventListener('focus', function () {
        stopAuto();
        var r = wrap.getBoundingClientRect(), b = p.getBoundingClientRect();
        showTip(p, b.left + b.width / 2 - r.left, b.top + b.height / 2 - r.top);
      });
      p.addEventListener('blur', hideTip);
    });
  }

  /* ---------- Listening for silence: a live z-score ---------- */
  var qw = doc.getElementById('quietw');
  if (qw) {
    var range = qw.querySelector('input');
    var outEl = qw.querySelector('output');
    var panels = $$('.qw-panel', qw);
    range.disabled = false;
    function update() {
      var s = parseInt(range.value, 10) / 100;
      var o = Math.round(20 * (1 - s));
      outEl.textContent = range.value + '%';
      var said = [];
      panels.forEach(function (pn) {
        var lam = parseFloat(pn.getAttribute('data-exp'));
        var z = (o - lam) / Math.sqrt(lam);
        var flag = z < -2;
        pn.classList.toggle('is-flag', flag);
        pn.querySelector('.qw-c').textContent = o;
        pn.querySelector('.qw-o').textContent = o;
        pn.querySelector('.qw-zv').textContent = signed(z, 1);
        pn.querySelector('.qw-needle').style.setProperty('--p', clamp(50 + z * 10, 1, 99).toFixed(1));
        pn.querySelector('.qw-verdict').textContent = flag ? 'flagged' : 'not flagged';
        said.push(pn.querySelector('.qw-head').textContent + ': z ' + signed(z, 1) + ', ' + (flag ? 'flagged' : 'not flagged'));
      });
      range.setAttribute('aria-valuetext', range.value + '% removed. ' + said.join('. '));
    }
    range.addEventListener('input', update);
    update();
  }

  /* ---------- Charts: point at a dot to name it ---------- */
  $$('.chart-fig').forEach(function (fig) {
    var tip = fig.querySelector('.c-tip');
    if (!tip) return;
    $$('.c-pt[data-n]', fig).forEach(function (pt) {
      var svg = pt.ownerSVGElement;
      function show() {
        svg.classList.add('dim'); pt.classList.add('hot');
        tip.textContent = pt.getAttribute('data-n'); tip.hidden = false;
        var f = fig.getBoundingClientRect(), b = pt.getBoundingClientRect();
        var half = tip.offsetWidth / 2;
        tip.style.left = clamp(b.left + b.width / 2 - f.left, half, f.width - half) + 'px';
        tip.style.top = (b.top - f.top) + 'px';
      }
      function hide() { svg.classList.remove('dim'); pt.classList.remove('hot'); tip.hidden = true; }
      pt.addEventListener('pointerenter', show);
      pt.addEventListener('pointerleave', hide);
      pt.addEventListener('click', show);
    });
  });

  /* ---------- Tap to enlarge ---------- */
  var dlg = doc.querySelector('.lightbox');
  if (dlg && typeof dlg.showModal === 'function') {
    var lbImg = dlg.querySelector('img');
    var pan = dlg.querySelector('.lb-scroll');
    var lastFocus = null;
    $$('a.zoom').forEach(function (a) {
      a.addEventListener('click', function (ev) {
        ev.preventDefault();
        var img = a.querySelector('img') || doc.querySelector('.st-still img');
        lbImg.classList.remove('is-wide'); dlg.classList.remove('is-wide');
        pan.removeAttribute('tabindex'); pan.removeAttribute('role'); pan.removeAttribute('aria-label');
        lbImg.onload = function () {
          if (lbImg.naturalWidth > lbImg.naturalHeight * 1.3) {
            lbImg.classList.add('is-wide'); dlg.classList.add('is-wide');
            if (pan.scrollWidth > pan.clientWidth + 1) {
              pan.setAttribute('tabindex', '0'); pan.setAttribute('role', 'region');
              pan.setAttribute('aria-label', 'Enlarged figure, scroll to pan');
            }
          }
        };
        lbImg.src = a.getAttribute('href');
        lbImg.alt = img ? img.alt : '';
        lastFocus = a;
        doc.documentElement.classList.add('lb-open');
        dlg.showModal();
      });
    });
    function close() { dlg.close(); }
    dlg.querySelector('.lb-close').addEventListener('click', close);
    dlg.addEventListener('click', function (ev) { if (ev.target === dlg) close(); });
    dlg.addEventListener('close', function () {
      doc.documentElement.classList.remove('lb-open');
      lbImg.removeAttribute('src');
      if (lastFocus) lastFocus.focus();
    });
  }

  /* Only regions that actually scroll sideways should be tab stops. */
  var scrollers = $$('.table-wrap, pre');
  function tidyTabStops() {
    requestAnimationFrame(function () {
      var scrolls = scrollers.map(function (el) { return el.scrollWidth > el.clientWidth + 1; });
      scrollers.forEach(function (el, i) { if (scrolls[i]) el.setAttribute('tabindex', '0'); else el.removeAttribute('tabindex'); });
    });
  }
  tidyTabStops();
  var details = doc.querySelector('.results details');
  if (details) details.addEventListener('toggle', tidyTabStops);
  var rt;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(tidyTabStops, 150); });

  /* Copy citation. */
  var copyBtn = doc.querySelector('.copy');
  if (copyBtn) {
    var status = doc.querySelector('.copy-status');
    var code = doc.getElementById(copyBtn.getAttribute('data-target'));
    copyBtn.hidden = false;
    copyBtn.addEventListener('click', function () {
      var text = code.textContent;
      function done(ok) {
        status.textContent = ok ? 'Copied to the clipboard.' : 'Select the text above and copy it.';
        setTimeout(function () { status.textContent = ''; }, 2600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
      } else {
        var r = doc.createRange(); r.selectNodeContents(code);
        var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        var ok = false; try { ok = doc.execCommand('copy'); } catch (e) {}
        done(ok);
      }
    });
  }

  /* Skip links, back-to-top and the title's Cite link jump straight to their target. With smooth
     scrolling they would glide through the pinned tours and play every step on the way; instead
     the page fades out, jumps, and fades back in (no fade with reduced motion). */
  var root = doc.documentElement, jumpTimer = null;
  function jumpTo(el, done) {
    function go() {
      var prev = root.style.scrollBehavior;
      root.style.scrollBehavior = 'auto';
      var y = el.id === 'top' ? 0 : el.getBoundingClientRect().top + window.scrollY;
      void root.offsetHeight;  /* apply the style now, or the browser may still scroll smoothly */
      window.scrollTo(0, y);
      root.style.scrollBehavior = prev;
      done();
    }
    if (reduce) { go(); return; }
    clearTimeout(jumpTimer);
    root.classList.add('jumping');
    jumpTimer = setTimeout(function () {
      go();
      requestAnimationFrame(function () { requestAnimationFrame(function () { root.classList.remove('jumping'); }); });
    }, 150);
  }
  $$('a.sk, a.to-top, a.skip, .links a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (ev) {
      var id = a.getAttribute('href').slice(1), el = doc.getElementById(id);
      if (!el || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      jumpTo(el, function () {
        if (!el.hasAttribute('tabindex')) el.setAttribute('tabindex', '-1');
        el.focus({ preventScroll: true });
        if (a.closest('.links') && history.pushState) history.pushState(null, '', '#' + id);
      });
    });
  });

  /* Back to the top: shown once the title is out of view. The scroll story keeps its scroll rail
     (and, on phones, its cue) near the same corner, so the button steps aside while the story is on screen. */
  var toTop = doc.querySelector('.to-top');
  if (toTop) {
    var storyEl = doc.querySelector('.story');
    var ttTick = false;
    var placeTop = function () {
      ttTick = false;
      var vh = window.innerHeight, inStory = false;
      if (storyEl) { var r = storyEl.getBoundingClientRect(); inStory = r.top < vh && r.bottom > 0; }
      toTop.classList.toggle('on', window.scrollY > vh * 0.9 && !inStory);
    };
    window.addEventListener('scroll', function () { if (!ttTick) { ttTick = true; requestAnimationFrame(placeTop); } }, { passive: true });
    window.addEventListener('resize', placeTop);
    placeTop();
  }

  window.rasidReady = true;
})();
