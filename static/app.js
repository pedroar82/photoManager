/* Photos for Windows — single-page UI. No framework, no build step. */
'use strict';

// ======================================================================= utils
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const content = $('#content');

const ICONS = {
  library: '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>',
  heart: '<path d="M12 20.5s-6.9-4.3-9.2-8.4C1 8.8 2.6 4.9 6.3 4.6c2.1-.2 3.9 1 5.7 3.1 1.8-2.1 3.6-3.3 5.7-3.1 3.7.3 5.3 4.2 3.5 7.5-2.3 4.1-9.2 8.4-9.2 8.4z"/>',
  heartFill: '<path fill="currentColor" d="M12 20.5s-6.9-4.3-9.2-8.4C1 8.8 2.6 4.9 6.3 4.6c2.1-.2 3.9 1 5.7 3.1 1.8-2.1 3.6-3.3 5.7-3.1 3.7.3 5.3 4.2 3.5 7.5-2.3 4.1-9.2 8.4-9.2 8.4z"/>',
  pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
  video: '<rect x="3" y="6" width="13" height="12" rx="2.5"/><path d="M16 10.5l5-3v9l-5-3"/>',
  play: '<path fill="currentColor" stroke="none" d="M8 5.5v13l11-6.5z"/>',
  live: '<circle cx="12" cy="12" r="2.4" fill="currentColor"/><circle cx="12" cy="12" r="5.6"/><circle cx="12" cy="12" r="9" stroke-dasharray="1.4 2.3"/>',
  folder: '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2.2h7.5A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/>',
  folderAdd: '<path d="M3 7.5A2.5 2.5 0 0 1 5.5 5H9l2 2.2h7.5A2.5 2.5 0 0 1 21 9.7v7.8a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5z"/><path d="M12 10.5v6M9 13.5h6"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.6-3.6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  albumAdd: '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8M8 12h8"/>',
  album: '<rect x="3" y="6" width="18" height="14" rx="2.5"/><path d="M6 3h12"/><path d="M3 16l5-4.5 4 3.5 3-2.5 6 5"/>',
  trash: '<path d="M4 7h16M9.5 7V4.5h5V7M6 7l1 13h10l1-13M10 11v5M14 11v5"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.6v.01"/>',
  chevL: '<path d="M15 5l-7 7 7 7"/>',
  chevR: '<path d="M9 5l7 7-7 7"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5" stroke-width="3"/>',
  star: '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"/>',
  photo: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="M21 15.5l-5-5L6 20"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
  download: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
  refresh: '<path d="M20 12a8 8 0 1 1-2.4-5.7M20 4v5h-5"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  people: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><circle cx="17" cy="9" r="2.6"/><path d="M16.5 14.6c2.6.2 4.4 1.9 5 4.9"/>',
  person: '<circle cx="12" cy="8" r="4"/><path d="M4 21c.8-4.3 3.9-6.5 8-6.5s7.2 2.2 8 6.5"/>',
  duplicate: '<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M16 8V5.5A2.5 2.5 0 0 0 13.5 3h-8A2.5 2.5 0 0 0 3 5.5v8A2.5 2.5 0 0 0 5.5 16H8"/>',
  merge: '<path d="M6 3v6a6 6 0 0 0 6 6a6 6 0 0 1 6 6M18 3v6a6 6 0 0 1-3 5.2"/><path d="M3 6l3-3 3 3M15 6l3-3 3 3"/>',
  eyeOff: '<path d="M3 3l18 18M10.6 5.1A9.8 9.8 0 0 1 12 5c5.5 0 9 5.5 9.5 7a13 13 0 0 1-2.8 3.6M6.6 6.6C4 8.2 2.8 10.7 2.5 12c.5 1.5 4 7 9.5 7a9.6 9.6 0 0 0 4.4-1"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  sparkle: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
};
const svg = n => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[n] || ''}</svg>`;
const ico = n => `<i data-icon="${n}">${svg(n)}</i>`;
const hydrateIcons = (root = document) => $$('i[data-icon]', root).forEach(i => { if (!i.firstChild) i.innerHTML = svg(i.dataset.icon); });

async function api(url, opts = {}) {
  const init = { method: opts.method || 'GET', headers: {} };
  if (opts.body !== undefined) {
    init.method = opts.method || 'POST';
    init.headers['content-type'] = 'application/json';
    init.body = JSON.stringify(opts.body);
  }
  const r = await fetch(url, init);
  if (!r.ok) {
    let msg = r.statusText;
    try { const j = await r.json(); msg = typeof j.detail === 'string' ? j.detail : msg; } catch { }
    throw new Error(msg);
  }
  return r.json();
}

let toastTimer;
function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2600);
}

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const parseT = t => t ? new Date(t) : null;
const fmtDay = t => {
  if (!t) return 'No date';
  const d = parseT(t), now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const diff = Math.round((today - new Date(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5);
  if (diff === 0) return 'Today';
  if (diff === 1) return 'Yesterday';
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', year: d.getFullYear() === now.getFullYear() ? undefined : 'numeric' });
};
const fmtLong = t => t ? parseT(t).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) : 'Unknown date';
const fmtTime = t => t ? parseT(t).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }) : '';
const fmtDur = s => { s = Math.round(s || 0); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
const fmtSize = b => b > 1e9 ? (b / 1e9).toFixed(2) + ' GB' : b > 1e6 ? (b / 1e6).toFixed(1) + ' MB' : Math.round(b / 1e3) + ' KB';
const plural = (n, w) => `${n.toLocaleString()} ${w}${n === 1 ? '' : 's'}`;
const countLabel = list => {
  const v = list.filter(p => p.v).length, ph = list.length - v;
  return [ph ? plural(ph, 'Photo') : '', v ? plural(v, 'Video') : ''].filter(Boolean).join(', ') || 'No items';
};

// ======================================================================= state
const state = {
  route: null,
  photos: [],          // photos in the current view, in display order (viewer + selection use this)
  sel: new Set(),
  selecting: false,
  anchor: null,        // index of last clicked tile for shift-range selection
  albums: [],
  status: null,
  viewCtx: {},         // per-view extras (album id, folder path...)
};

// ======================================================================= router
function parseHash() {
  const h = location.hash.replace(/^#\/?/, '') || 'library';
  const [path, qs] = h.split('?');
  const [name, ...rest] = path.split('/');
  return { name, arg: decodeURIComponent(rest.join('/')), params: new URLSearchParams(qs || '') };
}
const go = (hash, replace = false) => replace ? history.replaceState(null, '', hash) || render() : (location.hash = hash);

window.addEventListener('hashchange', () => {
  if (!viewer.hidden) closeViewer();
  render();
});

const VIEWS = {
  library: viewLibrary, favorites: viewFavorites, videos: viewVideos, live: viewLive,
  places: viewPlaces, place: viewPlace, albums: viewAlbums, album: viewAlbum,
  folders: viewFolders, search: viewSearch, settings: viewSettings,
  people: viewPeople, person: viewPerson, duplicates: viewDuplicates,
};

let renderSeq = 0;
async function render({ keepScroll = false } = {}) {
  const seq = ++renderSeq;
  const r = parseHash();
  const sameView = state.route && state.route.name === r.name && state.route.arg === r.arg;
  const scroll = content.scrollTop;
  if (!sameView || !keepScroll) clearSelection(false);
  state.route = r;
  state.viewCtx = {};
  content.onclick = content.ondblclick = null;  // views install their own handlers
  // Sidebar highlight
  $$('[data-nav]').forEach(a => a.classList.toggle('active',
    a.dataset.nav === r.name || (r.name === 'album' && a.dataset.nav === 'album-' + r.arg) || (r.name === 'place' && a.dataset.nav === 'places') || (r.name === 'person' && a.dataset.nav === 'people')));
  $('#tb-center').innerHTML = '';
  $('#view-sub').textContent = '';
  setGridControls(true);
  if (r.name !== 'search') $('#search').value = '';
  const fn = VIEWS[r.name] || viewLibrary;
  try {
    await fn(r, () => seq !== renderSeq);
  } catch (e) {
    console.error(e);
    content.innerHTML = `<div class="empty"><h2>Something went wrong</h2><p>${esc(e.message)}</p></div>`;
  }
  if (seq !== renderSeq) return;
  hydrateIcons(content);
  if (keepScroll) content.scrollTop = scroll;
  updateSelBar();
}

function setTitle(title, sub = '') {
  $('#view-title').textContent = title;
  $('#view-sub').textContent = sub;
  document.title = title === 'Library' ? 'Photos' : `${title} – Photos`;
}
function setGridControls(on) {
  $('#zoom').hidden = !on;
  $('#select-btn').hidden = !on;
}

// ======================================================================= photo grid
let gridObserver;

/** Render photos into the content area.
 *  group: 'day' -> sticky day headers (timeline); 'none' -> one flat grid (e.g. relevance order) */
function renderGrid(host, photos, { group = 'day', empty = null, before = '' } = {}) {
  state.photos = photos;
  if (!photos.length) {
    host.innerHTML = before + (empty || emptyState('photo', 'No Photos', 'There is nothing here yet.'));
    return;
  }
  const sections = [];
  if (group === 'day') {
    let cur = null;
    photos.forEach((p, i) => {
      const key = p.t ? p.t.slice(0, 10) : 'none';
      if (!cur || cur.key !== key) sections.push(cur = { key, items: [] });
      cur.items.push(i);
    });
  } else {
    sections.push({ key: 'all', items: photos.map((_, i) => i) });
  }
  host.innerHTML = before + sections.map((s, si) => {
    let head = '';
    if (group === 'day') {
      const places = {};
      s.items.forEach(i => { const pl = photos[i].p; if (pl) places[pl] = (places[pl] || 0) + 1; });
      const place = Object.entries(places).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
      head = `<div class="day-head"><b>${esc(fmtDay(photos[s.items[0]].t))}</b><span>${esc(place)}</span>
        <button class="sel-all" data-sec="${si}">Select all</button></div>`;
    }
    return `<div class="day" data-sec="${si}" data-month="${s.key.slice(0, 7)}">${head}
      <div class="grid${group === 'day' ? '' : ' flat'}" data-n="${s.items.length}" data-from="${s.items[0]}"></div></div>`;
  }).join('');
  state.viewCtx.sections = sections;
  estimateHeights();
  gridObserver?.disconnect();
  gridObserver = new IntersectionObserver(entries => {
    for (const e of entries) if (e.isIntersecting) fillGrid(e.target);
  }, { root: content, rootMargin: '1500px 0px' });
  $$('.grid', host).forEach(g => gridObserver.observe(g));
}

function tileHtml(p, i) {
  return `<div class="tile${state.sel.has(p.id) ? ' sel' : ''}" data-i="${i}" draggable="true">` +
    `<img src="/thumb/${p.id}" loading="lazy" decoding="async" draggable="false" onload="this.classList.add('loaded')" onerror="this.style.opacity=0">` +
    (p.l ? `<span class="badge b-live">${ico('live')}</span>` : '') +
    (p.v ? `<span class="badge b-dur">${ico('play')}${fmtDur(p.d)}</span>` : '') +
    (p.f ? `<span class="badge b-fav">${ico('heartFill')}</span>` : '') +
    `<span class="check">${ico('check')}</span></div>`;
}

function fillGrid(g) {
  if (g.dataset.filled) return;
  g.dataset.filled = '1';
  const from = +g.dataset.from, n = +g.dataset.n;
  const sec = state.viewCtx.sections?.find(s => s.items[0] === from);
  const idx = sec ? sec.items : Array.from({ length: n }, (_, k) => from + k);
  g.innerHTML = idx.map(i => tileHtml(state.photos[i], i)).join('');
  g.style.minHeight = '';
  gridObserver?.unobserve(g);
}

function estimateHeights() {
  const tile = +getComputedStyle(document.documentElement).getPropertyValue('--tile').replace('px', '') || 170;
  const width = content.clientWidth - 48;
  const cols = Math.max(1, Math.floor((width + 2) / (tile + 2)));
  const size = (width - (cols - 1) * 2) / cols;
  $$('.grid', content).forEach(g => {
    if (g.dataset.filled) return;
    g.style.minHeight = Math.ceil(+g.dataset.n / cols) * (size + 2) + 'px';
  });
}

function emptyState(icon, title, text, extra = '') {
  return `<div class="empty">${ico(icon).replace('<i ', '<i class="big-ico" ')}<h2>${esc(title)}</h2><p>${text}</p>${extra}</div>`;
}

function refreshTile(id) {
  const i = state.photos.findIndex(p => p.id === id);
  const el = content.querySelector(`.tile[data-i="${i}"]`);
  if (el) el.outerHTML = tileHtml(state.photos[i], i);
}

// Zoom slider
const zoom = $('#zoom');
zoom.value = localStorage.getItem('tile') || 170;
const applyZoom = () => { document.documentElement.style.setProperty('--tile', zoom.value + 'px'); estimateHeights(); };
zoom.addEventListener('input', () => { localStorage.setItem('tile', zoom.value); applyZoom(); });
applyZoom();
window.addEventListener('resize', () => estimateHeights());

// ======================================================================= selection
function clearSelection(update = true) {
  state.sel.clear();
  state.selecting = false;
  state.anchor = null;
  document.body.classList.remove('selecting');
  $$('.tile.sel', content).forEach(t => t.classList.remove('sel'));
  if (update) updateSelBar();
}

function setSelecting(on) {
  state.selecting = on;
  document.body.classList.toggle('selecting', on);
  if (!on) clearSelection();
  updateSelBar();
}

function toggleSel(i, on) {
  const p = state.photos[i];
  if (!p) return;
  on = on ?? !state.sel.has(p.id);
  on ? state.sel.add(p.id) : state.sel.delete(p.id);
  content.querySelector(`.tile[data-i="${i}"]`)?.classList.toggle('sel', on);
}

function updateSelBar() {
  const bar = $('#selbar');
  const n = state.sel.size;
  const show = state.selecting || n > 0;
  bar.hidden = !show;
  document.body.classList.toggle('selecting', show);
  $('#select-btn').textContent = show ? 'Cancel' : 'Select';
  $('#sel-count').textContent = n ? `${n.toLocaleString()} selected` : 'Select items';
  const inAlbum = state.route?.name === 'album';
  $('[data-act="unalbum"]').hidden = !inAlbum;
  $('[data-act="cover"]').hidden = !inAlbum;
  $$('.sel-actions button:not([data-act=cancel])').forEach(b => b.disabled = n === 0);
  $('[data-act="cover"]').disabled = n !== 1;
  const allFav = n > 0 && [...state.sel].every(id => state.photos.find(p => p.id === id)?.f);
  $('[data-act="fav"]').lastChild.textContent = allFav ? 'Unfavorite' : 'Favorite';
}

$('#select-btn').addEventListener('click', () => setSelecting(!(state.selecting || state.sel.size)));

$('#selbar').addEventListener('click', async e => {
  const b = e.target.closest('button[data-act]');
  if (!b) return;
  const ids = [...state.sel];
  switch (b.dataset.act) {
    case 'cancel': clearSelection(); break;
    case 'fav': {
      const value = !ids.every(id => state.photos.find(p => p.id === id)?.f);
      await api('/api/photos/favorite', { body: { ids, value } });
      ids.forEach(id => { const p = state.photos.find(x => x.id === id); if (p) p.f = value ? 1 : 0; refreshTile(id); });
      toast(value ? `Added ${plural(ids.length, 'item')} to Favorites` : 'Removed from Favorites');
      if (state.route.name === 'favorites') render({ keepScroll: true }); else updateSelBar();
      break;
    }
    case 'album': await addToAlbumFlow(ids); break;
    case 'move': await moveFlow(ids); break;
    case 'delete': await deleteFlow(ids); break;
    case 'unalbum': {
      await api(`/api/albums/${state.route.arg}/remove`, { body: { ids } });
      toast(`Removed ${plural(ids.length, 'item')} from album`);
      await loadAlbums();
      render({ keepScroll: true });
      break;
    }
    case 'cover': {
      await api(`/api/albums/${state.route.arg}`, { method: 'PATCH', body: { cover_id: ids[0] } });
      toast('Key photo updated');
      clearSelection();
      loadAlbums();
      break;
    }
  }
});

// Grid clicks: open, select, shift-range
content.addEventListener('click', e => {
  const selAll = e.target.closest('.sel-all');
  if (selAll) {
    const sec = state.viewCtx.sections[+selAll.dataset.sec];
    const allOn = sec.items.every(i => state.sel.has(state.photos[i].id));
    sec.items.forEach(i => toggleSel(i, !allOn));
    updateSelBar();
    return;
  }
  const tile = e.target.closest('.tile');
  if (!tile) return;
  const i = +tile.dataset.i;
  if (e.shiftKey && state.anchor !== null) {
    const [a, b] = [Math.min(state.anchor, i), Math.max(state.anchor, i)];
    for (let k = a; k <= b; k++) toggleSel(k, true);
    // make sure tiles in unfilled sections still get drawn as selected later: state.sel holds truth
  } else if (state.selecting || state.sel.size || e.ctrlKey || e.metaKey) {
    if (!state.selecting) state.selecting = true;
    toggleSel(i);
    state.anchor = i;
  } else {
    openViewer(state.photos, i);
    return;
  }
  state.anchor = state.anchor ?? i;
  updateSelBar();
});

// ======================================================================= drag & drop (tiles -> albums / folders)
let dragIds = null;
content.addEventListener('dragstart', e => {
  const tile = e.target.closest('.tile');
  if (!tile) return;
  const p = state.photos[+tile.dataset.i];
  dragIds = state.sel.has(p.id) ? [...state.sel] : [p.id];
  e.dataTransfer.effectAllowed = 'copyMove';
  e.dataTransfer.setData('text/plain', dragIds.join(','));
  const ghost = document.createElement('div');
  ghost.className = 'drag-ghost';
  ghost.innerHTML = `<img src="/thumb/${p.id}">${dragIds.length > 1 ? `<em>${dragIds.length}</em>` : ''}`;
  document.body.appendChild(ghost);
  e.dataTransfer.setDragImage(ghost, 36, 36);
  setTimeout(() => ghost.remove(), 0);
  tile.classList.add('dragging');
});
content.addEventListener('dragend', e => {
  e.target.closest?.('.tile')?.classList.remove('dragging');
  dragIds = null;
  $$('.drop-target').forEach(el => el.classList.remove('drop-target'));
});
document.addEventListener('dragover', e => {
  if (!dragIds) return;
  const t = e.target.closest('[data-drop-album],[data-drop-folder]');
  $$('.drop-target').forEach(el => el !== t && el.classList.remove('drop-target'));
  if (t) { e.preventDefault(); t.classList.add('drop-target'); e.dataTransfer.dropEffect = t.dataset.dropAlbum ? 'copy' : 'move'; }
});
document.addEventListener('drop', async e => {
  const t = e.target.closest('[data-drop-album],[data-drop-folder]');
  if (!t || !dragIds) return;
  e.preventDefault();
  const ids = dragIds;
  dragIds = null;
  t.classList.remove('drop-target');
  if (t.dataset.dropAlbum) {
    await api(`/api/albums/${t.dataset.dropAlbum}/add`, { body: { ids } });
    const a = state.albums.find(a => a.id === +t.dataset.dropAlbum);
    toast(`Added ${plural(ids.length, 'item')} to “${a?.name || 'album'}”`);
    loadAlbums();
  } else {
    await doMove(ids, t.dataset.dropFolder);
  }
});

// ======================================================================= modals
function modal(html, { wide = false } = {}) {
  const back = document.createElement('div');
  back.className = 'modal-back';
  back.innerHTML = `<div class="modal"${wide ? ' style="width:520px"' : ''}>${html}</div>`;
  $('#modal-root').appendChild(back);
  hydrateIcons(back);
  let resolveFn;
  const done = new Promise(r => resolveFn = r);
  const close = v => { back.remove(); document.removeEventListener('keydown', onKey, true); resolveFn(v); };
  const onKey = e => {
    if (e.key === 'Escape') { e.stopPropagation(); close(null); }
  };
  document.addEventListener('keydown', onKey, true);
  back.addEventListener('mousedown', e => { if (e.target === back) close(null); });
  return { el: back.firstChild, close, done };
}

function promptText(title, { value = '', ok = 'OK', placeholder = '', suggestions = [], text = '' } = {}) {
  const m = modal(`<h3>${esc(title)}</h3>${text ? `<p>${text}</p>` : ''}
    <input type="text" value="${esc(value)}" placeholder="${esc(placeholder)}" list="prompt-dl">
    <datalist id="prompt-dl">${suggestions.map(x => `<option value="${esc(x)}">`).join('')}</datalist>
    <div class="actions"><button class="btn" data-x="cancel">Cancel</button><button class="btn primary" data-x="ok">${esc(ok)}</button></div>`);
  const input = $('input', m.el);
  setTimeout(() => { input.focus(); input.select(); }, 20);
  const submit = () => { const v = input.value.trim(); if (v) m.close(v); };
  input.addEventListener('keydown', e => { if (e.key === 'Enter') submit(); });
  m.el.addEventListener('click', e => {
    const x = e.target.closest('[data-x]')?.dataset.x;
    if (x === 'ok') submit(); else if (x === 'cancel') m.close(null);
  });
  return m.done;
}

function confirmDlg(title, text, { ok = 'OK', danger = false } = {}) {
  const m = modal(`<h3>${esc(title)}</h3><p>${text}</p>
    <div class="actions"><button class="btn" data-x="cancel">Cancel</button>
    <button class="btn ${danger ? 'danger' : 'primary'}" data-x="ok">${esc(ok)}</button></div>`);
  setTimeout(() => $('[data-x=ok]', m.el).focus(), 20);
  m.el.addEventListener('click', e => {
    const x = e.target.closest('[data-x]')?.dataset.x;
    if (x) m.close(x === 'ok');
  });
  m.el.addEventListener('keydown', e => { if (e.key === 'Enter') m.close(true); });
  return m.done.then(v => !!v);
}

async function pickAlbum(title) {
  await loadAlbums();
  const m = modal(`<h3>${esc(title)}</h3>
    <div class="pick-list">
      <div class="item" data-new="1"><div class="ph">${ico('plus')}</div><b>New Album…</b></div>
      ${state.albums.map(a => `<div class="item" data-id="${a.id}">
        ${a.cover ? `<img src="/thumb/${a.cover}">` : `<div class="ph">${ico('album')}</div>`}
        <b>${esc(a.name)}</b><span>${a.n}</span></div>`).join('')}
    </div>
    <div class="actions"><button class="btn" data-x="cancel">Cancel</button></div>`);
  m.el.addEventListener('click', e => {
    if (e.target.closest('[data-x=cancel]')) return m.close(null);
    const it = e.target.closest('.item');
    if (it) m.close(it.dataset.new ? 'new' : +it.dataset.id);
  });
  const choice = await m.done;
  if (choice !== 'new') return choice;
  const name = await promptText('New Album', { ok: 'Create', placeholder: 'Album name' });
  if (!name) return null;
  const a = await api('/api/albums', { body: { name } });
  await loadAlbums();
  return a.id;
}

async function pickFolder(title, okLabel = 'Move Here') {
  const tree = await api('/api/folders');
  if (!tree.length) { toast('Add a library folder in Settings first'); return null; }
  const flat = [];
  const walk = (n, depth) => { flat.push({ ...n, depth }); n.children.forEach(c => walk(c, depth + 1)); };
  tree.forEach(n => walk(n, 0));
  let chosen = state.route.name === 'folders' ? state.viewCtx.folder : null;
  const m = modal(`<h3>${esc(title)}</h3><p>Files are moved on disk, inside your library folders.</p>
    <div class="pick-list" style="max-height:46vh">${flat.map(f => `
      <div class="item${f.path === chosen ? ' on' : ''}" data-path="${esc(f.path)}" style="padding-left:${8 + f.depth * 18}px">
        ${ico('folder')}<b style="font-weight:500">${esc(f.name)}</b><span>${f.count || ''}</span></div>`).join('')}
    </div>
    <div class="actions" style="justify-content:space-between">
      <button class="btn" data-x="new">${ico('folderAdd')}New Folder</button>
      <span><button class="btn" data-x="cancel">Cancel</button> <button class="btn primary" data-x="ok" ${chosen ? '' : 'disabled'}>${esc(okLabel)}</button></span>
    </div>`, { wide: true });
  hydrateIcons(m.el);
  const okBtn = $('[data-x=ok]', m.el);
  m.el.addEventListener('click', async e => {
    const it = e.target.closest('.item');
    if (it) {
      $$('.item.on', m.el).forEach(x => x.classList.remove('on'));
      it.classList.add('on');
      chosen = it.dataset.path;
      okBtn.disabled = false;
      return;
    }
    const x = e.target.closest('[data-x]')?.dataset.x;
    if (x === 'cancel') m.close(null);
    if (x === 'ok' && chosen) m.close(chosen);
    if (x === 'new') {
      const parent = chosen || flat[0].path;
      const name = await promptText(`New folder in “${parent.split('\\').pop()}”`, { ok: 'Create', placeholder: 'Folder name' });
      if (!name) return;
      try {
        const r = await api('/api/folders', { body: { parent, name } });
        m.close(r.path);
      } catch (err) { toast(err.message); }
    }
  });
  m.el.addEventListener('dblclick', e => { const it = e.target.closest('.item'); if (it) m.close(it.dataset.path); });
  return m.done;
}

// ======================================================================= actions
async function addToAlbumFlow(ids) {
  const aid = await pickAlbum(`Add ${plural(ids.length, 'item')} to Album`);
  if (!aid) return;
  await api(`/api/albums/${aid}/add`, { body: { ids } });
  await loadAlbums();
  const a = state.albums.find(a => a.id === aid);
  toast(`Added to “${a?.name}”`);
  clearSelection();
}

async function moveFlow(ids) {
  const folder = await pickFolder(`Move ${plural(ids.length, 'item')} to Folder`);
  if (folder) await doMove(ids, folder);
}

async function doMove(ids, folder) {
  try {
    const r = await api('/api/photos/move', { body: { ids, folder } });
    const name = folder.split('\\').pop();
    toast(r.errors.length ? `Moved ${r.moved}, ${r.errors.length} failed: ${r.errors[0]}` : `Moved to “${name}”`);
    clearSelection();
    if (state.route.name === 'folders') render({ keepScroll: true });
  } catch (e) { toast(e.message); }
}

async function deleteFlow(ids, { fromViewer = false } = {}) {
  const ok = await confirmDlg(`Delete ${plural(ids.length, 'item')}?`,
    'The files will be moved to the Windows Recycle Bin. You can restore them from there.', { ok: 'Delete', danger: true });
  if (!ok) return false;
  const r = await api('/api/photos/delete', { body: { ids } });
  toast(r.errors.length ? `Deleted ${r.deleted}, some failed: ${r.errors[0]}` : `Moved ${plural(ids.length, 'item')} to the Recycle Bin`);
  const gone = new Set(ids);
  state.photos = state.photos.filter(p => !gone.has(p.id));
  clearSelection();
  loadAlbums();
  if (!fromViewer) render({ keepScroll: true });
  return true;
}

// ======================================================================= sidebar albums
async function loadAlbums() {
  state.albums = await api('/api/albums');
  $('#album-nav').innerHTML = state.albums.map(a => `
    <a href="#/album/${a.id}" data-nav="album-${a.id}" data-drop-album="${a.id}" title="${esc(a.name)}">
      ${a.cover ? `<img class="album-thumb" src="/thumb/${a.cover}">` : `<i data-icon="album"></i>`}
      <span style="overflow:hidden;text-overflow:ellipsis">${esc(a.name)}</span><span class="count">${a.n || ''}</span></a>`).join('')
    + `<a href="#/albums" data-nav="albums">${ico('library')}All Albums</a>`;
  hydrateIcons($('#album-nav'));
  const r = state.route;
  if (r) $$('#album-nav [data-nav]').forEach(a => a.classList.toggle('active',
    (r.name === 'album' && a.dataset.nav === 'album-' + r.arg) || (r.name === 'albums' && a.dataset.nav === 'albums')));
}

$('#new-album-btn').addEventListener('click', async () => {
  const name = await promptText('New Album', { ok: 'Create', placeholder: 'Album name' });
  if (!name) return;
  const a = await api('/api/albums', { body: { name } });
  if (state.sel.size) {
    await api(`/api/albums/${a.id}/add`, { body: { ids: [...state.sel] } });
    toast(`Created “${name}” with ${plural(state.sel.size, 'item')}`);
    clearSelection();
  }
  await loadAlbums();
  go(`#/album/${a.id}`);
});

