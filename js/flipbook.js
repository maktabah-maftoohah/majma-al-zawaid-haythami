/**
 * Maktabah Maftoohah — Majma' al-Zawa'id RTL Evidence Flipbook
 * Zero-build ES6 viewer powered by self-hosted WebP page scans (./pages/v{vol}/{leaf4}.webp).
 */

const STRINGS = {
  ms: {
    backText: '← Pembaca',
    title: "Flipbook Majma' al-Zawa'id",
    volFull: 'Jilid',
    volShort: 'Jil.',
    pageFull: 'Halaman',
    pageShort: 'Hlm.',
    leafWord: 'Daun',
    coverLabel: 'Kulit Hadapan',
    jumpPlaceholder: 'Hlm',
    jumpBtn: 'Pergi',
    spreadTwo: '📖 2 Hlm',
    spreadOne: '📄 1 Hlm',
    copyLink: '🔗 Salin Pautan Bukti',
    copied: 'Pautan bukti disalin!',
    evidenceBtn: '📜 Teks & Terjemahan',
    evidenceTitle: 'Teks Rujukan, Takhrij & Terjemahan',
    targetBadge: '★ Rujukan Sasaran',
    takhrijLabel: 'Takhrij Al-Haythami',
    transMsLabel: 'Terjemahan Bahasa Melayu',
    transEnLabel: 'English Translation',
    jumpOutOfRange: 'Halaman di luar julat jilid ini.',
    noPageText: 'Tiada teks hadis berindeks bagi halaman ini (mungkin kulit/fihris).'
  },
  en: {
    backText: '← Reader',
    title: "Majma' al-Zawa'id Flipbook",
    volFull: 'Volume',
    volShort: 'Vol.',
    pageFull: 'Page',
    pageShort: 'p.',
    leafWord: 'Leaf',
    coverLabel: 'Front Cover',
    jumpPlaceholder: 'Page',
    jumpBtn: 'Go',
    spreadTwo: '📖 2 Pages',
    spreadOne: '📄 1 Page',
    copyLink: '🔗 Copy Evidence Link',
    copied: 'Evidence link copied!',
    evidenceBtn: '📜 Text & Translation',
    evidenceTitle: 'Reference Text, Takhrij & Translation',
    targetBadge: '★ Target Reference',
    takhrijLabel: "Al-Haythami's Takhrij",
    transMsLabel: 'Malay Translation',
    transEnLabel: 'English Translation',
    jumpOutOfRange: 'Page is out of range for this volume.',
    noPageText: 'No indexed hadith text on this leaf (cover/front-matter).'
  },
  ar: {
    backText: '→ القارئ',
    title: 'متصفح مجمع الزوائد',
    volFull: 'الجزء',
    volShort: 'ج',
    pageFull: 'صفحة',
    pageShort: 'ص',
    leafWord: 'ورقة',
    coverLabel: 'الغلاف',
    jumpPlaceholder: 'ص',
    jumpBtn: 'انتقال',
    spreadTwo: '📖 صفحتان',
    spreadOne: '📄 صفحة',
    copyLink: '🔗 نسخ رابط التوثيق',
    copied: 'تم نسخ رابط التوثيق!',
    evidenceBtn: '📜 النص والترجمة',
    evidenceTitle: 'النص والتخريج والترجمة',
    targetBadge: '★ الموضع المقصود',
    takhrijLabel: 'تخريج وحكم الهيثمي',
    transMsLabel: 'الترجمة الملايوية',
    transEnLabel: 'الترجمة الإنجليزية',
    jumpOutOfRange: 'رقم الصفحة خارج نطاق هذا الجزء.',
    noPageText: 'صفحة غلاف أو مقدمة بدون أحاديث مرقمة.'
  }
};

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function scanUrl(vol, leaf) {
  return `./pages/v${vol}/${String(leaf).padStart(4, '0')}.webp`;
}

