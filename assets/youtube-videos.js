/* Auto-injects YouTube Documentary buttons on books that have a video_id in assets/youtube-videos.json */
(async function () {
  try {
    const res = await fetch('assets/youtube-videos.json', { cache: 'no-cache' });
    if (!res.ok) return;
    const data = await res.json();
    const videos = data.videos || {};

    // 1. Optional Channel Trailer banner below hero if trailer_id is populated
    if (data.trailer_id) {
      const hero = document.querySelector('.library-hero-banner') || document.querySelector('header');
      if (hero) {
        const box = document.createElement('section');
        box.style.cssText = 'margin:18px 0 28px;padding:18px 22px;border-radius:20px;background:linear-gradient(135deg,#133528,#1e4d3b);color:#faf7f0;border:2px solid #d4b97a;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;';
        box.innerHTML =
          '<div style="font-weight:700;font-size:1.12rem;">🎬 الفيلم التعريفي الرسمي لقناة ومكتبة ناصر ابن داوود الرقمية</div>' +
          '<a href="https://www.youtube.com/watch?v=' + encodeURIComponent(data.trailer_id) + '" target="_blank" rel="noopener" style="background:#d4b97a;color:#0e261d;padding:10px 22px;border-radius:40px;font-weight:700;text-decoration:none;">▶ شاهد الفيديو التعريفي على YouTube</a>';
        hero.insertAdjacentElement('afterend', box);
      }
    }

    if (!Object.keys(videos).length) return;

    // 2. Attach "▶ شاهد الفيلم الوثائقي" badge to matching book links (matched by book number prefix "123.")
    document.querySelectorAll('a[href*="books/"][href*="/ar/"]').forEach(function (a) {
      const m = (a.textContent || '').trim().match(/^(\d{1,3})\./);
      if (!m) return;
      const vid = videos[String(parseInt(m[1], 10))];
      if (!vid) return;
      const btn = document.createElement('a');
      btn.href = 'https://www.youtube.com/watch?v=' + encodeURIComponent(vid);
      btn.target = '_blank';
      btn.rel = 'noopener';
      btn.textContent = '▶ شاهد الوثائقي';
      btn.style.cssText = 'display:inline-block;margin-inline-start:8px;padding:3px 11px;border-radius:20px;background:#1e4d3b;color:#ffd966;border:1px solid #d4b97a;font-size:0.85em;font-weight:700;text-decoration:none;';
      a.insertAdjacentElement('afterend', btn);
    });
  } catch (_) {
    /* Silent fallback if offline or file missing */
  }
})();