// ======================================================================= views
function noLibrary() {
  return emptyState('photo', 'Welcome to Photos',
    'Choose the folders on this PC where your iPhone photos are. They stay where they are: this app only reads them, builds a fast index and lets you organize.',
    `<button class="btn primary" onclick="location.hash='#/settings'">${ico('folderAdd')}Add Photo Folder</button>`);
}

function processingNote() {
  const s = state.status;
  if (!s?.busy) return '';
  return `<span style="color:var(--text-3)"> · indexing…</span>`;
}

async function viewLibrary(r, stale) {
  setTitle('Library');
  const seg = r.params.get('seg') || localStorage.getItem('seg') || 'all';
  localStorage.setItem('seg', seg);
  $('#tb-center').innerHTML = `<div class="segmented">${['years', 'months', 'all'].map(s =>
    `<button class="${s === seg ? 'on' : ''}" data-seg="${s}">${{ years: 'Years', months: 'Months', all: 'All Photos' }[s]}</button>`).join('')}</div>`;
  $('#tb-center').onclick = e => { const b = e.target.closest('[data-seg]'); if (b) go(`#/library?seg=${b.dataset.seg}`); };

  if (!state.status?.roots?.length) { setGridControls(false); content.innerHTML = noLibrary(); return; }

  if (seg === 'years') {
    setGridControls(false);
    const years = await api('/api/years');
    if (stale()) return;
    $('#view-sub').textContent = plural(years.length, 'year');
    content.innerHTML = `<div class="pad"><div class="cards big">${years.map(y => `
      <div class="card" onclick="location.hash='#/library?seg=months&year=${y.year}'">
        <div class="cover">${y.cover ? `<img src="/preview/${y.cover}" loading="lazy">` : ''}
          <div class="overlay"><b>${y.year}</b><span>${plural(y.n, 'item')}</span></div></div></div>`).join('')}</div></div>`;
    return;
  }
  if (seg === 'months') {
    setGridControls(false);
    const year = r.params.get('year');
    const months = await api('/api/months' + (year ? `?year=${year}` : ''));
    if (stale()) return;
    $('#view-sub').innerHTML = year ? `${year} · <a href="#/library?seg=months" style="color:var(--accent)">Show all years</a>` : '';
    let html = '', lastYear = null;
    for (const m of months) {
      if (m.year !== lastYear) {
        if (lastYear !== null) html += '</div>';
        html += `<div class="section-title">${m.year}</div><div class="cards">`;
        lastYear = m.year;
      }
      html += `<div class="card" onclick="location.hash='#/library?seg=all&m=${m.year}-${String(m.month).padStart(2, '0')}'">
        <div class="cover">${m.cover ? `<img src="/preview/${m.cover}" loading="lazy">` : ''}
        <div class="overlay"><b>${MONTHS[m.month - 1]}</b><span>${esc(m.place || '')}${m.place ? ' · ' : ''}${plural(m.n, 'item')}</span></div></div></div>`;
    }
    content.innerHTML = `<div class="pad">${html}${lastYear !== null ? '</div>' : ''}</div>`;
    return;
  }
  const photos = await api('/api/photos');
  if (stale()) return;
  $('#view-sub').innerHTML = countLabel(photos) + processingNote();
  renderGrid(content, photos, {
    empty: state.status?.busy ? emptyState('refresh', 'Importing…', 'Your photos will appear here in a moment.') : noLibrary(),
  });
  const m = r.params.get('m');
  if (m) {
    const sec = content.querySelector(`.day[data-month="${m}"]`);
    if (sec) requestAnimationFrame(() => { content.scrollTop = sec.offsetTop; });
  }
}