class FlipbookApp {
  constructor() {
    this.lang = 'ms';
    this.manifest = null;
    this.books = [];
    this.bookCache = new Map();
    this.volume = 1;
    this.leaf = 0;
    this.targetVol = null;
    this.targetLeaf = null;
    this.targetHadith = null;
    this.singleMode = window.innerWidth < 820;
    this.zoom = 100;

    this.el = {
      backLink: document.getElementById('fbBackLink'),
      brandText: document.getElementById('fbBrandText'),
      title: document.getElementById('fbTitle'),
      pageIndicator: document.getElementById('fbPageIndicator'),
      volSelect: document.getElementById('fbVolSelect'),
      bookSelect: document.getElementById('fbBookSelect'),
      jumpInput: document.getElementById('fbJumpInput'),
      jumpBtn: document.getElementById('fbJumpBtn'),
      spreadBtn: document.getElementById('fbSpreadToggleBtn'),
      zoomOutBtn: document.getElementById('fbZoomOutBtn'),
      zoomResetBtn: document.getElementById('fbZoomResetBtn'),
      zoomInBtn: document.getElementById('fbZoomInBtn'),
      copyLinkBtn: document.getElementById('fbCopyLinkBtn'),
      evidenceBtn: document.getElementById('fbEvidenceBtn'),
      fullscreenBtn: document.getElementById('fbFullscreenBtn'),
      themeBtn: document.getElementById('fbThemeBtn'),
      langBtn: document.getElementById('fbLangBtn'),
      nextBtn: document.getElementById('fbNextBtn'),
      prevBtn: document.getElementById('fbPrevBtn'),
      viewport: document.getElementById('fbViewport'),
      book: document.getElementById('fbBook'),
      pageLeft: document.getElementById('fbPageLeft'),
      pageRight: document.getElementById('fbPageRight'),
      spine: document.getElementById('fbSpine'),
      imgLeft: document.getElementById('fbImgLeft'),
      imgRight: document.getElementById('fbImgRight'),
      capLeft: document.getElementById('fbCapLeft'),
      capRight: document.getElementById('fbCapRight'),
      targetLeft: document.getElementById('fbTargetLeft'),
      targetRight: document.getElementById('fbTargetRight'),
      scrubber: document.getElementById('fbScrubber'),
      scrubberStart: document.getElementById('fbScrubberStart'),
      scrubberEnd: document.getElementById('fbScrubberEnd'),
      scrubberStatus: document.getElementById('fbScrubberStatus'),
      evidenceDrawer: document.getElementById('fbEvidenceDrawer'),
      evidenceTitle: document.getElementById('fbEvidenceTitle'),
      evidenceCloseBtn: document.getElementById('fbEvidenceCloseBtn'),
      evidenceBody: document.getElementById('fbEvidenceBody'),
      toast: document.getElementById('fbToast')
    };
  }

  t(k) {
    return (STRINGS[this.lang] && STRINGS[this.lang][k]) || STRINGS.en[k] || k;
  }

  volInfo(vol = this.volume) {
    return (this.manifest && this.manifest.volumes && this.manifest.volumes[String(vol)]) || {
      total_leaves: 340,
      min_printed_page: 1,
      max_printed_page: 340,
      page_offset: 0
    };
  }

  pageToLeaf(vol, page) {
    const info = this.volInfo(vol);
    const offset = Number(info.page_offset || 0);
    return Math.max(0, Math.min(info.total_leaves - 1, page - 1 + offset));
  }

  leafToPage(vol, leaf) {
    const info = this.volInfo(vol);
    const offset = Number(info.page_offset || 0);
    return leaf + 1 - offset;
  }

  async init() {
    const savedTheme = localStorage.getItem('mm_theme') || 'light';
    document.body.setAttribute('data-theme', savedTheme);
    if (this.el.themeBtn) this.el.themeBtn.textContent = savedTheme === 'dark' ? '☀️' : '🌙';
    this.lang = localStorage.getItem('mm_lang') || 'ms';

    const [mRes, bRes] = await Promise.all([
      fetch('./data/flipbook-manifest.json'),
      fetch('./data/books.json')
    ]);
    this.manifest = await mRes.json();
    this.books = await bRes.json();

    this.parseUrlParams();
    this.populateSelects();
    this.bindEvents();
    this.applyLanguage();
    this.render();
  }

