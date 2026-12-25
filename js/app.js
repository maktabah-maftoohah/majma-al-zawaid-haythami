import { I18N } from './i18n.js';

const PAGE_SIZE = 40;
const TASHKEEL_RE = /[\u064B-\u065F\u0670\u06D6-\u06ED]/g;

const state = {
  lang: 'ms',
  theme: 'light',
  collection: null,
  books: [],
  numberingIndex: {},
  searchIndex: null,
  currentBook: 0,
  hadiths: [],
  chapters: [],
  selectedChapter: 'all',
  page: 1,
  highlightNum: null
};

const t = (key) => (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function stripDiacritics(str) {
  return String(str ?? '').replace(TASHKEEL_RE, '');
}

function applyTheme(theme) {
  state.theme = theme === 'dark' ? 'dark' : 'light';
  document.body.setAttribute('data-theme', state.theme);
  try { localStorage.setItem('mm_theme', state.theme); } catch {}
  const btn = document.getElementById('themeToggle');
  if (btn) btn.textContent = state.theme === 'dark' ? '☀️' : '🌙';
}

function applyLang(lang) {
  state.lang = I18N[lang] ? lang : 'ms';
  try { localStorage.setItem('mm_lang', state.lang); } catch {}
  document.documentElement.lang = state.lang;
  document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
  const hero = document.getElementById('heroDesc');
  if (hero) hero.textContent = t('hero');
  renderStats();
}

function renderStats() {
  const bar = document.getElementById('statsBar');
  if (!bar || !state.collection) return;
  const totalHadiths = Number(state.collection.total_hadiths || 0).toLocaleString();
  bar.innerHTML = `
    <span class="stats-pill">📚 ${state.collection.volumes || 10} ${t('volumes')}</span>
    <span class="stats-pill">📖 ${state.books.length} ${t('books')}</span>
    <span class="stats-pill">🕌 ${totalHadiths} ${t('hadiths')}</span>
  `;
}

function bookTitle(b) {
  return (b.title && (b.title[state.lang] || b.title.en || b.title.ar)) || `Book ${b.book_number}`;
}

function renderBooks() {
  const view = document.getElementById('contentView');
  if (!view) return;
  const cards = state.books.map((b) => `
    <article class="book-card" data-book="${b.book_number}">
      <div class="book-num">${t('books')} ${b.book_number} • ${t('vol')} ${b.volume_start || 1}</div>
      <h2 class="book-title">${escapeHtml(bookTitle(b))}</h2>
      <p class="book-ar" dir="rtl">${escapeHtml(b.title?.ar || '')}</p>
      <div class="book-count">${Number(b.hadith_count || 0).toLocaleString()} ${t('hadiths')}</div>
    </article>
  `).join('');
  view.innerHTML = `<div class="books-grid">${cards}</div>`;
  view.querySelectorAll('.book-card').forEach((card) => {
    card.addEventListener('click', () => openBook(Number(card.dataset.book)));
  });
}

async function openBook(bookNum, targetHadithNum = null) {
  const view = document.getElementById('contentView');
  if (!view) return;
  view.innerHTML = `<p class="loading-state">${t('loading')}</p>`;
  const pad = String(bookNum).padStart(2, '0');
  const [hRes, cRes] = await Promise.all([
    fetch(`./data/hadiths/${pad}.json`),
    fetch(`./data/chapters/${pad}.json`)
  ]);
  state.currentBook = bookNum;
  state.hadiths = await hRes.json();
  state.chapters = await cRes.json();
  state.selectedChapter = 'all';
  state.highlightNum = targetHadithNum;
  if (targetHadithNum !== null) {
    const idx = state.hadiths.findIndex((h) => Number(h.hadith_number) === Number(targetHadithNum));
    state.page = idx >= 0 ? Math.floor(idx / PAGE_SIZE) + 1 : 1;
  } else {
    state.page = 1;
  }
  renderBookView();
}

function renderBookView() {
  const view = document.getElementById('contentView');
  if (!view) return;
  const filtered = state.selectedChapter === 'all'
    ? state.hadiths
    : state.hadiths.filter((h) => (h.chapter_title?.ar || '') === state.selectedChapter);
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (state.page > totalPages) state.page = totalPages;
  const start = (state.page - 1) * PAGE_SIZE;
  const slice = filtered.slice(start, start + PAGE_SIZE);

  const chapterOpts = [
    `<option value="all">${escapeHtml(t('allChapters'))} (${state.hadiths.length})</option>`,
    ...state.chapters.map((c) => {
      const sel = state.selectedChapter === c.title_ar ? 'selected' : '';
      return `<option value="${escapeHtml(c.title_ar)}" ${sel}>${escapeHtml(c.title_ar)} (${c.hadith_count})</option>`;
    })
  ].join('');

  const cards = slice.map((h) => {
    const isHi = state.highlightNum !== null && Number(h.hadith_number) === Number(state.highlightNum);
    const arHtml = escapeHtml(h.arabic || '').replace(/\n/g, '<br>');
    const takhrijHtml = h.takhrij
      ? `<div class="takhrij-box"><strong>${escapeHtml(t('takhrij'))}:</strong><div class="takhrij-text" dir="rtl">${escapeHtml(h.takhrij).replace(/\n/g, '<br>')}</div></div>`
      : '';
    return `
      <article class="hadith-card${isHi ? ' highlighted' : ''}" id="h-${h.hadith_number}">
        <div class="hadith-meta">
          <div class="citation-info">
            <span><strong>#${h.hadith_number}</strong></span>
            <span>${escapeHtml(t('vol'))} ${h.volume || 1} / ${escapeHtml(t('pg'))} ${h.page ?? '-'}</span>
          </div>
          <button class="copy-btn" type="button" data-num="${h.hadith_number}" data-vol="${h.volume || 1}" data-pg="${h.page ?? '-'}" data-book="${escapeHtml(h.book_title?.ar || '')}">${escapeHtml(t('copy'))}</button>
        </div>
        <div class="hadith-chapter" dir="rtl">${escapeHtml(h.chapter_title?.ar || '')}</div>
        <div class="hadith-ar" dir="rtl">${arHtml}</div>
        ${takhrijHtml}
      </article>
    `;
  }).join('');

  view.innerHTML = `
    <div class="reader-toolbar">
      <button id="backBtn" class="btn-pill" type="button">← ${escapeHtml(t('back'))}</button>
      <div class="chapter-select">
        <select id="chapterFilter" aria-label="Chapter">${chapterOpts}</select>
      </div>
      <div class="pagination-bar">
        <button id="prevPage" class="pagination-btn" type="button" ${state.page <= 1 ? 'disabled' : ''}>‹</button>
        <span>${state.page} / ${totalPages}</span>
        <button id="nextPage" class="pagination-btn" type="button" ${state.page >= totalPages ? 'disabled' : ''}>›</button>
      </div>
    </div>
    <div class="hadiths-list">${cards || `<p class="loading-state">${t('noResults')}</p>`}</div>
  `;

  document.getElementById('backBtn')?.addEventListener('click', () => {
    state.highlightNum = null;
    renderBooks();
  });
  document.getElementById('chapterFilter')?.addEventListener('change', (e) => {
    state.selectedChapter = e.target.value;
    state.page = 1;
    state.highlightNum = null;
    renderBookView();
  });
  document.getElementById('prevPage')?.addEventListener('click', () => {
    if (state.page > 1) { state.page -= 1; renderBookView(); window.scrollTo(0, 0); }
  });
  document.getElementById('nextPage')?.addEventListener('click', () => {
    if (state.page < totalPages) { state.page += 1; renderBookView(); window.scrollTo(0, 0); }
  });
  view.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const cite = `Majma' al-Zawa'id #${btn.dataset.num} (Vol. ${btn.dataset.vol}, p. ${btn.dataset.pg}) — ${btn.dataset.book}`;
      try { await navigator.clipboard.writeText(cite); } catch {}
      btn.textContent = t('copied');
      setTimeout(() => { btn.textContent = t('copy'); }, 1500);
    });
  });

  if (state.highlightNum !== null) {
    const targetEl = document.getElementById(`h-${state.highlightNum}`);
    if (targetEl) targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
}