async function simpleGridView(title, url, emptyTitle, emptyText, icon) {
  setTitle(title);
  const photos = await api(url);
  $('#view-sub').textContent = countLabel(photos);
  renderGrid(content, photos, { empty: emptyState(icon, emptyTitle, emptyText) });
}
function viewFavorites() {
  return simpleGridView('Favorites', '/api/photos?favorites=1', 'No Favorites',
    'Click the heart on any photo, or select photos and choose <b>Favorite</b>.', 'heart');
}
function viewVideos() {
  return simpleGridView('Videos', '/api/photos?videos=1', 'No Videos', 'Videos in your library folders show up here.', 'video');
}
function viewLive() {
  return simpleGridView('Live Photos', '/api/photos?live=1', 'No Live Photos',
    'Live Photos appear when a photo and its short video (e.g. IMG_1234.HEIC + IMG_1234.MOV) are in the same folder.', 'live');
}

// ---------------------------------------------------------------- places
let placesMap;
const tiles = () => L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>', maxZoom: 19,
  className: 'map-tiles',
});
async function viewPlaces(r, stale) {
  setTitle('Places');
  setGridControls(false);
  const [points, places, all] = await Promise.all([api('/api/geo'), api('/api/places'), api('/api/photos')]);
  if (stale()) return;
  $('#view-sub').textContent = `${plural(points.length, 'item')} with location`;
  if (!points.length) {
    content.innerHTML = emptyState('pin', 'No Places Yet', 'Photos taken with Location Services on will appear on the map.');
    return;
  }
  const countries = {};
  places.forEach(p => { (countries[p.country] ||= { n: 0, cover: p.cover, cities: [] }).n += p.n; countries[p.country].cities.push(p); });
  const cityCards = places.slice(0, 60).map(p => `
    <div class="card" data-place="${esc(JSON.stringify({ city: p.city, region: p.region, country: p.country }))}">
      <div class="cover"><img src="/thumb/${p.cover}" loading="lazy"></div>
      <div class="label"><b>${esc(p.city || p.region)}</b><span>${esc(p.region && p.region !== p.city ? p.region + ', ' : '')}${esc(p.country)} · ${p.n}</span></div></div>`).join('');
  content.innerHTML = `<div id="map"></div><div class="pad">
    <div class="section-title">Countries</div>
    <div class="place-chips">${Object.entries(countries).sort((a, b) => b[1].n - a[1].n).map(([c, v]) => `
      <div class="chip" data-place="${esc(JSON.stringify({ country: c }))}"><img src="/thumb/${v.cover}"><b>${esc(c)}</b><span>${v.n}</span></div>`).join('')}</div>
    <div class="section-title">Cities <span>${places.length}</span></div>
    <div class="cards small">${cityCards}</div></div>`;
  content.onclick = e => {
    const el = e.target.closest('[data-place]');
    if (el) { const q = new URLSearchParams(Object.entries(JSON.parse(el.dataset.place)).filter(([, v]) => v)); go(`#/place?${q}`); }
  };

  const byId = new Map(all.map(p => [p.id, p]));
  placesMap?.remove();
  placesMap = L.map('map', { zoomControl: true, worldCopyJump: true });
  tiles().addTo(placesMap);
  const pin = (id, n) => L.divIcon({ className: '', iconSize: [52, 52], iconAnchor: [26, 26],
    html: `<div class="map-pin"><img src="/thumb/${id}">${n > 1 ? `<em>${n}</em>` : ''}</div>` });
  const cluster = L.markerClusterGroup({
    showCoverageOnHover: false, maxClusterRadius: 70, spiderfyOnMaxZoom: true,
    iconCreateFunction: c => pin(c.getAllChildMarkers()[0].options.pid, c.getChildCount()),
  });
  const list = points.map(([id]) => byId.get(id)).filter(Boolean);
  points.forEach(([id, lat, lon], i) => {
    const m = L.marker([lat, lon], { icon: pin(id, 1), pid: id });
    m.on('click', () => openViewer(list, list.findIndex(p => p.id === id)));
    cluster.addLayer(m);
  });
  placesMap.addLayer(cluster);
  placesMap.fitBounds(cluster.getBounds(), { padding: [40, 40], maxZoom: 13 });
}