  parseUrlParams() {
    const params = new URLSearchParams(window.location.search);
    const langParam = params.get('lang');
    if (langParam && STRINGS[langParam]) this.lang = langParam;

    const v = parseInt(params.get('vol'), 10);
    this.volume = !isNaN(v) && v >= 1 && v <= 10 ? v : 1;

    const info = this.volInfo(this.volume);
    const leafParam = parseInt(params.get('leaf'), 10);
    const pageParam = parseInt(params.get('page'), 10);
    const hadithParam = parseInt(params.get('hadith'), 10);
    if (!isNaN(hadithParam)) this.targetHadith = hadithParam;

    if (!isNaN(leafParam)) {
      this.leaf = Math.max(0, Math.min(info.total_leaves - 1, leafParam));
      this.targetVol = this.volume;
      this.targetLeaf = this.leaf;
    } else if (!isNaN(pageParam)) {
      this.leaf = this.pageToLeaf(this.volume, pageParam);
      this.targetVol = this.volume;
      this.targetLeaf = this.leaf;
    } else {
      this.leaf = this.pageToLeaf(1, 7);
    }
  }

  populateSelects() {
    if (this.el.volSelect) this.el.volSelect.value = String(this.volume);
    if (this.el.bookSelect) {
      this.el.bookSelect.innerHTML = this.books.map((b) => {
        const lbl = b.title?.[this.lang] || b.title?.en || b.title?.ar || `Book ${b.book_number}`;
        return `<option value="${b.book_number}">${b.book_number}. ${escapeHtml(lbl)} (${this.t('volShort')} ${b.volume_start})</option>`;
      }).join('');
    }
  }