async function handleSearch(rawQuery) {
  const q = rawQuery.trim();
  const statusEl = document.getElementById('searchStatus');
  if (!q) {
    if (statusEl) statusEl.textContent = '';
    renderBooks();
    return;
  }
  if (!state.searchIndex) {
    if (statusEl) statusEl.textContent = '...';
    const res = await fetch('./data/search-index.json');
    state.searchIndex = await res.json();
  }
  const nq = stripDiacritics(q.toLowerCase());
  const hits = state.searchIndex.filter((item) =>
    String(item.hadith_number) === q ||
    String(item.hadith_number).includes(q) ||
    (item.arabic_plain || '').includes(nq) ||
    (item.book_title_ar || '').includes(q) ||
    (item.chapter_ar || '').includes(q) ||
    (item.takhrij_preview || '').includes(q)
  ).slice(0, 60);

  if (statusEl) statusEl.textContent = `${hits.length}`;
  const view = document.getElementById('contentView');
  if (!view) return;
  const cards = hits.map((h) => `
    <article class="hadith-card" style="cursor:pointer" data-book="${h.book_number}" data-num="${h.hadith_number}">
      <div class="hadith-meta">
        <div class="citation-info">
          <span><strong>#${h.hadith_number}</strong></span>
          <span>${escapeHtml(t('vol'))} ${h.volume || 1} / ${escapeHtml(t('pg'))} ${h.page ?? '-'}</span>
        </div>
        <span>${escapeHtml(h.book_title_ar || '')}</span>
      </div>
      <div class="hadith-chapter" dir="rtl">${escapeHtml(h.chapter_ar || '')}</div>
      <div class="hadith-ar" dir="rtl">${escapeHtml(h.arabic_preview || '')}...</div>
    </article>
  `).join('');
  view.innerHTML = `<div class="hadiths-list">${cards || `<p class="loading-state">${t('noResults')}</p>`}</div>`;
  view.querySelectorAll('.hadith-card').forEach((card) => {
    card.addEventListener('click', () => openBook(Number(card.dataset.book), Number(card.dataset.num)));
  });
}