async function viewPlace(r) {
  const p = Object.fromEntries(r.params);
  const title = p.city || p.region || p.country || 'Place';
  setTitle(title);
  const photos = await api('/api/photos?' + new URLSearchParams(p));
  $('#view-sub').textContent = [p.city ? p.region : null, p.city || p.region ? p.country : null].filter(Boolean).join(', ') + ' · ' + countLabel(photos);
  renderGrid(content, photos);
}

// ---------------------------------------------------------------- albums
async function viewAlbums() {
  setTitle('Albums');
  setGridControls(false);
  await loadAlbums();
  $('#view-sub').textContent = plural(state.albums.length, 'album');
  content.innerHTML = `<div class="pad"><div class="cards small">
    <div class="card new-card" id="new-album-card"><div class="cover">${ico('plus')}</div><div class="label"><b>New Album</b></div></div>
    ${state.albums.map(a => `<div class="card" data-drop-album="${a.id}" onclick="location.hash='#/album/${a.id}'">
      <div class="cover">${a.cover ? `<img src="/thumb/${a.cover}" loading="lazy">` : `<div class="placeholder">${ico('album')}</div>`}</div>
      <div class="label"><b>${esc(a.name)}</b><span>${a.n}</span></div></div>`).join('')}</div>
    <p style="color:var(--text-2);margin-top:28px">Albums don't move or copy files: a photo can be in many albums. To organize files on disk, use <a href="#/folders" style="color:var(--accent)">Folders</a>.</p></div>`;
  $('#new-album-card').onclick = () => $('#new-album-btn').click();
}

async function viewAlbum(r, stale) {
  const id = +r.arg;
  if (!state.albums.length) await loadAlbums();
  const album = state.albums.find(a => a.id === id);
  if (!album) { content.innerHTML = emptyState('album', 'Album not found', ''); setTitle('Album'); return; }
  setTitle(album.name);
  state.viewCtx.album = id;
  $('#tb-center').innerHTML = `<button class="btn" id="rename-album">${ico('edit')}Rename</button>
    <button class="btn" id="delete-album">${ico('trash')}Delete Album</button>`;
  $('#rename-album').onclick = async () => {
    const name = await promptText('Rename Album', { value: album.name, ok: 'Rename' });
    if (!name) return;
    await api(`/api/albums/${id}`, { method: 'PATCH', body: { name } });
    await loadAlbums(); render({ keepScroll: true });
  };
  $('#delete-album').onclick = async () => {
    if (!await confirmDlg(`Delete “${album.name}”?`, 'Only the album is deleted. The photos stay in your library.', { ok: 'Delete Album', danger: true })) return;
    await api(`/api/albums/${id}`, { method: 'DELETE' });
    await loadAlbums();
    go('#/albums');
  };
  const photos = await api(`/api/photos?album=${id}`);
  if (stale()) return;
  $('#view-sub').textContent = countLabel(photos);
  renderGrid(content, photos, {
    group: 'none',
    empty: emptyState('album', 'This album is empty', 'Select photos anywhere and choose <b>Add to Album</b>, or drag photos onto the album in the sidebar.'),
  });
}

