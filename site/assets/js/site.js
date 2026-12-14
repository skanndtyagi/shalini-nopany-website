(function(){
  var toggle = document.querySelector('.menu-toggle');
  var sidebar = document.querySelector('.sidebar');
  if (toggle && sidebar) {
    toggle.addEventListener('click', function(){
      var open = sidebar.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function(e){
      if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== toggle) {
        sidebar.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }
})();

(function(){
  var KEY = 'sn-cookie-notice-dismissed';
  var banner = document.getElementById('cookie-banner');
  var acceptBtn = document.getElementById('cookie-accept');
  if (!banner || !acceptBtn) return;
  var dismissed = false;
  try { dismissed = localStorage.getItem(KEY) === '1'; } catch (e) {}
  var root = document.documentElement;
  // Reserve the banner's height so it never covers the sidebar footer or page bottom.
  function reserve(){ root.style.setProperty('--banner-h', banner.hidden ? '0px' : banner.offsetHeight + 'px'); }
  if (!dismissed) banner.hidden = false;
  reserve();
  window.addEventListener('resize', reserve); window.addEventListener('load', reserve);
  acceptBtn.addEventListener('click', function(){
    banner.hidden = true; reserve();
    try { localStorage.setItem(KEY, '1'); } catch (e) {}
  });
})();

(function(){
  var lightbox = document.querySelector('.lightbox');
  if (!lightbox) return;

  var stageImg = lightbox.querySelector('.lightbox-stage img');
  var caption = lightbox.querySelector('.lightbox-caption');
  var filmstrip = lightbox.querySelector('.filmstrip');
  var closeBtn = lightbox.querySelector('.lightbox-close');
  var prevBtn = lightbox.querySelector('.lightbox-arrow.prev');
  var nextBtn = lightbox.querySelector('.lightbox-arrow.next');
  // [data-full] excludes the exhibition title buttons, which share the index but carry no image.
  var triggers = Array.prototype.slice.call(document.querySelectorAll('[data-lightbox-index][data-full]'));
  var current = 0;

  function buildFilmstrip(){
    while (filmstrip.firstChild) filmstrip.removeChild(filmstrip.firstChild);
    triggers.forEach(function(t, i){
      var b = document.createElement('button');
      b.type = 'button';
      var img = document.createElement('img');
      img.src = t.getAttribute('data-thumb') || t.getAttribute('data-full');
      img.alt = '';
      b.appendChild(img);
      b.addEventListener('click', function(){ show(i); });
      filmstrip.appendChild(b);
    });
  }

  function show(i){
    current = (i + triggers.length) % triggers.length;
    var t = triggers[current];
    stageImg.src = t.getAttribute('data-full');
    stageImg.alt = t.getAttribute('data-caption') || '';
    caption.textContent = t.getAttribute('data-caption') || '';
    Array.prototype.forEach.call(filmstrip.children, function(b, i){
      b.classList.toggle('active', i === current);
    });
    var active = filmstrip.children[current];
    if (active && active.scrollIntoView) active.scrollIntoView({inline:'center', block:'nearest'});
  }

  function open(i){
    lightbox.classList.add('open');
    document.body.style.overflow = 'hidden';
    show(i);
  }

  function close(){
    lightbox.classList.remove('open');
    document.body.style.overflow = '';
  }

  if (triggers.length) buildFilmstrip();

  triggers.forEach(function(t, i){
    t.addEventListener('click', function(e){
      e.preventDefault();
      open(i);
    });
  });

  closeBtn && closeBtn.addEventListener('click', close);
  prevBtn && prevBtn.addEventListener('click', function(){ show(current - 1); });
  nextBtn && nextBtn.addEventListener('click', function(){ show(current + 1); });

  lightbox.addEventListener('click', function(e){
    if (e.target === lightbox) close();
  });

  document.addEventListener('keydown', function(e){
    if (!lightbox.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowLeft') show(current - 1);
    if (e.key === 'ArrowRight') show(current + 1);
  });
})();

(function(){
  var modal = document.getElementById('media-modal');
  if (!modal) return;

  var closeBtn = modal.querySelector('.media-modal-close');
  var title = modal.querySelector('#media-modal-title');
  var body = modal.querySelector('#media-modal-body');
  var link = modal.querySelector('#media-modal-link');
  var triggers = Array.prototype.slice.call(document.querySelectorAll('[data-media-id]'));

  function open(trigger) {
    title.textContent = trigger.querySelector('b').textContent;
    var mediaLink = trigger.getAttribute('data-media-link');
    body.textContent = 'Article content loading...'; // Placeholder
    modal.removeAttribute('hidden');
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
    closeBtn.focus();

    // Handle empty link: hide the anchor if no link
    if (mediaLink) {
      if (mediaLink.match(/^https?:\/\//)) {
        link.href = mediaLink;
        link.hidden = false;
      } else {
        link.hidden = true;
      }
    } else {
      link.hidden = true;
    }
  }

  function close() {
    modal.classList.remove('open');
    modal.setAttribute('hidden', '');
    document.body.style.overflow = '';
  }

  triggers.forEach(function(t) {
    var mediaLink = t.getAttribute('data-media-link');
    // Only attach click handler if link is non-empty
    if (mediaLink) {
      t.addEventListener('click', function() { open(t); });
    }
  });

  closeBtn && closeBtn.addEventListener('click', close);

  modal.addEventListener('click', function(e) {
    if (e.target === modal) close();
  });

  document.addEventListener('keydown', function(e) {
    if (!modal.classList.contains('open')) return;
    if (e.key === 'Escape') close();
  });
})();

// Exhibition titles open the lightbox on that show's first photo. The index lives on the
// button (position in the exhibitions list, not among the buttons), so read it, don't count.
(function(){
  Array.prototype.forEach.call(document.querySelectorAll('.exh-title-btn'), function(btn){
    btn.addEventListener('click', function(e){
      e.preventDefault();
      var i = btn.getAttribute('data-lightbox-index');
      var first = document.querySelector('[data-lightbox-index="' + i + '"][data-full]');
      if (first) first.click();
    });
  });
})();
