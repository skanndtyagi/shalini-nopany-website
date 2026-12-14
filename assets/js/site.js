(function(){
  'use strict';

  var doc = document, body = doc.body, root = doc.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';

  function $(sel, ctx){ return (ctx || doc).querySelector(sel); }
  function $$(sel, ctx){ return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }

  // Page scroll lock shared by the menu and the photo viewer (counted, so overlapping uses can't unlock early).
  var locks = 0;
  function lock(on){
    locks = Math.max(0, locks + (on ? 1 : -1));
    body.classList.toggle('lock', locks > 0);
  }
  // Everything behind an open overlay is made inert: no focus, no taps, hidden from screen readers.
  function inert(sel, on){ $$(sel).forEach(function(el){ el.inert = on; }); }

  /* ---------------- menu ---------------- */
  (function(){
    var toggle = $('.menu-toggle'), sidebar = $('.sidebar'), scrim = $('.scrim');
    if (!toggle || !sidebar) return;
    var mq = window.matchMedia('(max-width: 860px)');
    var isOpen = false;

    function setMenu(open, refocus){
      if (open === isOpen) return;
      isOpen = open;
      sidebar.classList.toggle('open', open);
      body.classList.toggle('menu-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? 'Close menu' : 'Menu');
      lock(open);
      inert('.content, .skip-link', open);
      if (!open && refocus) toggle.focus();
    }
    toggle.addEventListener('click', function(){ setMenu(!isOpen); });
    scrim && scrim.addEventListener('click', function(){ setMenu(false); });
    doc.addEventListener('keydown', function(e){ if (e.key === 'Escape' && isOpen) setMenu(false, true); });
    mq.addEventListener && mq.addEventListener('change', function(e){ if (!e.matches) setMenu(false); });

    // swipe left on the drawer closes it
    var sx = 0, sy = 0;
    sidebar.addEventListener('touchstart', function(e){ sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, {passive:true});
    sidebar.addEventListener('touchend', function(e){
      var dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
      if (dx < -60 && Math.abs(dx) > Math.abs(dy)) setMenu(false);
    }, {passive:true});
  })();

  /* ---------------- header: slides away on scroll down, back on any scroll up ---------------- */
  (function(){
    var bar = $('.mobile-topbar');
    if (!bar) return;
    var last = window.pageYOffset, ticking = false;
    window.addEventListener('scroll', function(){
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function(){
        var y = Math.max(0, window.pageYOffset), d = y - last;
        if (Math.abs(d) > 6) {
          bar.classList.toggle('is-hidden', d > 0 && y > 80 && !body.classList.contains('menu-open'));
          last = y;
        }
        if (y <= 0) bar.classList.remove('is-hidden');
        ticking = false;
      });
    }, {passive:true});
  })();

  /* ---------------- cookie notice: appears once the first photos have loaded ---------------- */
  (function(){
    var KEY = 'sn-cookie-notice-dismissed';
    var banner = $('#cookie-banner'), acceptBtn = $('#cookie-accept');
    if (!banner || !acceptBtn) return;
    var dismissed = false;
    try { dismissed = localStorage.getItem(KEY) === '1'; } catch (e) {}
    // Reserve the banner's height so it never covers the sidebar footer or page bottom.
    function reserve(){ root.style.setProperty('--banner-h', banner.hidden ? '0px' : banner.offsetHeight + 'px'); }
    function show(){
      if (dismissed) return;
      banner.hidden = false;
      reserve();
      requestAnimationFrame(function(){ requestAnimationFrame(function(){ banner.classList.add('show'); }); });
    }
    if (doc.readyState === 'complete') setTimeout(show, 600);
    else window.addEventListener('load', function(){ setTimeout(show, 600); });
    window.addEventListener('resize', reserve);
    acceptBtn.addEventListener('click', function(){
      dismissed = true;
      banner.classList.remove('show');
      setTimeout(function(){ banner.hidden = true; reserve(); }, reduce.matches ? 150 : 320);
      try { localStorage.setItem(KEY, '1'); } catch (e) {}
    });
  })();

  /* ---------------- photos: placeholder dissolves into the sharp photo; tiles enter on first sight ---------------- */
  (function(){
    function arrive(img){
      img.classList.add('loaded');
      var host = img.closest('.tile, .thumb-grid button');
      if (host) host.classList.add('ready');
    }
    function settle(img){
      function go(){ (img.decode ? img.decode() : Promise.resolve()).then(function(){ arrive(img); }, function(){ arrive(img); }); }
      if (img.complete && img.naturalWidth) go();
      else {
        img.addEventListener('load', go, {once:true});
        img.addEventListener('error', function(){ arrive(img); }, {once:true});
      }
    }
    $$('img.pi').forEach(settle);

    var tiles = $$('.tile, .thumb-grid button');
    if (!('IntersectionObserver' in window)) return;
    tiles.forEach(function(t){ t.classList.add('reveal'); });
    var io = new IntersectionObserver(function(entries){
      entries.filter(function(e){ return e.isIntersecting; })
        .sort(function(a, b){ return a.target.compareDocumentPosition(b.target) & 4 ? -1 : 1; })
        .forEach(function(en, i){
          var el = en.target;
          io.unobserve(el);
          el.style.setProperty('--d', Math.min(i, 5) * 60 + 'ms');   // 60ms stagger across the row
          el.classList.add('in');
          var cleaned = false;
          function clean(){
            if (cleaned) return;
            cleaned = true;
            el.classList.remove('reveal', 'in');
            el.style.removeProperty('--d');
          }
          el.addEventListener('transitionend', function(ev){ if (ev.target === el && ev.propertyName === 'opacity') clean(); });
          setTimeout(clean, 450 + Math.min(i, 5) * 60 + 200);
        });
    }, {threshold:0.1});
    tiles.forEach(function(t){ io.observe(t); });
  })();

  /* ---------------- photo viewer ----------------
     Three panels (previous, current, next) sit side by side in a track. One finger drags the track 1:1,
     swipe-down drags the photo away, two fingers zoom, double-tap zooms to the tap. The neighbours are real
     <img>s, so they are already loading when you swipe. Every photo has a URL (?p=N) and the viewer is a
     history entry, so Back closes the viewer instead of leaving the album. */
  (function(){
    var lb = $('.lightbox');
    if (!lb) return;
    // [data-full] excludes the exhibition title buttons, which share the index but carry no image.
    var triggers = $$('[data-lightbox-index][data-full]');
    var N = triggers.length;
    if (!N) return;

    var bg = $('.lightbox-bg', lb), stage = $('.lightbox-stage', lb), track = $('.lightbox-track', lb);
    var counter = $('.lightbox-counter', lb), caption = $('.lightbox-caption', lb), strip = $('.filmstrip', lb);
    var closeBtn = $('.lightbox-close', lb), prevBtn = $('.lightbox-arrow.prev', lb), nextBtn = $('.lightbox-arrow.next', lb);

    var cur = 0, isOpen = false, closing = false, animating = false, stripBuilt = false, lastFocus = null;
    var zoom = {s:1, x:0, y:0};

    function wrap(i){ return ((i % N) + N) % N; }
    function clamp(v, a, b){ return Math.max(a, Math.min(b, v)); }

    /* ---- slides ---- */
    var slides = [0, 1, 2].map(function(){
      var el = doc.createElement('div'), pan = doc.createElement('div');
      el.className = 'lightbox-slide';
      pan.className = 'lightbox-pan';
      el.appendChild(pan);
      track.appendChild(el);
      return {el:el, pan:pan, idx:-1};
    });
    function place(){
      slides.forEach(function(s, k){ s.el.style.transform = 'translate3d(' + ((k - 1) * 100) + '%,0,0)'; });
    }
    place();

    function addSource(pic, type, srcset){
      var s = doc.createElement('source');
      s.type = type; s.srcset = srcset; s.sizes = '100vw';
      pic.appendChild(s);
    }
    // placeholder = an already-cached smaller file (the tapped tile's photo) shown while the big one arrives
    function fill(slide, i, placeholder){
      i = wrap(i);
      if (slide.idx === i) return;
      slide.idx = i;
      var d = triggers[i].dataset, pan = slide.pan;
      pan.textContent = '';
      var ph = doc.createElement('img');
      ph.alt = ''; ph.setAttribute('aria-hidden', 'true');
      ph.src = placeholder || d.thumb || d.full;
      pan.appendChild(ph);
      var pic = doc.createElement('picture');
      if (d.avif) addSource(pic, 'image/avif', d.avif);
      if (d.webp) addSource(pic, 'image/webp', d.webp);
      var img = doc.createElement('img');
      img.className = 'lb-main';
      img.alt = d.caption || '';
      img.decoding = 'async';
      img.draggable = false;
      if (d.w) { img.width = +d.w; img.height = +d.h; }
      function arrive(){ img.classList.add('loaded'); }
      function ready(){ (img.decode ? img.decode() : Promise.resolve()).then(arrive, arrive); }
      img.addEventListener('load', ready, {once:true});
      img.addEventListener('error', arrive, {once:true});
      img.src = d.full;
      pic.appendChild(img);
      pan.appendChild(pic);
      if (img.complete && img.naturalWidth) ready();
    }

    function ui(){
      var d = triggers[cur].dataset;
      counter.textContent = (cur + 1) + ' / ' + N;
      caption.textContent = d.caption || '';
      if (stripBuilt) {
        Array.prototype.forEach.call(strip.children, function(b, i){
          var on = i === cur;
          b.classList.toggle('active', on);
          if (on) b.setAttribute('aria-current', 'true'); else b.removeAttribute('aria-current');
        });
        var a = strip.children[cur];
        if (a && strip.clientWidth) {
          var left = a.offsetLeft - (strip.clientWidth - a.offsetWidth) / 2;
          if (strip.scrollTo) strip.scrollTo({left:left, behavior: reduce.matches || !isOpen ? 'auto' : 'smooth'}); else strip.scrollLeft = left;
        }
      }
    }
    function buildStrip(){
      if (stripBuilt || getComputedStyle(strip).display === 'none') return;
      stripBuilt = true;
      triggers.forEach(function(t, i){
        var b = doc.createElement('button'), img = doc.createElement('img');
        b.type = 'button';
        b.setAttribute('aria-label', 'Photo ' + (i + 1) + ' of ' + N);
        img.src = t.dataset.thumb || t.dataset.full;
        img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
        b.appendChild(img);
        b.addEventListener('click', function(){ if (i !== cur) show(i); });
        strip.appendChild(b);
      });
    }

    function show(i, opts){
      opts = opts || {};
      cur = wrap(i);
      fill(slides[1], cur, opts.placeholder);
      fill(slides[0], cur - 1);
      fill(slides[2], cur + 1);
      resetZoom(true);
      ui();
      if (!opts.noUrl) syncUrl();
    }

    /* ---- URL: ?p=N is the photo, the viewer is one history entry ---- */
    function readParam(){
      var m = /[?&]p=(\d+)/.exec(location.search);
      var n = m ? +m[1] : 0;
      return n >= 1 && n <= N ? n - 1 : null;
    }
    function urlFor(i){ return location.pathname + '?p=' + (i + 1); }
    function syncUrl(){
      if (!isOpen) return;
      try { history.replaceState(history.state, '', urlFor(cur)); } catch (e) {}
    }

    /* ---- geometry ---- */
    // Where the photo itself sits (object-fit: contain inside the panel), in viewport pixels.
    function photoRect(slide){
      var pan = slide.pan, saved = pan.style.transform;
      pan.style.transform = 'none';
      var r = pan.getBoundingClientRect();
      pan.style.transform = saved;
      var d = triggers[slide.idx].dataset, main = $('.lb-main', pan), ph = $('img', pan);
      var nw = +d.w || (main && main.naturalWidth) || (ph && ph.naturalWidth);
      var nh = +d.h || (main && main.naturalHeight) || (ph && ph.naturalHeight);
      if (!nw || !nh) return r;
      var k = Math.min(r.width / nw, r.height / nh), w = nw * k, h = nh * k;
      return {left:r.left + (r.width - w) / 2, top:r.top + (r.height - h) / 2, width:w, height:h};
    }
    function visibleRect(el){
      if (!el || !el.getBoundingClientRect) return null;
      var r = el.getBoundingClientRect();
      if (!r.width || !r.height || r.bottom < 0 || r.top > window.innerHeight) return null;
      return r;
    }
    // transform that makes the photo sit exactly on a tile (uniform scale: no distortion)
    function flipFrom(tile, photo){
      var s = Math.min(tile.width / photo.width, tile.height / photo.height);
      var dx = (tile.left + tile.width / 2) - (photo.left + photo.width / 2);
      var dy = (tile.top + tile.height / 2) - (photo.top + photo.height / 2);
      return 'translate3d(' + dx + 'px,' + dy + 'px,0) scale(' + s + ')';
    }

    /* ---- open / close ---- */
    function openViewer(i, trigger, how){
      if (closing) return;
      if (isOpen) { show(i); return; }
      isOpen = true;
      lastFocus = doc.activeElement;
      lb.classList.remove('chrome-off', 'dragging');
      lb.classList.add('open');
      lock(true);
      inert('.layout, .mobile-topbar, .cookie-banner, .skip-link', true);
      place();
      var tileImg = trigger && trigger.querySelector && trigger.querySelector('img');
      show(i, {noUrl:true, placeholder: tileImg && tileImg.currentSrc});
      buildStrip();
      ui();
      try {
        if (how === 'click') history.pushState({lb:1}, '', urlFor(cur));
        else if (how === 'load') history.replaceState({lb:1, direct:1}, '', urlFor(cur));
      } catch (e) {}
      closeBtn.focus({preventScroll:true});
      animateIn(trigger);
    }

    function animateIn(trigger){
      var pan = slides[1].pan;
      if (reduce.matches) { lb.animate([{opacity:0}, {opacity:1}], {duration:150, easing:'linear'}); return; }
      bg.animate([{opacity:0}, {opacity:1}], {duration:420, easing:EASE});
      $$('.lb-ui', lb).forEach(function(el){ el.animate([{opacity:0}, {opacity:1}], {duration:300, delay:180, easing:EASE, fill:'backwards'}); });
      var tile = visibleRect(trigger);
      if (tile) pan.animate([{transform:flipFrom(tile, photoRect(slides[1]))}, {transform:'none'}], {duration:420, easing:EASE});
      else pan.animate([{opacity:0, transform:'scale(.97)'}, {opacity:1, transform:'none'}], {duration:360, easing:EASE});
    }

    // Close = go back one history entry (popstate then calls finishClose). If we have no entry of our own
    // (page opened straight on ?p=N), just drop the query and close.
    function requestClose(dragDy){
      if (!isOpen || closing) return;
      var st = history.state;
      lb.dragDy = dragDy || 0;
      if (st && st.lb && !st.direct) {
        history.back();
        setTimeout(function(){ if (isOpen && !closing) finishClose(); }, 500);  // popstate never came
      } else {
        if (st && st.direct) { try { history.replaceState({}, '', location.pathname); } catch (e) {} }
        finishClose();
      }
    }

    function finishClose(){
      if (!isOpen || closing) return;
      closing = true;
      var pan = slides[1].pan, dy = lb.dragDy || 0;
      function done(){
        [bg, pan].concat($$('.lb-ui', lb)).forEach(function(el){ el.getAnimations().forEach(function(a){ a.cancel(); }); });
        lb.getAnimations().forEach(function(a){ a.cancel(); });
        lb.classList.remove('open', 'dragging', 'chrome-off');
        lb.style.removeProperty('--c');
        bg.style.opacity = '';
        pan.style.transform = '';
        zoom = {s:1, x:0, y:0};
        isOpen = false; closing = false;
        lock(false);
        inert('.layout, .mobile-topbar, .cookie-banner, .skip-link', false);
        if (lastFocus && lastFocus.focus) lastFocus.focus({preventScroll:true});
      }
      if (reduce.matches) {
        lb.animate([{opacity:1}, {opacity:0}], {duration:150, easing:'linear', fill:'forwards'}).onfinish = done;
        return;
      }
      var from = pan.style.transform || 'none';
      var tile = zoom.s === 1 ? visibleRect(triggers[cur]) : null;
      var dur = dy ? 320 : 380, ms = dur + 80;
      bg.animate([{opacity: bg.style.opacity === '' ? 1 : +bg.style.opacity}, {opacity:0}], {duration:dur, easing:EASE, fill:'forwards'});
      $$('.lb-ui', lb).forEach(function(el){ el.animate([{opacity:+getComputedStyle(el).opacity}, {opacity:0}], {duration:160, easing:EASE, fill:'forwards'}); });
      var a = tile
        ? pan.animate([{transform:from}, {transform:flipFrom(tile, photoRect(slides[1]))}], {duration:dur, easing:EASE, fill:'forwards'})
        : pan.animate([{transform:from, opacity:1}, {transform:'translate3d(0,' + (dy >= 0 ? 1 : -1) * Math.round(window.innerHeight * .2) + 'px,0) scale(.92)', opacity:0}], {duration:dur, easing:EASE, fill:'forwards'});
      a.onfinish = done;
      setTimeout(function(){ if (closing) done(); }, ms + 200);
    }

    window.addEventListener('popstate', function(){
      var p = readParam();
      if (p !== null) { if (isOpen) show(p); else openViewer(p, null, 'pop'); }
      else if (isOpen) finishClose();
    });

    /* ---- moving between photos ---- */
    function rotate(dir){
      if (dir > 0) slides.push(slides.shift()); else slides.unshift(slides.pop());
      cur = wrap(cur + dir);
      place();
      fill(slides[0], cur - 1);
      fill(slides[2], cur + 1);
      resetZoom(true);
      ui();
      syncUrl();
    }
    // dir: +1 next, -1 previous, 0 settle back where it was
    function slideTo(dir){
      if (animating) return;
      if (dir && N < 2) dir = 0;
      var W = stage.clientWidth, finished = false;
      animating = true;
      function fin(){
        if (finished) return;
        finished = true;
        track.style.transition = 'none';
        track.style.transform = '';
        if (dir) rotate(dir);
        animating = false;
      }
      if (reduce.matches && dir) {   // no travel: swap, then fade the new photo in
        fin();
        track.animate([{opacity:0}, {opacity:1}], {duration:150, easing:'linear'});
        return;
      }
      track.style.transition = 'transform 350ms ' + EASE;
      track.style.transform = 'translate3d(' + (-dir * W) + 'px,0,0)';
      track.addEventListener('transitionend', function h(ev){
        if (ev.target !== track) return;
        track.removeEventListener('transitionend', h);
        fin();
      });
      setTimeout(fin, 420);
    }

    /* ---- zoom ---- */
    function applyZoom(animated){
      var pan = slides[1].pan;
      if (animated && !reduce.matches) {
        pan.style.transition = 'transform 300ms ' + EASE;
        setTimeout(function(){ pan.style.transition = ''; }, 320);
      }
      pan.style.transform = zoom.s === 1 && !zoom.x && !zoom.y ? '' : 'translate3d(' + zoom.x + 'px,' + zoom.y + 'px,0) scale(' + zoom.s + ')';
    }
    function resetZoom(instant){
      zoom = {s:1, x:0, y:0};
      slides.forEach(function(s){ s.pan.style.transition = ''; s.pan.style.transform = ''; });
      if (!instant) applyZoom(true);
    }
    function clampPan(){
      var r = photoRect(slides[1]), sr = stage.getBoundingClientRect();
      var mx = Math.max(0, (r.width * zoom.s - sr.width) / 2), my = Math.max(0, (r.height * zoom.s - sr.height) / 2);
      zoom.x = clamp(zoom.x, -mx, mx);
      zoom.y = clamp(zoom.y, -my, my);
    }
    function stageCenter(){ var r = stage.getBoundingClientRect(); return {x:r.left + r.width / 2, y:r.top + r.height / 2}; }
    function toggleZoom(x, y){
      if (zoom.s > 1) { resetZoom(); return; }
      var c = stageCenter(), s = 2.5;
      zoom.s = s;
      zoom.x = (x - c.x) * (1 - s);
      zoom.y = (y - c.y) * (1 - s);
      clampPan();
      applyZoom(true);
    }

    /* ---- gestures ---- */
    var ptrs = {}, g = null, pinch = null, tapTimer = 0, lastTap = {t:0, x:0, y:0};
    function pts(){ return Object.keys(ptrs).map(function(k){ return ptrs[k]; }); }
    function dist(a, b){ return Math.hypot(a.x - b.x, a.y - b.y); }

    stage.addEventListener('pointerdown', function(e){
      if (!isOpen || closing || animating) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      try { stage.setPointerCapture(e.pointerId); } catch (err) {}
      ptrs[e.pointerId] = {x:e.clientX, y:e.clientY};
      var n = Object.keys(ptrs).length;
      if (n === 2) {
        var p = pts();
        pinch = {d0:dist(p[0], p[1]) || 1, s0:zoom.s, tx0:zoom.x, ty0:zoom.y, m0:{x:(p[0].x + p[1].x) / 2, y:(p[0].y + p[1].y) / 2}};
        track.style.transform = '';
        g = {mode:'pinch', moved:true};
      } else if (n === 1) {
        g = {mode:null, x0:e.clientX, y0:e.clientY, lx:e.clientX, lt:e.timeStamp, vx:0, tx0:zoom.x, ty0:zoom.y, moved:false};
      }
    });

    stage.addEventListener('pointermove', function(e){
      var p = ptrs[e.pointerId];
      if (!p) return;
      p.x = e.clientX; p.y = e.clientY;
      if (!g) return;
      if (g.mode === 'pinch') {
        var q = pts();
        if (q.length < 2) return;
        var s = clamp(pinch.s0 * dist(q[0], q[1]) / pinch.d0, 1, 5), c = stageCenter();
        var m = {x:(q[0].x + q[1].x) / 2, y:(q[0].y + q[1].y) / 2};
        // keep the image point that was under the fingers' starting midpoint under their current midpoint
        zoom.s = s;
        zoom.x = (m.x - c.x) - (pinch.m0.x - c.x - pinch.tx0) * (s / pinch.s0);
        zoom.y = (m.y - c.y) - (pinch.m0.y - c.y - pinch.ty0) * (s / pinch.s0);
        clampPan();
        applyZoom();
        return;
      }
      var dx = e.clientX - g.x0, dy = e.clientY - g.y0;
      if (zoom.s > 1) {   // zoomed in: one finger pans the photo
        if (Math.hypot(dx, dy) > 8) g.moved = true;
        zoom.x = g.tx0 + dx; zoom.y = g.ty0 + dy;
        clampPan();
        applyZoom();
        return;
      }
      if (!g.mode) {
        if (Math.hypot(dx, dy) < 8) return;
        g.mode = Math.abs(dx) > Math.abs(dy) ? 'h' : 'v';
        g.moved = true;
        lb.classList.add('dragging');
        track.style.transition = 'none';
      }
      if (g.mode === 'h') {
        track.style.transform = 'translate3d(' + dx + 'px,0,0)';
        var dt = e.timeStamp - g.lt;
        if (dt > 0) { g.vx = 0.6 * ((e.clientX - g.lx) / dt) + 0.4 * g.vx; g.lx = e.clientX; g.lt = e.timeStamp; }
      } else {            // swipe away: the photo follows the finger, the black and the UI fade
        var a = Math.abs(dy);
        slides[1].pan.style.transform = 'translate3d(0,' + dy + 'px,0) scale(' + (1 - Math.min(a / 1600, .1)) + ')';
        bg.style.opacity = 1 - Math.min(a / 400, .7);
        if (!lb.classList.contains('chrome-off')) lb.style.setProperty('--c', 1 - Math.min(a / 120, 1));
      }
    });

    function endPointer(e){
      if (!ptrs[e.pointerId]) return;
      delete ptrs[e.pointerId];
      var left = Object.keys(ptrs).length;
      if (!g) return;
      if (g.mode === 'pinch') {
        if (left > 1) return;
        pinch = null;
        if (zoom.s < 1.05) resetZoom();
        var r = pts()[0];
        g = r ? {mode:null, x0:r.x, y0:r.y, lx:r.x, lt:e.timeStamp, vx:0, tx0:zoom.x, ty0:zoom.y, moved:true} : null;
        return;
      }
      if (left) return;
      var mode = g.mode, dx = e.clientX - g.x0, dy = e.clientY - g.y0, vx = g.vx, moved = g.moved;
      g = null;
      lb.classList.remove('dragging');
      if (mode === 'h') {
        var commit = Math.abs(dx) > stage.clientWidth * 0.25 || (Math.abs(vx) > 0.5 && Math.abs(dx) > 20);   // 25% of the width, or a flick
        slideTo(commit ? (dx < 0 ? 1 : -1) : 0);
      } else if (mode === 'v') {
        if (Math.abs(dy) > 120) requestClose(dy);
        else {   // not far enough: settle back
          var pan = slides[1].pan;
          pan.style.transition = 'transform 350ms ' + EASE;
          pan.style.transform = '';
          bg.animate([{opacity:+bg.style.opacity || 1}, {opacity:1}], {duration:350, easing:EASE});
          bg.style.opacity = '';
          lb.style.removeProperty('--c');
          setTimeout(function(){ pan.style.transition = ''; }, 370);
        }
      } else if (!moved && e.type === 'pointerup') {
        tap(e);
      }
    }
    stage.addEventListener('pointerup', endPointer);
    stage.addEventListener('pointercancel', endPointer);

    function onPhoto(x, y){
      var r = photoRect(slides[1]);
      return x >= r.left && x <= r.left + r.width && y >= r.top && y <= r.top + r.height;
    }
    function tap(e){
      var now = e.timeStamp, x = e.clientX, y = e.clientY;
      var dbl = now - lastTap.t < 300 && Math.hypot(x - lastTap.x, y - lastTap.y) < 40;
      clearTimeout(tapTimer);
      if (dbl) { lastTap.t = 0; toggleZoom(x, y); return; }
      lastTap = {t:now, x:x, y:y};
      var touch = e.pointerType !== 'mouse';
      tapTimer = setTimeout(function(){
        if (touch) lb.classList.toggle('chrome-off');                // tap = hide or show caption, strip and ×
        else if (!onPhoto(x, y) && zoom.s === 1) requestClose();     // click on the black = close
      }, touch ? 260 : 0);
    }

    /* ---- wiring ---- */
    triggers.forEach(function(t, i){
      t.addEventListener('click', function(e){ e.preventDefault(); openViewer(i, t, 'click'); });
    });
    closeBtn.addEventListener('click', function(){ requestClose(); });
    prevBtn.addEventListener('click', function(){ slideTo(-1); });
    nextBtn.addEventListener('click', function(){ slideTo(1); });
    doc.addEventListener('keydown', function(e){
      if (!isOpen) return;
      if (e.key === 'Escape') requestClose();
      else if (e.key === 'ArrowLeft') slideTo(-1);
      else if (e.key === 'ArrowRight') slideTo(1);
    });
    window.addEventListener('resize', function(){ if (isOpen) { resetZoom(true); ui(); } });

    // a link to a photo (?p=N) opens the viewer on it
    var first = readParam();
    if (first !== null) openViewer(first, null, 'load');
  })();

  /* ---------------- copy email ---------------- */
  (function(){
    $$('.copy-email').forEach(function(btn){
      var label = btn.textContent;
      btn.addEventListener('click', function(){
        var text = btn.getAttribute('data-copy');
        function legacy(){
          var ta = doc.createElement('textarea');
          ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
          body.appendChild(ta); ta.select();
          try { doc.execCommand('copy'); } catch (e) {}
          body.removeChild(ta);
        }
        var p = navigator.clipboard && navigator.clipboard.writeText ? navigator.clipboard.writeText(text) : Promise.reject();
        p.catch(legacy).then(function(){
          btn.textContent = 'Copied';
          setTimeout(function(){ btn.textContent = label; }, 1800);
        });
      });
    });
  })();

  /* ---------------- recognition: article modal ---------------- */
  (function(){
    var modal = $('#media-modal');
    if (!modal) return;

    var closeBtn = $('.media-modal-close', modal);
    var title = $('#media-modal-title', modal);
    var body_ = $('#media-modal-body', modal);
    var link = $('#media-modal-link', modal);
    var triggers = $$('[data-media-id]');

    function open(trigger) {
      title.textContent = trigger.querySelector('b').textContent;
      var mediaLink = trigger.getAttribute('data-media-link');
      body_.textContent = 'Article content loading...'; // Placeholder
      modal.removeAttribute('hidden');
      modal.classList.add('open');
      lock(true);
      closeBtn.focus();

      // Handle empty link: hide the anchor if no link
      if (mediaLink && mediaLink.match(/^https?:\/\//)) {
        link.href = mediaLink;
        link.hidden = false;
      } else {
        link.hidden = true;
      }
    }

    function close() {
      if (!modal.classList.contains('open')) return;
      modal.classList.remove('open');
      modal.setAttribute('hidden', '');
      lock(false);
    }

    // Only entries with a link are rendered as buttons (see build_site.py), so every trigger does something.
    triggers.forEach(function(t) { t.addEventListener('click', function() { open(t); }); });

    closeBtn && closeBtn.addEventListener('click', close);
    modal.addEventListener('click', function(e) { if (e.target === modal) close(); });
    doc.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') close();
    });
  })();

  // Exhibition titles open the viewer on that show's first photo. The index lives on the
  // button (position in the exhibitions list, not among the buttons), so read it, don't count.
  $$('.exh-title-btn').forEach(function(btn){
    btn.addEventListener('click', function(e){
      e.preventDefault();
      var i = btn.getAttribute('data-lightbox-index');
      var first = $('[data-lightbox-index="' + i + '"][data-full]');
      if (first) first.click();
    });
  });
})();