// ---------------------------------------------------------------- folders
const openFolders = new Set(JSON.parse(localStorage.getItem('openFolders') || '[]'));
async function viewFolders(r, stale) {
  setTitle('Folders');
  const tree = await api('/api/folders');
  if (stale()) return;
  if (!tree.length) { setGridControls(false); content.innerHTML = noLibrary(); return; }
  const folder = r.params.get('path') || tree[0].path;
  const recursive = r.params.get('all') === '1';
  state.viewCtx.folder = folder;
  // auto-expand ancestors of the current folder
  tree.forEach(function expand(n) { if (folder.toLowerCase().startsWith(n.path.toLowerCase() + '\\')) { openFolders.add(n.path); n.children.forEach(expand); } });

  let current = null;
  const nodeHtml = n => {
    if (n.path === folder) current = n;
    const open = openFolders.has(n.path) || tree.includes(n);
    return `<div class="tree-node"><div class="row${n.path === folder ? ' active' : ''}" data-path="${esc(n.path)}" data-drop-folder="${esc(n.path)}">
      <span class="tw ${n.children.length ? (open ? 'open' : '') : 'none'}" data-toggle="1">${svg('chevR')}</span>
      <i class="fi" data-icon="folder"></i><span class="nm">${esc(n.name)}</span><span class="ct">${n.total || ''}</span></div>
      ${n.children.length && open ? `<div class="tree-children">${n.children.map(nodeHtml).join('')}</div>` : ''}</div>`;
  };
  const treeHtml = tree.map(nodeHtml).join('');
  const photos = await api(`/api/photos?folder=${encodeURIComponent(folder)}${recursive ? '&recursive=1' : ''}`);
  if (stale()) return;
  setTitle(current?.name || folder.split('\\').pop(), '');
  $('#view-sub').textContent = countLabel(photos);
  $('#tb-center').innerHTML = `<button class="btn" id="new-folder">${ico('folderAdd')}New Folder</button>
    <button class="btn${recursive ? ' active' : ''}" id="toggle-rec" title="Also show photos inside subfolders">Include Subfolders</button>`;

  const subs = (current?.children || []).map(c => `<div class="subfolder" data-path="${esc(c.path)}" data-drop-folder="${esc(c.path)}">
    ${ico('folder')}<b style="font-weight:500">${esc(c.name)}</b><span>${c.total}</span></div>`).join('');
  content.innerHTML = `<div class="folders-layout"><div class="tree">${treeHtml}</div><div class="folder-main" id="folder-main"></div></div>`;
  const main = $('#folder-main');
  renderGrid(main, photos, {
    before: `<div class="folder-bar"><div class="crumbs" title="${esc(folder)}">${esc(folder)}</div></div>${subs ? `<div class="subfolders">${subs}</div>` : ''}`,
    empty: `<div class="empty" style="min-height:30vh"><p>No photos directly in this folder.${current?.children.length ? ' Open a subfolder, or turn on <b>Include Subfolders</b>.' : ''}<br>Drag photos onto any folder to move them there.</p></div>`,
  });

  $('#toggle-rec').onclick = () => go(`#/folders?path=${encodeURIComponent(folder)}${recursive ? '' : '&all=1'}`);
  $('#new-folder').onclick = async () => {
    const name = await promptText(`New folder in “${folder.split('\\').pop()}”`, { ok: 'Create', placeholder: 'Folder name' });
    if (!name) return;
    try {
      await api('/api/folders', { body: { parent: folder, name } });
      openFolders.add(folder); localStorage.setItem('openFolders', JSON.stringify([...openFolders]));
      toast(`Created “${name}”`);
      render({ keepScroll: true });
    } catch (e) { toast(e.message); }
  };
  $('.tree', content).onclick = e => {
    const row = e.target.closest('.row');
    if (!row) return;
    const p = row.dataset.path;
    if (e.target.closest('[data-toggle]')) {
      openFolders.has(p) ? openFolders.delete(p) : openFolders.add(p);
      localStorage.setItem('openFolders', JSON.stringify([...openFolders]));
      render({ keepScroll: true });
    } else go(`#/folders?path=${encodeURIComponent(p)}`);
  };
  main.addEventListener('click', e => {
    const sf = e.target.closest('.subfolder');
    if (sf) go(`#/folders?path=${encodeURIComponent(sf.dataset.path)}`);
  });
}

// ---------------------------------------------------------------- search
const searchBox = $('#search');
let searchTimer;
searchBox.addEventListener('input', () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    const q = searchBox.value.trim();
    const target = q ? `#/search?q=${encodeURIComponent(q)}` : '#/search';
    if (state.route?.name === 'search') { history.replaceState(null, '', target); render(); } else go(target);
  }, 400);
});
searchBox.addEventListener('keydown', e => {
  if (e.key === 'Enter') { clearTimeout(searchTimer); go(`#/search?q=${encodeURIComponent(searchBox.value.trim())}`, state.route?.name === 'search'); }
  if (e.key === 'Escape') { searchBox.value = ''; searchBox.blur(); }
});
searchBox.addEventListener('focus', () => { if (!searchBox.value && state.route?.name !== 'search') go('#/search'); });

const IDEAS = ['Beach', 'Food', 'Dog', 'Cat', 'Sunset', 'Mountains', 'Snow', 'Car', 'Flowers', 'Pool', 'Selfie', 'Birthday cake', 'Screenshot', 'Document', 'City at night', 'Christmas tree'];

async function viewSearch(r, stale) {
  const q = r.params.get('q') || '';
  if (document.activeElement !== searchBox) searchBox.value = q;
  setTitle(q ? 'Search' : 'Search');
  if (!q) {
    setGridControls(false);
    const s = await api('/api/suggest');
    if (stale()) return;
    const chip = (label, query = label) => `<span class="chip plain" data-q="${esc(query)}">${esc(label)}</span>`;
    content.innerHTML = `<div class="suggest">
      ${s.places.length ? `<div class="group"><h3>Places</h3><div class="place-chips">${s.places.map(p => chip(p)).join('')}</div></div>` : ''}
      ${s.years.length ? `<div class="group"><h3>Years</h3><div class="place-chips">${s.years.map(y => chip(String(y))).join('')}</div></div>` : ''}
      <div class="group"><h3>Search by what's in the photo</h3><div class="place-chips">${IDEAS.map(i => chip(i, i.toLowerCase())).join('')}</div></div>
      <p style="color:var(--text-2)">Combine anything: <i>“dog beach 2024”</i>, <i>“videos Lisbon”</i>, <i>“sunset august”</i>, <i>“favorites porto”</i>, <i>“IMG_1234”</i>. Words in Portuguese work too (<i>gato, praia, piscina</i>).</p></div>`;
    content.onclick = e => { const c = e.target.closest('[data-q]'); if (c) go(`#/search?q=${encodeURIComponent(c.dataset.q)}`); };
    return;
  }
  content.onclick = null;
  content.innerHTML = `<div class="empty" style="min-height:30vh"><p>Searching…</p></div>`;
  const res = await api('/api/search?q=' + encodeURIComponent(q));
  if (stale()) return;
  const st = state.status;
  const pendingAi = st && st.counts.total && st.counts.embedded < st.counts.total;
  $('#view-sub').textContent = `${plural(res.photos.length, 'result')}`;
  const head = `<div class="search-head"><span class="lbl">Results for</span>${res.chips.map(c => `<span class="qchip">${esc(c)}</span>`).join('')}
    ${pendingAi && res.semantic ? `<span style="color:var(--text-3);font-size:12px;margin-left:8px">Still analyzing ${(st.counts.total - st.counts.embedded).toLocaleString()} photos: results will improve.</span>` : ''}</div>`;
  renderGrid(content, res.photos, {
    group: res.semantic ? 'none' : 'day',
    before: head,
    empty: emptyState('search', 'No Results', `Nothing found for “${esc(q)}”. Try a different word, a place, or a year.`),
  });
}

