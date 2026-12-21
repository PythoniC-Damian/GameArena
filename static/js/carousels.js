/* Rotate hero and game-card artwork without downloading every image at once. */
(() => {
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  document.querySelectorAll('[data-carousel]').forEach(root => {
    const slides = Array.from(root.querySelectorAll('.ga-slide'));
    if (!slides.length) return;
    const dots = Array.from(root.querySelectorAll('[data-slide]'));
    let index = 0, timer, warmup, visible = false, hovering = false, startX;
    function load(slide) {
      const images = slide.matches('img') ? [slide] : Array.from(slide.querySelectorAll('img'));
      images.forEach(img => {
        if (img.dataset.src) {
          if (img.dataset.srcset) { img.srcset = img.dataset.srcset; delete img.dataset.srcset; }
          img.src = img.dataset.src; delete img.dataset.src;
        }
      });
    }
    function show(next) {
      index = (next + slides.length) % slides.length;
      load(slides[index]);
      slides.forEach((slide, i) => {
        slide.classList.toggle('is-active', i === index);
        if (slide.matches('img')) slide.setAttribute('aria-hidden', 'true');
      });
      const firstDot = Math.max(0, Math.min(index - Math.floor(dots.length / 2), slides.length - dots.length));
      dots.forEach((dot, i) => {
        const target = firstDot + i;
        dot.dataset.slide = target;
        dot.setAttribute('aria-label', `Show image ${target + 1}`);
        dot.setAttribute('aria-current', String(target === index));
      });
      const title = root.querySelector('[data-carousel-title]');
      if (title) title.textContent = slides[index].dataset.title;
    }
    function restart() {
      clearInterval(timer);
      clearTimeout(warmup);
      if (slides.length > 1 && visible && !hovering && !document.hidden && !motion.matches && document.body.dataset.reduceMotion !== 'true' && !root.contains(document.activeElement)) {
        if (root.id === 'topHero' && !navigator.connection?.saveData) {
          warmup = setTimeout(() => load(slides[(index + 1) % slides.length]), 1500);
        }
        timer = setInterval(() => show(index + 1, 1), Number(root.dataset.interval) || 6000);
      }
    }
    root.querySelector('[data-prev]')?.addEventListener('click', () => show(index - 1, -1));
    root.querySelector('[data-next]')?.addEventListener('click', () => show(index + 1, 1));
    dots.forEach(dot => dot.addEventListener('click', () => show(Number(dot.dataset.slide))));
    root.addEventListener('mouseenter', () => { hovering = true; restart(); });
    root.addEventListener('mouseleave', () => { hovering = false; restart(); });
    root.addEventListener('focusin', restart);
    root.addEventListener('focusout', () => setTimeout(restart, 0));
    root.addEventListener('touchstart', event => { startX = event.changedTouches[0].clientX; clearInterval(timer); }, {passive:true});
    root.addEventListener('touchend', event => {
      const distance = event.changedTouches[0].clientX - startX;
      if (Math.abs(distance) > 40) show(index + (distance < 0 ? 1 : -1), distance < 0 ? 1 : -1);
      restart();
    }, {passive:true});
    if ('IntersectionObserver' in window) new IntersectionObserver(entries => { visible = entries[0].isIntersecting; restart(); }, {threshold:0.1}).observe(root);
    else visible = true;
    document.addEventListener('visibilitychange', restart);
    motion.addEventListener('change', restart);

    show(0, 0); restart();
  });
})();