document.addEventListener('DOMContentLoaded', async () => {
  const params = new URLSearchParams(window.location.search);
  const langParam = params.get('lang');
  const themeParam = params.get('theme');
  applyTheme(themeParam || localStorage.getItem('mm_theme') || 'light');
  applyLang(langParam || localStorage.getItem('mm_lang') || 'ms');

  document.getElementById('themeToggle')?.addEventListener('click', () => {
    applyTheme(state.theme === 'dark' ? 'light' : 'dark');
  });
  document.getElementById('langBtnMs')?.addEventListener('click', () => { applyLang('ms'); renderBooks(); });
  document.getElementById('langBtnEn')?.addEventListener('click', () => { applyLang('en'); renderBooks(); });
  document.getElementById('langBtnAr')?.addEventListener('click', () => { applyLang('ar'); renderBooks(); });

  let searchTimer = null;
  document.getElementById('searchInput')?.addEventListener('input', (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => handleSearch(e.target.value), 200);
  });

  const [colRes, booksRes, numRes] = await Promise.all([
    fetch('./data/collection.json'),
    fetch('./data/books.json'),
    fetch('./data/numbering_index.json')
  ]);
  state.collection = await colRes.json();
  state.books = await booksRes.json();
  state.numberingIndex = (await numRes.json()).qudsi_to_book || {};
  renderStats();

  const refParam = params.get('ref');
  const hashMatch = window.location.hash.match(/^#hadith\/(\d+)$/);
  const targetRef = refParam || (hashMatch && hashMatch[1]);
  const bookParam = params.get('book');

  if (targetRef && state.numberingIndex[String(targetRef)] !== undefined) {
    await openBook(Number(state.numberingIndex[String(targetRef)]), Number(targetRef));
  } else if (bookParam !== null && bookParam !== '') {
    await openBook(Number(bookParam));
  } else {
    renderBooks();
  }

  if ('serviceWorker' in navigator && window.location.protocol.startsWith('http')) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
});