// ---------------------------------------------------------------- settings
async function viewSettings(r, stale) {
  setTitle('Settings');
  setGridControls(false);
  const [st, errs] = await Promise.all([api('/api/status'), api('/api/errors')]);
  if (stale()) return;
  state.status = st;
  const c = st.counts;
  content.innerHTML = `<div class="pad settings">
    <h2>Library</h2>
    <div class="stats">
      <div class="stat"><b>${(c.photos || 0).toLocaleString()}</b><span>Photos</span></div>
      <div class="stat"><b>${(c.videos || 0).toLocaleString()}</b><span>Videos</span></div>
      <div class="stat"><b>${(c.embedded || 0).toLocaleString()}</b><span>Analyzed for search</span></div>
      <div class="stat"><b>${(c.errors || 0).toLocaleString()}</b><span>Unreadable files</span></div>
    </div>
    <h2>Photo folders</h2>
    <p>The app scans these folders (and all subfolders) for photos and videos. Your files are never modified unless you move or delete them in the app.</p>
    <div class="panel">${st.roots.length ? st.roots.map((p, i) => `<div class="row">${ico('folder')}<span class="grow" title="${esc(p)}">${esc(p)}</span>
      <button class="btn" data-remove="${i}">Remove</button></div>`).join('') : '<div class="row"><span class="grow" style="color:var(--text-2)">No folders yet</span></div>'}</div>
    <div class="add-root">
      <input type="text" id="root-input" placeholder="Paste a folder path, e.g. C:\\Users\\you\\Pictures\\iPhone">
      <button class="btn" id="browse-root">${ico('folder')}Browse…</button>
      <button class="btn primary" id="add-root">Add</button>
    </div>
    <h2>Indexing</h2>
    <p>New, changed and deleted files are picked up when the app starts or when you rescan.</p>
    <button class="btn" id="rescan">${ico('refresh')}Rescan Library Now</button>
    ${errs.length ? `<h2>Files that couldn't be read</h2><div class="panel err-list">${errs.map(e => `<div><b>${esc(e.path)}</b><br>${esc(e.error)}</div>`).join('')}</div>` : ''}
    <h2>Privacy</h2>
    <p>Everything runs on this PC: thumbnails, places and the AI that understands photo content. The only thing loaded from the internet is the map background in Places.</p>
  </div>`;
  const saveRoots = async roots => {
    try { await api('/api/settings/roots', { body: { roots } }); toast('Library folders updated, scanning…'); await pollStatus(); render(); }
    catch (e) { toast(e.message); }
  };
  $('#add-root').onclick = () => { const v = $('#root-input').value.trim(); if (v) saveRoots([...st.roots, v]); };
  $('#root-input').onkeydown = e => { if (e.key === 'Enter') $('#add-root').click(); };
  $('#browse-root').onclick = async () => {
    const r = await api('/api/pick-folder', { body: {} });
    if (r.path) $('#root-input').value = r.path;
  };
  content.onclick = async e => {
    const b = e.target.closest('[data-remove]');
    if (!b) return;
    const path = st.roots[+b.dataset.remove];
    if (await confirmDlg('Remove folder from library?', `<b>${esc(path)}</b><br><br>Files on disk are not touched, but these photos disappear from the app, including from albums.`, { ok: 'Remove', danger: true }))
      saveRoots(st.roots.filter(x => x !== path));
  };
  $('#rescan').onclick = async () => { await api('/api/rescan', { body: {} }); toast('Rescanning…'); pollStatus(); };
}

// ---------------------------------------------------------------- people
const peopleWord = n => `${n.toLocaleString()} ${n === 1 ? 'person' : 'people'}`;

async function viewPeople(r, stale) {
  const showHidden = r.params.get('hidden') === '1';
  setTitle(showHidden ? 'Hidden People' : 'People');
  setGridControls(false);
  const res = await api('/api/people' + (showHidden ? '?hidden=1' : ''));
  if (stale()) return;
  const list = res.people;
  $('#view-sub').textContent = peopleWord(list.length);
  const st = state.status;
  if (!list.length) {
    content.innerHTML = emptyState('people', showHidden ? 'No Hidden People' : 'No People Yet',
      st?.indexer.state === 'faces' ? 'Looking for faces in your photos… People appear here as they are found.'
        : 'Someone appears here once their face is found in at least 3 photos.');
    return;
  }
  const named = list.filter(p => p.name), unnamed = list.filter(p => !p.name);
  const card = p => `<a class="person-card" href="#/person/${p.id}">
      <div class="face-circle"><img src="/face/${p.cover}" loading="lazy"></div>
      <b>${p.name ? esc(p.name) : '<span class="add-name">Add Name</span>'}</b><span>${plural(p.n, 'photo')}</span></a>`;
  content.innerHTML = `<div class="pad">
    ${named.length ? `<div class="people-grid big">${named.map(card).join('')}</div>` : ''}
    ${unnamed.length ? `${named.length ? '<div class="section-title">Others</div>' : ''}<div class="people-grid">${unnamed.map(card).join('')}</div>` : ''}
    <p style="margin-top:30px;color:var(--text-2)">
      ${showHidden ? '<a href="#/people" style="color:var(--accent)">Back to People</a>'
        : res.hidden_count ? `<a href="#/people?hidden=1" style="color:var(--accent)">Show ${peopleWord(res.hidden_count)} you hid</a>` : ''}
    </p></div>`;
}

async function viewPerson(r, stale) {
  const id = +r.arg;
  const review = r.params.get('review') === '1';
  let person;
  try { person = await api(`/api/people/${id}`); } catch { setTitle('Person'); content.innerHTML = emptyState('person', 'Person not found', ''); return; }
  if (stale()) return;
  setTitle(person.name || 'Unnamed Person');
  state.viewCtx.person = id;
  const [vis, hid] = await Promise.all([api('/api/people'), api('/api/people?hidden=1')]);
  const others = vis.people.concat(hid.people).filter(p => p.id !== id);
  $('#tb-center').innerHTML = `
    <button class="btn${person.name ? '' : ' primary'}" id="p-name">${ico('edit')}${person.name ? 'Rename' : 'Add Name'}</button>
    <button class="btn" id="p-merge">${ico('merge')}Merge…</button>
    <button class="btn${review ? ' active' : ''}" id="p-review">${ico('person')}${review ? 'Done Reviewing' : 'Review Faces'}</button>
    <button class="btn" id="p-hide">${ico('eyeOff')}${person.hidden ? 'Unhide' : 'Hide'}</button>`;
  $('#p-name').onclick = async () => {
    const name = await promptText(person.name ? 'Rename Person' : 'Who is this?', {
      value: person.name || '', ok: 'Save', placeholder: 'Name',
      suggestions: others.filter(p => p.name).map(p => p.name),
      text: 'Typing the name of someone who already exists combines them into one person.',
    });
    if (!name) return;
    const res = await api(`/api/people/${id}`, { method: 'PATCH', body: { name } });
    if (res.merged_into) { toast(`Combined with “${name}”`); go(`#/person/${res.merged_into}`); }
    else { toast('Saved'); render({ keepScroll: true }); }
  };
  $('#p-merge').onclick = async () => {
    const into = await pickPerson('Merge with…', others, 'Pick the same person. Their photos will be combined.');
    if (!into) return;
    await api(`/api/people/${id}/merge`, { body: { into } });
    toast('People merged');
    go(`#/person/${into}`);
  };
  $('#p-review').onclick = () => go(`#/person/${id}${review ? '' : '?review=1'}`);
  $('#p-hide').onclick = async () => {
    await api(`/api/people/${id}`, { method: 'PATCH', body: { hidden: !person.hidden } });
    toast(person.hidden ? 'Person is visible again' : 'Person hidden from People');
    go(person.hidden ? `#/person/${id}` : '#/people');
  };

  if (review) {
    setGridControls(false);
    $('#view-sub').textContent = `${plural(person.faces.length, 'face')} · select any that are not ${person.name || 'this person'}`;
    const sel = new Set();
    content.innerHTML = `<div class="pad">
      <div class="review-bar"><span id="rv-count">Click faces to select them</span>
        <button class="btn" id="rv-move" disabled>${ico('person')}Move to Another Person…</button>
        <button class="btn danger" id="rv-not" disabled>Not ${esc(person.name || 'This Person')}</button>
        <button class="btn" id="rv-cover" disabled>${ico('star')}Use as Key Photo</button></div>
      <div class="face-grid">${person.faces.map(f => `<div class="face-tile" data-face="${f.id}"><img src="/face/${f.id}" loading="lazy"><span class="check">${ico('check')}</span></div>`).join('')}</div></div>`;
    const upd = () => {
      $('#rv-count').textContent = sel.size ? `${sel.size} selected` : 'Click faces to select them';
      $('#rv-move').disabled = $('#rv-not').disabled = !sel.size;
      $('#rv-cover').disabled = sel.size !== 1;
    };
    content.onclick = e => {
      const t = e.target.closest('.face-tile');
      if (!t) return;
      const fid = +t.dataset.face;
      sel.has(fid) ? sel.delete(fid) : sel.add(fid);
      t.classList.toggle('sel', sel.has(fid));
      upd();
    };
    $('#rv-not').onclick = async () => {
      await api('/api/faces/assign', { body: { ids: [...sel], person_id: null } });
      toast(`Removed ${plural(sel.size, 'face')}`);
      render();
    };
    $('#rv-move').onclick = async () => {
      const target = await pickPerson('Move faces to…', others, '', true);
      if (!target) return;
      await api('/api/faces/assign', { body: typeof target === 'string' ? { ids: [...sel], name: target } : { ids: [...sel], person_id: target } });
      toast(`Moved ${plural(sel.size, 'face')}`);
      render();
    };
    $('#rv-cover').onclick = async () => {
      await api(`/api/people/${id}`, { method: 'PATCH', body: { cover_face_id: [...sel][0] } });
      toast('Key photo updated');
      render();
    };
    return;
  }
  content.onclick = null;
  const photos = await api(`/api/photos?person=${id}`);
  if (stale()) return;
  $('#view-sub').textContent = countLabel(photos);
  renderGrid(content, photos);
}

/** Modal listing people; resolves to a person id, or a new name (string) when allowNew. */
async function pickPerson(title, people, text = '', allowNew = false) {
  const m = modal(`<h3>${esc(title)}</h3>${text ? `<p>${esc(text)}</p>` : ''}
    <div class="pick-list" style="max-height:50vh">
      ${allowNew ? `<div class="item" data-new="1"><div class="ph">${ico('plus')}</div><b>New Person…</b></div>` : ''}
      ${people.map(p => `<div class="item" data-id="${p.id}"><img src="/face/${p.cover}" style="border-radius:50%">
        <b>${p.name ? esc(p.name) : '<i style="color:var(--text-3);font-weight:400">Unnamed</i>'}</b><span>${p.n}</span></div>`).join('')}
      ${!people.length && !allowNew ? '<p>No other people yet.</p>' : ''}
    </div><div class="actions"><button class="btn" data-x="cancel">Cancel</button></div>`, { wide: true });
  m.el.addEventListener('click', e => {
    if (e.target.closest('[data-x=cancel]')) return m.close(null);
    const it = e.target.closest('.item');
    if (it) m.close(it.dataset.new ? 'new' : +it.dataset.id);
  });
  const v = await m.done;
  if (v !== 'new') return v;
  return promptText('New Person', { ok: 'Create', placeholder: 'Name' });
}

// ---------------------------------------------------------------- duplicates
async function updateDupCount() {
  try {
    const d = await api('/api/duplicates');
    $('#dup-count').textContent = d.groups.length || '';
    return d;
  } catch { return null; }
}

