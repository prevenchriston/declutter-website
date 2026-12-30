/* Declutter Junk Removal — interactions & motion.
   Everything works without this file; it layers on polish. */
(() => {
  'use strict';

  const doc = document;
  const root = doc.documentElement;
  const $ = (s, c = doc) => c.querySelector(s);
  const $$ = (s, c = doc) => Array.from(c.querySelectorAll(s));
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Header: scrolled state, hide on scroll down ---------- */
  const header = $('.site-header');
  const bar = $('.action-bar');
  let lastY = scrollY;
  let ticking = false;
  const onScroll = () => {
    const y = scrollY;
    header.classList.toggle('is-scrolled', y > 12);
    if (!doc.body.classList.contains('menu-open') && Math.abs(y - lastY) > 4) {
      header.classList.toggle('is-hidden', y > lastY && y > 520);
    }
    if (bar) bar.classList.toggle('is-visible', y > 360);
    lastY = y;
    ticking = false;
  };
  addEventListener('scroll', () => {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  header.addEventListener('focusin', () => header.classList.remove('is-hidden'));
  onScroll();

  /* ---------- Mobile menu ---------- */
  const menuBtn = $('.menu-btn');
  const menu = $('#mobile-menu');
  if (menuBtn && menu) {
    const setMenu = (open) => {
      menu.classList.toggle('is-open', open);
      menuBtn.setAttribute('aria-expanded', String(open));
      menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
      doc.body.classList.toggle('menu-open', open);
      menu.inert = !open;
      if (open) header.classList.remove('is-hidden');
    };
    menuBtn.addEventListener('click', () => setMenu(menuBtn.getAttribute('aria-expanded') !== 'true'));
    addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && menu.classList.contains('is-open')) { setMenu(false); menuBtn.focus(); }
    });
    $$('a', menu).forEach((a) => a.addEventListener('click', () => setMenu(false)));
    matchMedia('(min-width: 1080px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });
  }

  /* ---------- Before / after sliders ---------- */
  $$('.ba').forEach((ba) => {
    const media = $('.ba-media', ba);
    const range = $('.ba-range', ba);
    const set = (v) => {
      v = Math.max(0, Math.min(100, v));
      ba.style.setProperty('--pos', v + '%');
      range.value = Math.round(v);
    };
    ba._set = set;
    range.addEventListener('input', () => { ba.dataset.touched = '1'; set(+range.value); });

    const pct = (e) => {
      const r = media.getBoundingClientRect();
      return ((e.clientX - r.left) / r.width) * 100;
    };
    let state = null; // null | 'pending' | 'drag'
    let sx = 0, sy = 0;
    media.addEventListener('pointerdown', (e) => {
      ba.dataset.touched = '1';
      if (e.pointerType === 'mouse') {
        state = 'drag';
        media.setPointerCapture(e.pointerId);
        set(pct(e));
      } else {
        state = 'pending'; sx = e.clientX; sy = e.clientY;
      }
    });
    media.addEventListener('pointermove', (e) => {
      if (state === 'pending') {
        const dx = Math.abs(e.clientX - sx), dy = Math.abs(e.clientY - sy);
        if (dx > 6 && dx > dy) { state = 'drag'; media.setPointerCapture(e.pointerId); }
        else if (dy > 8) { state = null; }
      }
      if (state === 'drag') set(pct(e));
    });
    const end = (e) => {
      if (state === 'pending' && e.type === 'pointerup') set(pct(e)); // tap to jump
      state = null;
    };
    media.addEventListener('pointerup', end);
    media.addEventListener('pointercancel', end);
  });

  /* ---------- Background video (photo only for reduced motion or data saver) ---------- */
  const heroVideo = $('[data-hero-video]');
  if (heroVideo && !reduceMotion && !(navigator.connection && navigator.connection.saveData)) {
    const toggle = $('.video-toggle');
    let userPaused = false;
    heroVideo.muted = true;
    heroVideo.addEventListener('playing', () => { heroVideo.classList.add('is-playing'); toggle.hidden = false; });
    const play = () => heroVideo.play().catch(() => {});
    const load = () => {
      heroVideo.src = matchMedia('(min-width: 760px)').matches ? heroVideo.dataset.wide : heroVideo.dataset.tall;
      play();
    };
    if (doc.readyState === 'complete') load(); else addEventListener('load', load, { once: true });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([en]) => {
        if (!heroVideo.src || userPaused) return;
        en.isIntersecting ? play() : heroVideo.pause();
      }).observe(heroVideo);
    }
    toggle.addEventListener('click', () => {
      userPaused = !userPaused;
      userPaused ? heroVideo.pause() : play();
      toggle.classList.toggle('is-paused', userPaused);
      toggle.setAttribute('aria-label', userPaused ? 'Play background video' : 'Pause background video');
    });
  }

  /* ---------- FAQ: smooth open/close ---------- */
  $$('details.faq-item').forEach((d) => {
    const summary = $('summary', d);
    const body = $('.faq-a', d);
    let anim = null;
    summary.addEventListener('click', (e) => {
      if (reduceMotion || !body.animate) return;
      e.preventDefault();
      if (anim) anim.cancel();
      if (d.open) {
        anim = body.animate([{ height: body.offsetHeight + 'px', opacity: 1 }, { height: '0px', opacity: 0 }],
          { duration: 300, easing: 'cubic-bezier(.4,0,.2,1)' });
        anim.onfinish = () => { d.open = false; anim = null; };
      } else {
        d.open = true;
        anim = body.animate([{ height: '0px', opacity: 0 }, { height: body.offsetHeight + 'px', opacity: 1 }],
          { duration: 460, easing: 'cubic-bezier(.16,1,.3,1)' });
        anim.onfinish = () => { anim = null; };
      }
    });
  });

  /* ---------- Horizontal strips / carousels ---------- */
  $$('[data-scroller]').forEach((wrap) => {
    const track = $('[data-track]', wrap);
    const step = () => (track.firstElementChild ? track.firstElementChild.getBoundingClientRect().width + 16 : 300);
    $$('[data-dir]', wrap).forEach((b) => b.addEventListener('click', () => {
      track.scrollBy({ left: step() * +b.dataset.dir, behavior: reduceMotion ? 'auto' : 'smooth' });
    }));
  });

  /* ---------- Quote form ---------- */
  const form = $('#quote-form');
  if (form) initQuoteForm(form);

  function initQuoteForm(form) {
    const steps = $$('.qf-step', form);
    const count = $('.qf-count', form);
    const title = $('.qf-title', form);
    const progress = $('.qf-progress span', form);
    let i = 0;

    const show = (n, focus) => {
      i = n;
      steps.forEach((s, k) => s.classList.toggle('is-active', k === i));
      count.textContent = `Step ${i + 1} of ${steps.length}`;
      title.textContent = steps[i].dataset.title;
      progress.style.setProperty('--w', ((i + 1) / steps.length) * 100 + '%');
      if (focus) {
        const first = $('input:not([type=hidden]), select, textarea', steps[i]);
        const top = form.getBoundingClientRect().top + scrollY - 110;
        if (scrollY > top) scrollTo({ top, behavior: reduceMotion ? 'auto' : 'smooth' });
        if (first) first.focus({ preventScroll: true });
      }
    };

    const validate = (step) => {
      let ok = true;
      $$('.field', step).forEach((f) => f.classList.remove('has-error'));
      const invalid = $$('input, select, textarea', step).filter((el) => !el.checkValidity());
      invalid.forEach((el) => { const f = el.closest('.field'); if (f) f.classList.add('has-error'); });
      if (invalid.length) { ok = false; invalid[0].focus(); }
      return ok;
    };

    $$('[data-next]', form).forEach((b) => b.addEventListener('click', () => {
      if (validate(steps[i])) show(i + 1, true);
    }));
    $$('[data-prev]', form).forEach((b) => b.addEventListener('click', () => show(i - 1, true)));
    $$('input, select, textarea', form).forEach((el) => el.addEventListener('input', () => {
      const f = el.closest('.field');
      if (f && el.checkValidity()) f.classList.remove('has-error');
    }));

    // Pre-select a service from ?service=
    const pre = new URLSearchParams(location.search).get('service');
    if (pre) {
      const r = $(`input[name="service"][data-key="${CSS.escape(pre)}"]`, form);
      if (r) r.checked = true;
    }
    // Coming from the garage or hot tub page: start the details with that job
    const job = new URLSearchParams(location.search).get('job');
    const details = $('#details', form);
    if (job && details && !details.value) details.value = job.slice(0, 60) + ': ';

    // Photo slots: preview + shrink big photos so uploads stay fast
    $$('.drop input[type=file]', form).forEach((input) => {
      input.addEventListener('change', async () => {
        const slot = input.closest('.drop');
        const name = $('.drop-name', slot);
        let file = input.files && input.files[0];
        if (!file) { slot.classList.remove('has-file'); slot.style.removeProperty('--thumb'); return; }
        if (file.size > 1.2e6 && /image\/(jpeg|png|webp)/.test(file.type) && window.createImageBitmap && window.DataTransfer) {
          try {
            const small = await shrink(file);
            if (small && small.size < file.size) {
              const dt = new DataTransfer(); dt.items.add(small); input.files = dt.files; file = small;
            }
          } catch (_) { /* keep original */ }
        }
        slot.style.setProperty('--thumb', `url("${URL.createObjectURL(file)}")`);
        slot.classList.add('has-file');
        name.textContent = file.name;
      });
    });

    // Send to the Declutter OS app. One id per request, so a retry can't create a duplicate.
    const btn = $('[type=submit]', form);
    const btnText = btn.querySelector('span');
    const btnLabel = btnText.textContent;
    const failBox = $('.qf-fail', form);
    let submissionId = newId();
    let sending = false;

    const setSending = (on) => {
      sending = on;
      btn.disabled = on;
      btnText.textContent = on ? 'Sending…' : btnLabel;
    };

    const showFail = (message) => {
      const d = new FormData(form);
      const lines = ['Quote request', d.get('name'), d.get('service'), d.get('address'), d.get('timing'), d.get('details')].filter(Boolean);
      const sms = $('[data-fail-sms]', failBox);
      sms.href = sms.href.split(/[?&]/)[0] + '?&body=' + encodeURIComponent(lines.join('\n'));
      $('[data-fail-text]', failBox).textContent = message;
      failBox.hidden = false;
      failBox.focus();
    };

    const send = async (files) => {
      const data = new FormData(form);
      ['photo1', 'photo2', 'photo3'].forEach((n) => data.delete(n));
      files.forEach((f, k) => data.append('photo' + (k + 1), f, f.name));
      const picked = $$('input[type=file]', form).filter((el) => el.files[0]).length;
      data.append('photos_skipped', String(picked - files.length));
      data.append('submission_id', submissionId);
      const ctl = new AbortController();
      const timer = setTimeout(() => ctl.abort(), 45000);
      try {
        const r = await fetch(form.action, { method: 'POST', body: data, headers: { Accept: 'application/json' }, signal: ctl.signal });
        const body = await r.json().catch(() => ({}));
        return { ok: r.ok && body.ok === true, status: r.status, error: body.error };
      } catch (_) {
        return { ok: false, status: 0 };
      } finally {
        clearTimeout(timer);
      }
    };

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (sending) return;
      // Enter on an earlier step moves forward instead of sending a half-filled form
      if (!validate(steps[i])) return;
      if (i < steps.length - 1) { show(i + 1, true); return; }
      failBox.hidden = true;
      setSending(true);
      const photos = $$('input[type=file]', form).map((el) => el.files[0]).filter(Boolean);
      let res = await send(await fitPhotos(photos));
      // Connection trouble, server trouble or photos too big: try once more, without the photos
      if (!res.ok && (!res.status || res.status === 413 || res.status >= 500)) res = await send([]);
      if (res.ok) {
        submissionId = newId();
        location.href = '/thanks/';
        return;
      }
      setSending(false);
      showFail(res.status === 400 && res.error ? res.error : 'Your answers are still here. Try again, or reach us directly:');
    });
    // Coming back with the Back button: make the form usable again
    addEventListener('pageshow', (e) => { if (e.persisted) setSending(false); });

    show(0, false);
  }

  function newId() {
    if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
    return 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => Math.floor(Math.random() * 16).toString(16));
  }

  // The server accepts about 4 MB per request: shrink photos further if needed, then keep what fits
  async function fitPhotos(files) {
    const LIMIT = 3.9e6;
    const total = (list) => list.reduce((sum, f) => sum + f.size, 0);
    if (total(files) > LIMIT) {
      files = await Promise.all(files.map(async (f) => {
        try {
          const small = await shrink(f, 1400, 0.72);
          return small && small.size < f.size ? small : f;
        } catch (_) { return f; }
      }));
    }
    const kept = [];
    files.forEach((f) => { if (total(kept) + f.size <= LIMIT) kept.push(f); });
    return kept;
  }

  async function shrink(file, maxSide = 1800, quality = 0.82) {
    const bmp = await createImageBitmap(file);
    const scale = Math.min(1, maxSide / Math.max(bmp.width, bmp.height));
    const c = doc.createElement('canvas');
    c.width = Math.round(bmp.width * scale);
    c.height = Math.round(bmp.height * scale);
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
    const blob = await new Promise((r) => c.toBlob(r, 'image/jpeg', quality));
    return blob ? new File([blob], file.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' }) : null;
  }

  /* ======================================================================
     Motion (GSAP). Skipped entirely for reduced motion or if GSAP failed.
     ====================================================================== */
  const gsap = window.gsap;
  
  if (reduceMotion || !gsap || root.classList.contains('no-anim')) {
    root.classList.add('no-anim');
    return;
  }
  root.classList.add('anim-ready');

  // Generic reveals: anything on screen always shows, however fast someone scrolls or jumps
  const revealEls = $$('[data-reveal]');
  if ('IntersectionObserver' in window) {
    gsap.set(revealEls, { y: 14 });
    const io = new IntersectionObserver((entries) => {
      const els = entries.filter((en) => en.isIntersecting).map((en) => en.target);
      if (!els.length) return;
      els.forEach((el) => io.unobserve(el));
      gsap.to(els, { opacity: 1, y: 0, duration: 0.8, ease: 'power3.out' });
    }, { rootMargin: '0px 0px -6% 0px' });
    revealEls.forEach((el) => io.observe(el));
  } else {
    gsap.set(revealEls, { opacity: 1 });
  }

})();