  bindEvents() {
    this.el.volSelect?.addEventListener('change', (e) => {
      this.volume = Number(e.target.value);
      const info = this.volInfo(this.volume);
      this.leaf = this.pageToLeaf(this.volume, info.min_printed_page || 2);
      this.render();
    });

    this.el.bookSelect?.addEventListener('change', (e) => {
      const b = this.books.find((x) => x.book_number === Number(e.target.value));
      if (b) {
        this.volume = Number(b.volume_start || 1);
        if (this.el.volSelect) this.el.volSelect.value = String(this.volume);
        this.leaf = this.pageToLeaf(this.volume, Number(b.page_start || 2));
        this.targetVol = this.volume;
        this.targetLeaf = this.leaf;
        this.render();
      }
    });

    this.el.jumpBtn?.addEventListener('click', () => this.handleJump());
    this.el.jumpInput?.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.handleJump(); });
    this.el.nextBtn?.addEventListener('click', () => this.step(1));
    this.el.prevBtn?.addEventListener('click', () => this.step(-1));
    this.el.scrubber?.addEventListener('input', (e) => {
      this.leaf = Number(e.target.value);
      this.render(false);
    });

    this.el.spreadBtn?.addEventListener('click', () => {
      this.singleMode = !this.singleMode;
      this.applyLanguage();
      this.render();
    });

    this.el.zoomInBtn?.addEventListener('click', () => this.setZoom(this.zoom + 15));
    this.el.zoomOutBtn?.addEventListener('click', () => this.setZoom(this.zoom - 15));
    this.el.zoomResetBtn?.addEventListener('click', () => this.setZoom(100));

    this.el.copyLinkBtn?.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(window.location.href); } catch {}
      this.showToast(this.t('copied'));
    });

    this.el.evidenceBtn?.addEventListener('click', () => {
      if (!this.el.evidenceDrawer) return;
      this.el.evidenceDrawer.hidden = !this.el.evidenceDrawer.hidden;
      if (!this.el.evidenceDrawer.hidden) this.loadEvidence();
    });
    this.el.evidenceCloseBtn?.addEventListener('click', () => {
      if (this.el.evidenceDrawer) this.el.evidenceDrawer.hidden = true;
    });

    this.el.fullscreenBtn?.addEventListener('click', () => {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
      else document.exitFullscreen?.();
    });

    this.el.themeBtn?.addEventListener('click', () => {
      const next = document.body.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.body.setAttribute('data-theme', next);
      localStorage.setItem('mm_theme', next);
      this.el.themeBtn.textContent = next === 'dark' ? '☀️' : '🌙';
    });

    this.el.langBtn?.addEventListener('click', () => {
      const order = ['ms', 'en', 'ar'];
      this.lang = order[(order.indexOf(this.lang) + 1) % order.length];
      localStorage.setItem('mm_lang', this.lang);
      this.populateSelects();
      this.applyLanguage();
      this.render(false);
    });

    document.addEventListener('keydown', (e) => {
      if (['INPUT', 'SELECT'].includes(document.activeElement?.tagName)) return;
      if (e.key === 'ArrowLeft') this.step(1);
      else if (e.key === 'ArrowRight') this.step(-1);
    });
  }

  handleJump() {
    const val = parseInt(this.el.jumpInput?.value, 10);
    const info = this.volInfo(this.volume);
    if (isNaN(val) || val < 1 || val > info.total_leaves + 20) {
      this.showToast(this.t('jumpOutOfRange'));
      return;
    }
    this.leaf = this.pageToLeaf(this.volume, val);
    this.targetVol = this.volume;
    this.targetLeaf = this.leaf;
    this.render();
  }

  step(dir) {
    const info = this.volInfo(this.volume);
    const delta = this.singleMode ? dir : dir * 2;
    const next = Math.max(0, Math.min(info.total_leaves - 1, this.leaf + delta));
    if (next === this.leaf) return;
    this.leaf = next;
    this.render(true, dir > 0 ? 'flipping-next' : 'flipping-prev');
  }

  setZoom(val) {
    this.zoom = Math.max(60, Math.min(200, val));
    if (this.el.viewport) this.el.viewport.style.transform = `scale(${this.zoom / 100})`;
    if (this.el.zoomResetBtn) this.el.zoomResetBtn.textContent = `${this.zoom}%`;
  }

  applyLanguage() {
    if (this.el.brandText) this.el.brandText.textContent = this.t('backText');
    if (this.el.title) this.el.title.textContent = this.t('title');
    if (this.el.jumpInput) this.el.jumpInput.placeholder = this.t('jumpPlaceholder');
    if (this.el.jumpBtn) this.el.jumpBtn.textContent = this.t('jumpBtn');
    if (this.el.spreadBtn) this.el.spreadBtn.textContent = this.singleMode ? this.t('spreadOne') : this.t('spreadTwo');
    if (this.el.copyLinkBtn) this.el.copyLinkBtn.textContent = this.t('copyLink');
    if (this.el.evidenceBtn) this.el.evidenceBtn.textContent = this.t('evidenceBtn');
    if (this.el.evidenceTitle) this.el.evidenceTitle.textContent = this.t('evidenceTitle');
    if (this.el.targetLeft) this.el.targetLeft.textContent = this.t('targetBadge');
    if (this.el.targetRight) this.el.targetRight.textContent = this.t('targetBadge');
    if (this.el.langBtn) this.el.langBtn.textContent = this.lang.toUpperCase();
  }

  render(animate = false, animClass = '') {
    const info = this.volInfo(this.volume);
    const total = info.total_leaves;
    const printedPage = this.leafToPage(this.volume, this.leaf);

    if (this.el.pageIndicator) {
      this.el.pageIndicator.textContent = `${this.t('volFull')} ${this.volume} · ${this.t('pageFull')} ${printedPage}`;
    }
    if (this.el.scrubber) {
      this.el.scrubber.max = String(total - 1);
      this.el.scrubber.value = String(this.leaf);
    }
    if (this.el.scrubberStart) this.el.scrubberStart.textContent = '1';
    if (this.el.scrubberEnd) this.el.scrubberEnd.textContent = String(total);
    if (this.el.scrubberStatus) {
      this.el.scrubberStatus.textContent = `${this.t('leafWord')} ${this.leaf + 1}/${total}`;
    }

    const isSingle = this.singleMode || this.leaf === 0;
    this.el.book?.classList.toggle('single-mode', isSingle);
    if (animate && animClass && this.el.book) {
      this.el.book.classList.remove('flipping-next', 'flipping-prev');
      void this.el.book.offsetWidth;
      this.el.book.classList.add(animClass);
    }

    const rightLeaf = isSingle ? this.leaf : (this.leaf % 2 === 1 ? this.leaf : this.leaf - 1);
    const leftLeaf = isSingle ? null : (rightLeaf + 1 < total ? rightLeaf + 1 : null);

    if (this.el.imgRight) this.el.imgRight.src = scanUrl(this.volume, rightLeaf);
    if (this.el.capRight) {
      const rp = this.leafToPage(this.volume, rightLeaf);
      this.el.capRight.textContent = rightLeaf === 0 ? this.t('coverLabel') : `${this.t('volShort')} ${this.volume} · ${this.t('pageShort')} ${rp}`;
    }
    const rightTarget = this.targetVol === this.volume && this.targetLeaf === rightLeaf;
    this.el.pageRight?.classList.toggle('is-target', rightTarget);
    if (this.el.targetRight) this.el.targetRight.hidden = !rightTarget;

    if (leftLeaf !== null && this.el.pageLeft && this.el.spine) {
      this.el.pageLeft.hidden = false;
      this.el.spine.hidden = false;
      if (this.el.imgLeft) this.el.imgLeft.src = scanUrl(this.volume, leftLeaf);
      if (this.el.capLeft) {
        const lp = this.leafToPage(this.volume, leftLeaf);
        this.el.capLeft.textContent = `${this.t('volShort')} ${this.volume} · ${this.t('pageShort')} ${lp}`;
      }
      const leftTarget = this.targetVol === this.volume && this.targetLeaf === leftLeaf;
      this.el.pageLeft.classList.toggle('is-target', leftTarget);
      if (this.el.targetLeft) this.el.targetLeft.hidden = !leftTarget;
    } else if (this.el.pageLeft && this.el.spine) {
      this.el.pageLeft.hidden = true;
      this.el.spine.hidden = true;
    }

    if (this.el.prevBtn) this.el.prevBtn.disabled = this.leaf <= 0;
    if (this.el.nextBtn) this.el.nextBtn.disabled = this.leaf >= total - 1;

    // Preload adjacent pages
    for (let d = -2; d <= 3; d++) {
      const idx = this.leaf + d;
      if (idx >= 0 && idx < total) { const im = new Image(); im.src = scanUrl(this.volume, idx); }
    }

    // Update URL cleanly
    const url = new URL(window.location.href);
    url.searchParams.set('vol', String(this.volume));
    url.searchParams.set('page', String(printedPage));
    url.searchParams.set('leaf', String(this.leaf));
    window.history.replaceState({}, '', url.toString());

    if (this.el.evidenceDrawer && !this.el.evidenceDrawer.hidden) {
      this.loadEvidence();
    }
  }

  async loadBook(bookNum) {
    if (this.bookCache.has(bookNum)) return this.bookCache.get(bookNum);
    const pad = String(bookNum).padStart(2, '0');
    const res = await fetch(`./data/hadiths/${pad}.json`);
    const data = await res.json();
    this.bookCache.set(bookNum, data);
    return data;
  }

  async loadEvidence() {
    if (!this.el.evidenceBody) return;
    const printedPage = this.leafToPage(this.volume, this.leaf);
    // Find candidate books starting in or spanning this volume
    const candidates = this.books.filter((b) => Number(b.volume_start) <= this.volume);
    const bookNums = candidates.slice(-4).map((b) => b.book_number);
    const matches = [];
    for (const bn of bookNums.reverse()) {
      const items = await this.loadBook(bn);
      for (const h of items) {
        if (Number(h.volume) === this.volume && Number(h.page) === printedPage) {
          matches.push(h);
        }
      }
      if (matches.length > 0 && Number(items[0]?.volume || 0) < this.volume) break;
    }

    if (!matches.length) {
      this.el.evidenceBody.innerHTML = `<p>${escapeHtml(this.t('noPageText'))}</p>`;
      return;
    }

    this.el.evidenceBody.innerHTML = matches.map((h) => {
      const tak = h[`takhrij_${this.lang}`] || h.takhrij || '';
      const trans = (h.translations && (h.translations[this.lang] || h.translations.ms || h.translations.en)) || '';
      return `
        <div>
          <div class="fb-ev-meta">#${h.hadith_number} · ${escapeHtml(h.book_title?.[this.lang] || h.book_title?.ar || '')} · ${escapeHtml(h.chapter_title?.[this.lang] || h.chapter_title?.ar || '')}</div>
          <div class="fb-ev-arabic" dir="rtl">${escapeHtml(h.arabic || '')}</div>
          ${tak ? `<div class="fb-ev-trans"><strong>${escapeHtml(this.t('takhrijLabel'))}:</strong> ${escapeHtml(tak)}</div>` : ''}
          ${trans ? `<div class="fb-ev-trans"><strong>${escapeHtml(this.lang === 'en' ? this.t('transEnLabel') : this.t('transMsLabel'))}:</strong> ${escapeHtml(trans)}</div>` : ''}
        </div>
      `;
    }).join('');
  }

  showToast(msg) {
    if (!this.el.toast) return;
    this.el.toast.textContent = msg;
    this.el.toast.classList.add('show');
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => this.el.toast.classList.remove('show'), 2200);
  }
}

document.addEventListener('DOMContentLoaded', () => {
  new FlipbookApp().init();
});