async function viewDuplicates(r, stale) {
  setTitle('Duplicates');
  setGridControls(false);
  content.onclick = content.ondblclick = null;
  content.innerHTML = `<div class="empty" style="min-height:30vh"><p>Looking for duplicates…</p></div>`;
  const d = await updateDupCount();
  if (stale() || !d) return;
  const groups = d.groups;
  const keep = groups.map(() => 0);   // index of the copy to keep in each group (best one first)
  const summary = () => {
    const live = groups.map((g, gi) => [g, gi]).filter(([g]) => g);
    const bytes = live.reduce((s, [g, gi]) => s + g.items.reduce((a, it, i) => a + (i === keep[gi] ? 0 : it.size || 0), 0), 0);
    $('#view-sub').textContent = live.length ? `${plural(live.length, 'group')} · ${fmtSize(bytes)} can be freed` : '';
    $('#dup-count').textContent = live.length || '';
    if (!live.length) {
      $('#tb-center').innerHTML = '';
      content.innerHTML = emptyState('duplicate', 'No Duplicates', 'Exact copies, and the same photo saved in a different size or format, show up here.');
      hydrateIcons(content);
    }
    return live.length;
  };
  if (!summary()) return;
  $('#tb-center').innerHTML = `<button class="btn primary" id="merge-all">${ico('merge')}Merge All</button>`;
  const asCompact = it => ({ id: it.id, t: it.taken_at, v: it.kind === 'video' ? 1 : 0, d: it.duration, f: it.favorite, p: '' });
  const itemHtml = (it, i, gi) => `<div class="dup-item${i === keep[gi] ? ' keep' : ''}" data-g="${gi}" data-i="${i}" title="Click to keep this copy · double-click to view">
      <div class="dup-img"><img src="/thumb/${it.id}" loading="lazy">${i === keep[gi] ? '<span class="keep-badge">Keep</span>' : ''}</div>
      <div class="dup-meta"><b>${esc(it.filename)}</b>
        <span>${it.width ? `${it.width} × ${it.height} · ` : ''}${esc(it.fmt || '')} · ${fmtSize(it.size || 0)}</span>
        <span class="dup-folder" title="${esc(it.folder)}">${ico('folder')}${esc(it.folder.split('\\').slice(-2).join('\\'))}</span></div></div>`;
  const groupHtml = (g, gi) => `<div class="dup-group" data-g="${gi}">
      <div class="dup-head"><div><b>${esc(fmtLong(g.items[0].taken_at))}</b>
        <span>${g.exact ? 'Exact copies' : 'Same photo, different size or format'} · ${g.items.length} items</span></div>
        <span class="grow"></span>
        <button class="btn" data-ignore="${gi}">Not Duplicates</button>
        <button class="btn primary" data-merge="${gi}">${ico('merge')}Merge</button></div>
      <div class="dup-items">${g.items.map((it, i) => itemHtml(it, i, gi)).join('')}</div></div>`;
  content.innerHTML = `<div class="pad">
    <p class="dup-intro">Merging keeps the highlighted copy and moves the others to the Recycle Bin. Favorites and albums carry over to the copy you keep. Click a different copy to keep that one instead.</p>
    ${groups.map(groupHtml).join('')}</div>`;
  const removeGroup = gi => { groups[gi] = null; content.querySelector(`.dup-group[data-g="${gi}"]`)?.remove(); };
  const mergeGroup = async gi => {
    const g = groups[gi];
    const res = await api('/api/duplicates/merge', {
      body: { keep: g.items[keep[gi]].id, remove: g.items.filter((_, i) => i !== keep[gi]).map(x => x.id) },
    });
    removeGroup(gi);
    return res;
  };
  content.onclick = async e => {
    const ign = e.target.closest('[data-ignore]');
    if (ign) {
      const gi = +ign.dataset.ignore;
      await api('/api/duplicates/ignore', { body: { ids: groups[gi].items.map(x => x.id) } });
      removeGroup(gi);
      toast('Marked as not duplicates');
      summary();
      return;
    }
    const mg = e.target.closest('[data-merge]');
    if (mg) {
      const res = await mergeGroup(+mg.dataset.merge);
      toast(res.errors?.length ? `Some files failed: ${res.errors[0]}` : `Merged · ${plural(res.deleted, 'file')} moved to the Recycle Bin`);
      summary();
      return;
    }
    const it = e.target.closest('.dup-item');
    if (it) {
      const gi = +it.dataset.g, i = +it.dataset.i;
      if (keep[gi] === i) return;
      keep[gi] = i;
      content.querySelector(`.dup-group[data-g="${gi}"]`).outerHTML = groupHtml(groups[gi], gi);
      hydrateIcons(content);
      summary();
    }
  };
  content.ondblclick = e => {
    const it = e.target.closest('.dup-item');
    if (it) openViewer(groups[+it.dataset.g].items.map(asCompact), +it.dataset.i);
  };
  $('#merge-all').onclick = async () => {
    const live = groups.map((g, gi) => g ? gi : null).filter(x => x !== null);
    const n = live.reduce((s, gi) => s + groups[gi].items.length - 1, 0);
    if (!await confirmDlg(`Merge ${plural(live.length, 'group')}?`,
      `${plural(n, 'file')} will be moved to the Windows Recycle Bin. The highlighted copy in each group is kept.`, { ok: 'Merge All' })) return;
    let deleted = 0;
    for (const gi of live) deleted += (await mergeGroup(gi)).deleted || 0;
    toast(`Done · ${plural(deleted, 'file')} moved to the Recycle Bin`);
    summary();
  };
}

// ======================================================================= viewer
const V = { list: [], i: 0, info: localStorage.getItem('vinfo') === '1', detail: null, map: null, zoomed: false };
const viewer = $('#viewer'), stage = $('#v-stage');

function openViewer(list, i) {
  if (i < 0 || !list[i]) return;
  V.list = list; V.i = i;
  viewer.hidden = false;
  showCurrent();
}
function closeViewer() {
  viewer.hidden = true;
  stage.innerHTML = '';
  V.map?.remove(); V.map = null;
  // Highlight the last viewed photo in the grid
  const p = V.list[V.i];
  const idx = state.photos.indexOf(p);
  const tile = idx >= 0 && content.querySelector(`.tile[data-i="${idx}"]`);
  if (tile) { tile.scrollIntoView({ block: 'nearest' }); tile.classList.add('focus'); setTimeout(() => tile.classList.remove('focus'), 1200); }
}

async function showCurrent() {
  const p = V.list[V.i];
  if (!p) return closeViewer();
  V.zoomed = false;
  stage.classList.remove('zoomed');
  $('[data-v=prev]').disabled = V.i === 0;
  $('[data-v=next]').disabled = V.i >= V.list.length - 1;
  $('#v-date').textContent = p.t ? fmtLong(p.t) : 'Unknown date';
  $('#v-time').textContent = [fmtTime(p.t), p.p].filter(Boolean).join(' · ');
  $('#v-fav').classList.toggle('on', !!p.f);
  $('#v-fav').innerHTML = ico(p.f ? 'heartFill' : 'heart');
  $('#v-live').hidden = !p.l;
  if (p.v) {
    stage.innerHTML = `<video src="/original/${p.id}" poster="/preview/${p.id}" controls autoplay playsinline></video>`;
    const vid = $('video', stage);
    vid.onerror = () => {
      stage.innerHTML = `<div style="text-align:center;opacity:.8"><img class="main" src="/preview/${p.id}" style="max-height:60vh"><p>This video format can't play in the browser.
        <a href="/original/${p.id}?download=1" style="color:var(--accent)">Download</a> or open it in the Windows player.</p></div>`;
    };
  } else {
    stage.innerHTML = `<img class="main" src="/thumb/${p.id}" style="filter:blur(0)">`;
    const img = $('img.main', stage);
    const hi = new Image();
    hi.onload = () => { if (V.list[V.i] === p) img.src = hi.src; };
    hi.src = `/preview/${p.id}`;
    img.style.width = ''; // fit
  }
  // Preload neighbors
  [V.i + 1, V.i - 1].forEach(k => { const n = V.list[k]; if (n && !n.v) new Image().src = `/preview/${n.id}`; });
  V.detail = null;
  const d = await api(`/api/photo/${p.id}`);
  if (V.list[V.i] !== p) return;
  V.detail = d;
  renderInfo();
}

function renderInfo() {
  viewer.classList.toggle('with-info', V.info);
  $('#v-info').hidden = !V.info;
  $('#v-info-btn').classList.toggle('info-on', V.info);
  const d = V.detail;
  if (!V.info || !d) return;
  const mp = d.width && d.height ? ((d.width * d.height) / 1e6).toFixed(1) + ' MP' : '';
  const place = [...new Set([d.city, d.region, d.country].filter(Boolean))].join(', ');
  $('#v-info').innerHTML = `
    <div class="blk"><h3>${esc(fmtLong(d.taken_at))}</h3><div class="muted">${esc(fmtTime(d.taken_at))}</div></div>
    <div class="blk"><b style="word-break:break-all">${esc(d.filename)}</b>
      ${d.model ? `<div class="kv"><span>Camera</span><span>${esc([d.make !== 'Apple' ? d.make : '', d.model].filter(Boolean).join(' '))}</span></div>` : ''}
      ${d.lens ? `<div class="kv"><span>Lens</span><span>${esc(d.lens.replace(d.model || '', '').trim())}</span></div>` : ''}
      <div class="kv"><span>Size</span><span>${d.width ? `${d.width} × ${d.height}` : ''} ${mp ? '· ' + mp : ''}</span></div>
      <div class="kv"><span>File</span><span>${esc(d.fmt || '')} · ${fmtSize(d.size || 0)}${d.duration ? ' · ' + fmtDur(d.duration) : ''}</span></div>
    </div>
    ${place ? `<div class="blk"><b>${esc(d.city || d.region || d.country)}</b><div class="muted">${esc(place)}</div><div id="mini-map"></div></div>` : ''}
    ${d.people?.length ? `<div class="blk"><b>People</b><div class="v-people">${d.people.map(f => `
      <span class="v-person" ${f.person_id ? `data-person="${f.person_id}"` : ''}><img src="/face/${f.face_id}">${esc(f.name || (f.person_id ? 'Unnamed' : 'Unknown'))}</span>`).join('')}</div></div>` : ''}
    <div class="blk"><b>Albums</b><div>${d.albums.length ? d.albums.map(a => `<span class="album-chip" data-album="${a.id}">${esc(a.name)}</span>`).join('') : '<span class="muted">Not in any album</span>'}</div></div>
    <div class="blk"><b>Location on disk</b><div class="path">${esc(d.path)}</div>
      <button class="btn" data-v="reveal">${ico('open')}Show in Explorer</button>
      <a class="btn" href="/original/${d.id}?download=1">${ico('download')}Download</a>
      ${d.native && !d.kind.includes('video') ? `<a class="btn" href="/original/${d.id}" target="_blank" style="margin-top:6px">Open original</a>` : ''}</div>`;
  if (place && d.lat != null) {
    V.map?.remove();
    V.map = L.map('mini-map', { zoomControl: false, attributionControl: false, dragging: true, scrollWheelZoom: false }).setView([d.lat, d.lon], 12);
    tiles().addTo(V.map);
    L.circleMarker([d.lat, d.lon], { radius: 7, color: '#fff', weight: 2, fillColor: '#0a7cff', fillOpacity: 1 }).addTo(V.map);
  }
}

function step(delta) {
  const n = V.i + delta;
  if (n < 0 || n >= V.list.length) return;
  V.i = n;
  showCurrent();
}

async function toggleFavCurrent() {
  const p = V.list[V.i];
  const value = !p.f;
  await api('/api/photos/favorite', { body: { ids: [p.id], value } });
  p.f = value ? 1 : 0;
  $('#v-fav').classList.toggle('on', value);
  $('#v-fav').innerHTML = ico(value ? 'heartFill' : 'heart');
  refreshTile(p.id);
}

function playLive() {
  const p = V.list[V.i];
  if (!p?.l || $('video.live', stage)) return;
  const v = document.createElement('video');
  v.className = 'live';
  v.src = `/live/${p.id}`;
  v.autoplay = true;
  v.playsInline = true;
  const img = $('img.main', stage);
  if (img) { const r = img.getBoundingClientRect(); v.style.width = r.width + 'px'; v.style.height = r.height + 'px'; v.style.objectFit = 'cover'; }
  v.onended = v.onerror = () => v.remove();
  stage.appendChild(v);
}

viewer.addEventListener('click', async e => {
  const b = e.target.closest('[data-v]');
  if (b) {
    const p = V.list[V.i];
    switch (b.dataset.v) {
      case 'close': return closeViewer();
      case 'prev': return step(-1);
      case 'next': return step(1);
      case 'fav': return toggleFavCurrent();
      case 'info': V.info = !V.info; localStorage.setItem('vinfo', V.info ? '1' : '0'); return renderInfo();
      case 'live': return playLive();
      case 'album': return addToAlbumFlow([p.id]).then(() => showCurrent());
      case 'reveal': return api(`/api/photos/${p.id}/reveal`, { body: {} });
      case 'delete': {
        if (await deleteFlow([p.id], { fromViewer: true })) {
          V.list = V.list.filter(x => x.id !== p.id);
          if (state.photos !== V.list) state.photos = state.photos.filter(x => x.id !== p.id);
          if (!V.list.length) { closeViewer(); render({ keepScroll: true }); return; }
          V.i = Math.min(V.i, V.list.length - 1);
          showCurrent();
          render({ keepScroll: true });
        }
        return;
      }
    }
  }
  const chip = e.target.closest('[data-album]');
  if (chip) { closeViewer(); go(`#/album/${chip.dataset.album}`); return; }
  const pchip = e.target.closest('[data-person]');
  if (pchip) { closeViewer(); go(`#/person/${pchip.dataset.person}`); return; }
  // Click on photo: toggle 100% zoom (loads the original when the browser can show it)
  const img = e.target.closest('img.main');
  if (img && !e.target.closest('.v-info')) {
    const p = V.list[V.i];
    if (!V.zoomed) {
      const rect = img.getBoundingClientRect();
      const fx = (e.clientX - rect.left) / rect.width, fy = (e.clientY - rect.top) / rect.height;
      V.zoomed = true;
      stage.classList.add('zoomed');
      const apply = () => {
        stage.scrollLeft = img.naturalWidth * fx - stage.clientWidth / 2;
        stage.scrollTop = img.naturalHeight * fy - stage.clientHeight / 2;
      };
      if (V.detail?.native) {
        const full = new Image();
        full.onload = () => { if (V.zoomed && V.list[V.i] === p) { img.src = full.src; requestAnimationFrame(apply); } };
        full.src = `/original/${p.id}`;
      }
      requestAnimationFrame(apply);
    } else {
      V.zoomed = false;
      stage.classList.remove('zoomed');
    }
  }
});
$('#v-live').addEventListener('mouseenter', playLive);

// Drag-to-pan when zoomed
let pan = null;
stage.addEventListener('mousedown', e => { if (V.zoomed) { pan = { x: e.clientX, y: e.clientY, l: stage.scrollLeft, t: stage.scrollTop, moved: false }; e.preventDefault(); } });
window.addEventListener('mousemove', e => {
  if (!pan) return;
  const dx = e.clientX - pan.x, dy = e.clientY - pan.y;
  if (Math.abs(dx) + Math.abs(dy) > 4) pan.moved = true;
  stage.scrollLeft = pan.l - dx; stage.scrollTop = pan.t - dy;
});
window.addEventListener('mouseup', () => { if (pan?.moved) { const stop = ev => { ev.stopPropagation(); }; viewer.addEventListener('click', stop, { capture: true, once: true }); } pan = null; });

// ======================================================================= keyboard
document.addEventListener('keydown', e => {
  if ($('.modal-back')) return;
  const typing = /INPUT|TEXTAREA/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
  if (!viewer.hidden) {
    const p = V.list[V.i];
    switch (e.key) {
      case 'Escape': e.preventDefault(); return V.zoomed ? (V.zoomed = false, stage.classList.remove('zoomed')) : closeViewer();
      case 'ArrowLeft': e.preventDefault(); return step(-1);
      case 'ArrowRight': e.preventDefault(); return step(1);
      case 'f': case 'F': return toggleFavCurrent();
      case 'i': case 'I': V.info = !V.info; localStorage.setItem('vinfo', V.info ? '1' : '0'); return renderInfo();
      case ' ': if (p?.l) { e.preventDefault(); playLive(); } return;
      case 'Delete': return $('[data-v=delete]').click();
    }
    return;
  }
  if (typing) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a' && state.photos.length) {
    e.preventDefault();
    state.selecting = true;
    state.photos.forEach(p => state.sel.add(p.id));
    $$('.tile', content).forEach(t => t.classList.add('sel'));
    updateSelBar();
  } else if ((e.ctrlKey && e.key.toLowerCase() === 'f') || e.key === '/') {
    e.preventDefault(); searchBox.focus();
  } else if (e.key === 'Escape' && (state.sel.size || state.selecting)) {
    clearSelection();
  } else if (e.key === 'Delete' && state.sel.size) {
    deleteFlow([...state.sel]);
  } else if ((e.key === 'f' || e.key === 'F') && state.sel.size) {
    $('[data-act=fav]').click();
  } else if (e.key === '+' || e.key === '=') {
    zoom.value = Math.min(320, +zoom.value + 30); zoom.dispatchEvent(new Event('input'));
  } else if (e.key === '-') {
    zoom.value = Math.max(90, +zoom.value - 30); zoom.dispatchEvent(new Event('input'));
  }
});

// ======================================================================= indexing status
let lastTotal = null, lastBusy = null, lastRerender = 0, pollTimer;
async function pollStatus() {
  clearTimeout(pollTimer);
  try {
    const st = await api('/api/status');
    state.status = st;
    const ix = st.indexer, el = $('#index-status');
    if (st.busy) {
      const pct = ix.total ? Math.round(ix.done / ix.total * 100) : 0;
      el.innerHTML = `<div>${esc(ix.message || 'Working…')}</div>${ix.total ? `<div style="color:var(--text-3)">${ix.done.toLocaleString()} of ${ix.total.toLocaleString()}</div><div class="bar"><span style="width:${pct}%"></span></div>` : ''}`;
    } else {
      const c = st.counts;
      el.innerHTML = c.total ? [c.photos ? plural(c.photos, 'Photo') : '', c.videos ? plural(c.videos, 'Video') : ''].filter(Boolean).join(', ') : '';
      if (ix.error) el.innerHTML += `<div style="color:var(--danger)">${esc(ix.error)}</div>`;
    }
    // Refresh the visible grid when new photos arrive (not while the user is busy with something)
    const total = st.counts.total;
    const gridView = ['library', 'favorites', 'videos', 'live', 'folders', 'places', 'people'].includes(state.route?.name);
    const idle = viewer.hidden && !state.sel.size && !$('.modal-back');
    if (lastTotal !== null && idle && gridView &&
      ((total !== lastTotal && Date.now() - lastRerender > 4000) || (lastBusy && !st.busy))) {
      lastRerender = Date.now();
      render({ keepScroll: true });
    }
    if (lastBusy && !st.busy) { loadAlbums(); updateDupCount(); }
    lastTotal = total; lastBusy = st.busy;
    pollTimer = setTimeout(pollStatus, st.busy ? 1500 : 10000);
  } catch {
    $('#index-status').innerHTML = '<span style="color:var(--danger)">App server is not running</span>';
    pollTimer = setTimeout(pollStatus, 5000);
  }
}

// ======================================================================= boot
(async function boot() {
  hydrateIcons();
  await pollStatus();
  await loadAlbums();
  render();
  updateDupCount();
})();
