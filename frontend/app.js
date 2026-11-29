/* Loadout Lab — zero-build, responsive frontend. All state-changing actions call the real API. */
const $ = (selector, root = document) => root.querySelector(selector);
const state = {
  session: null, categories: [], insights: null, view: 'discover',
  category: 'all', sort: 'trending', search: '', page: 1,
  rows: [], hasMore: false, busy: false, current: null, editor: null,
};
const money = cents => (Number(cents || 0) / 100).toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const slug = value => String(value || '').toLowerCase();
const errorText = error => (typeof error === 'string' ? error : error.message || 'Something went wrong.');

async function api(path, opts = {}) {
  const method = opts.method || 'GET';
  const headers = { ...(opts.body !== undefined ? {'Content-Type':'application/json'} : {}), ...(opts.headers || {}) };
  if (method !== 'GET' && state.session?.csrf) headers['X-CSRF-Token'] = state.session.csrf;
  let response;
  try { response = await fetch(path, { credentials: 'same-origin', ...opts, method, headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined }); }
  catch { throw Error('Cannot reach the server. Is the backend running?'); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail;
    throw Error(Array.isArray(detail) ? detail.map(e => e.msg).join('; ') : (detail || `Request failed (${response.status})`));
  }
  return data;
}
function toast(message, error = false) {
  const el = document.createElement('div');
  el.className = `toast${error ? ' error' : ''}`; el.textContent = message;
  $('#toastContainer').append(el);
  setTimeout(() => el.remove(), 3700);
}
function categoryOf(slugName) { return state.categories.find(c => c.slug === slugName); }
function categoryColor(accent) { return `--glow:${esc(accent || '#536b8a')}99`; }
function updateAccount() {
  const u = state.session?.user;
  $('#avatarText').textContent = u ? u.display_name.split(' ').map(n => n[0]).join('').slice(0,2).toUpperCase() : '↗';
  $('#accountPop').innerHTML = u
    ? `<strong>${esc(u.display_name)}</strong><small>@${esc(u.username)}</small><button class="btn btn-soft btn-block" data-signout>Sign out</button>`
    : `<strong>Build with us</strong><small>Save, rate and curate your own kits.</small><button class="btn btn-lime btn-block" data-auth="login">Sign in / register</button>`;
}
function updateNav() {
  document.querySelectorAll('.nav-link').forEach(el => el.classList.toggle('active', el.dataset.view === state.view));
  const names = {discover:'Discover',mine:'My loadouts',saved:'Saved kits',insights:'Database insights'};
  $('#breadcrumb').textContent = names[state.view];
  $('#globalSearch').value = state.search;
}
function displayStats() {
  const s = state.insights?.stats || {};
  const tiles = [
    ['PUBLIC LOADOUTS', s.loadouts ?? '—', 'Shared with the community', '◈'],
    ['PRODUCT CATALOG', s.products ?? '—', 'Across 8 categories', '▣'],
    ['COMMUNITY MEMBERS', s.members ?? '—', 'Creators on the platform', '♧'],
    ['SAVED KITS', s.favorites ?? '—', 'Bookmarks across loadouts', '♡'],
  ];
  return `<div class="stats-grid">${tiles.map(([label, value, sub, icon]) =>
    `<div class="stat-card"><span class="stat-label">${label}</span><span class="stat-icon">${icon}</span><strong class="stat-value">${Number(value).toLocaleString('en-US')}</strong><span class="stat-note">${sub}</span></div>`).join('')}</div>`;
}
function categoryTiles() {
  return `<div class="category-row">${state.categories.map(c => `<button class="category-tile ${state.category === c.slug ? 'active' : ''}" data-category="${esc(c.slug)}"><span class="category-icon" style="--tint:${esc(c.accent)}25">${esc(c.icon)}</span><span><strong>${esc(c.name)}</strong><small>${c.loadout_count} public loadouts</small></span><span class="category-arrow">↗</span></button>`).join('')}</div>`;
}
function categoryChips() {
  return `<div class="chips"><button class="chip ${state.category === 'all' ? 'active' : ''}" data-category="all">All categories</button>${state.categories.map(c => `<button class="chip ${state.category === c.slug ? 'active' : ''}" data-category="${esc(c.slug)}">${esc(c.name)}</button>`).join('')}</div>`;
}
function cardHTML(l) {
  return `<article class="loadout-card">
    <div class="card-art" style="${categoryColor(l.accent)}"><span class="card-art-emoji" aria-hidden="true">${esc(l.icon)}</span>
      <span class="card-visibility">${l.visibility === 'private' ? '◈ PRIVATE DRAFT' : '✧ CURATED KIT'}</span>
      <button class="card-heart" data-open="${l.id}" aria-label="View ${esc(l.title)}">♡</button></div>
    <div class="card-body"><div class="card-category">${esc(l.category).toUpperCase()}</div>
      <h3>${esc(l.title)}</h3><p class="card-description">${esc(l.description)}</p>
      <div class="card-meta"><span>◉ &nbsp;${esc(l.owner)}</span><span>▣ &nbsp;<strong>${l.item_count}</strong> items</span><span>♡ &nbsp;${l.favorites}</span></div>
      <div class="card-bottom"><div><span class="price-label">TOTAL VALUE</span><strong class="price">${money(l.total_cents)}</strong></div>
        <button class="card-open" data-open="${l.id}">View kit ↗</button></div>
    </div></article>`;
}
function cardSection() {
  return `<div class="filter-row">${categoryChips()}<label class="sort-group">Sort by <select id="sortSelect"><option value="trending" ${state.sort === 'trending' ? 'selected' : ''}>Most popular</option><option value="recent" ${state.sort === 'recent' ? 'selected' : ''}>Recently added</option><option value="budget" ${state.sort === 'budget' ? 'selected' : ''}>Lowest cost</option><option value="rating" ${state.sort === 'rating' ? 'selected' : ''}>Highest rated</option></select></label></div>
    <div id="loadoutResults">${renderCards()}</div>`;
}
function renderCards() {
  if (!state.rows.length) return `<div class="empty-state"><div class="big-icon">◇</div><h3>No kits found</h3><p>Try a different search or category. You can also create your own setup.</p><button class="btn btn-lime" data-create>＋ Create loadout</button></div>`;
  return `<div class="loadout-grid">${state.rows.map(cardHTML).join('')}</div>${state.hasMore ? '<button class="btn btn-soft load-more" id="moreBtn">Load more kits ↓</button>' : ''}`;
}
function renderDiscovery() {
  $('#mainContent').innerHTML = `<section class="hero"><div class="hero-copy"><span class="pill">✳ &nbsp; YOUR NEXT GREAT SETUP STARTS HERE</span><h1>Everything you need.<br><em>Nothing you don't.</em></h1><p>Discover thoughtfully curated gear collections, build your perfect kit, and learn from what the community loves.</p><div class="hero-actions"><button class="btn btn-lime" data-create>＋ Build your loadout</button><button class="btn btn-outline" data-view="insights">Explore insights ↗</button></div></div>
    <div class="hero-art" aria-hidden="true"><div class="orbit"></div><div class="orbit"></div><div class="orbit"></div><div class="orb">🎮</div><div class="orb">🎧</div><div class="orb">📷</div></div></section>
    ${displayStats()}<div class="section-top"><div><span class="section-kicker">FIND YOUR NICHE</span><h2>Explore by interest</h2><p>From desk setups to mountain trails — there's a kit for everyone.</p></div><button class="view-all" data-category="all">Browse all categories ↗</button></div>
    ${categoryTiles()}<div class="section-top"><div><span class="section-kicker">COMMUNITY PICKS</span><h2>Discover loadouts</h2><p>Curated collections from real builders. Prices are synthetic demo values.</p></div><span class="muted" style="font-size:11px">${state.rows.length} displayed</span></div>${cardSection()}`;
}
function renderCollection() {
  const mine = state.view === 'mine';
  $('#mainContent').innerHTML = `<div class="page-heading"><div><span class="section-kicker">YOUR WORKSPACE</span><h1>${mine ? 'My loadouts' : 'Saved kits'}</h1><p>${mine ? 'Create, edit, and publish your own thoughtfully curated collections.' : 'A personal shelf of the setups you bookmarked.'}</p></div>${mine ? '<button class="btn btn-lime" data-create>＋ Create loadout</button>' : ''}</div>${cardSection()}`;
}
function renderInsights() {
  const { stats, categories, popular_products: popular } = state.insights || {stats:{},categories:[],popular_products:[]};
  const highest = Math.max(1, ...categories.map(c => c.count));
  const productHighest = Math.max(1, ...popular.map(p => p.uses));
  $('#mainContent').innerHTML = `<div class="page-heading"><div><span class="section-kicker">QUERY-POWERED ANALYTICS</span><h1>Database insights</h1><p>Live aggregates from PostgreSQL: GROUP BY, JOIN, SUM and COUNT over the dataset.</p></div><button class="btn btn-soft" data-reload>↻ Refresh data</button></div>${displayStats()}
    <div class="insights-layout"><section class="panel"><h3>Loadouts by category</h3><p class="panel-subtitle">Public collections, grouped by category</p>${categories.map(c=>`<div class="bar-row"><span>${esc(c.icon)} ${esc(c.name)}</span><div class="bar-track"><div class="bar-fill" style="width:${100*c.count/highest}%;background:${esc(c.accent)}"></div></div><strong>${c.count}</strong></div>`).join('')}</section>
    <section class="panel"><h3>Most-used products</h3><p class="panel-subtitle">Product quantities summed across public kits</p>${popular.map((p,i)=>`<div class="ranking-row"><span class="rank">${String(i+1).padStart(2,'0')}</span><div><strong>${esc(p.name)}</strong><small>${esc(p.brand)} · ${esc(p.category)}</small></div><span class="count">${p.uses}×</span></div>`).join('')}</section></div>
    <p class="rule-note">Database focus: physical index design, reproducible workloads, normalized tables and SQL recommendation candidate generation. All sample names, stores and prices are synthetic.</p>`;
}
async function fetchLoadouts(reset = true) {
  if (state.view === 'insights') return;
  if (state.busy) return;
  state.busy = true;
  try {
    if (reset) state.page = 1;
    const params = new URLSearchParams({ sort:state.sort, page:String(state.page), limit:'12' });
    if (state.category !== 'all') params.set('category', state.category);
    if (state.search) params.set('search', state.search);
    if (state.view === 'mine') params.set('mine', 'true');
    if (state.view === 'saved') params.set('favorites_only', 'true');
    const result = await api('/api/loadouts?' + params);
    state.rows = reset ? result.results : state.rows.concat(result.results);
    state.hasMore = result.has_more;
    if (state.view === 'discover') renderDiscovery(); else renderCollection();
  } catch (e) {
    $('#mainContent').innerHTML = `<div class="empty-state"><h3>Could not load kits</h3><p>${esc(errorText(e))}</p><button class="btn btn-soft" data-retry>Try again</button></div>`;
  } finally { state.busy = false; }
}
async function navigate(view) {
  if ((view === 'mine' || view === 'saved') && !state.session?.user) { openAuth('login'); return; }
  state.view = view; state.category = 'all'; state.sort = 'trending'; state.search = '';
  updateNav(); $('#sidebar').classList.remove('mobile-open');
  if (view === 'insights') { await reloadInsights(); renderInsights(); } else await fetchLoadouts(true);
  window.scrollTo({top:0,behavior:'smooth'});
}
async function reloadInsights() {
  state.insights = await api('/api/insights');
}

function detailMarkup(l, recs) {
  const own = l.can_edit;
  return `<div class="detail-banner" style="${categoryColor(l.category.accent)}"><span>${esc(l.category.icon)}</span><button class="close-modal" data-close="detailDialog" aria-label="Close details">×</button></div>
    <div class="modal-pad"><div class="detail-header"><div><span class="section-kicker">${esc(l.category.name).toUpperCase()} · ${esc(l.visibility).toUpperCase()}</span><h2>${esc(l.title)}</h2><p class="detail-desc">By ${esc(l.owner.display_name)} · ${new Date(l.created_at).toLocaleDateString()}</p></div><span class="pill">✳ ${l.average_rating ? `${l.average_rating.toFixed(1)} / 5` : 'NEW COLLECTION'}</span></div>
    <p class="detail-desc">${esc(l.description)}</p><div class="summary-chips"><span>▣ <strong>${l.item_count}</strong> items</span><span>♡ <strong>${l.favorite_count}</strong> saves</span><span>◈ <strong>${money(l.total_cents)}</strong> total</span>${l.budget_cents != null ? `<span>Budget <strong>${money(l.budget_cents)}</strong></span>` : ''}</div>
    <h3 class="detail-section-title">What's in the kit</h3>${l.items.map((p,i) => `<div class="item-row"><div class="item-symbol">${esc(l.category.icon)}</div><div class="item-row-main"><strong>${esc(p.name)}</strong><small>${esc(p.brand)} · ${esc(Object.entries(p.specs || {}).slice(0,2).map(([k,v])=> `${k}: ${v}`).join(' · '))}${p.note ? ` · ${esc(p.note)}` : ''}</small></div><div class="item-price">${money(p.subtotal_cents)}<small>${p.quantity} × ${money(p.price_cents)}</small></div></div>`).join('')}
    <div class="detail-total"><span>Estimated subtotal · excludes shipping and tax</span><strong>${money(l.total_cents)}</strong></div>
    <div class="detail-actions">${own ? `<button class="btn btn-lime" data-edit="${l.id}">✎ Edit this loadout</button><button class="btn btn-danger" data-delete="${l.id}">Delete</button>` : ''}${l.visibility === 'public' ? `<button class="btn ${l.is_favorited ? 'btn-lime' : 'btn-soft'}" data-favorite="${l.id}">${l.is_favorited ? '♥ Saved to your kits' : '♡ Save this kit'}</button>` : ''}</div>
    <div class="detail-two-col"><section><h3 class="detail-section-title">Smart suggestions</h3><p class="form-help">Products ranked by co-occurrence in other public loadouts.</p>${recs.length ? recs.map(p=>`<div class="small-product"><span>${esc(p.brand)} · ${money(p.price_cents)} · co-occurs in ${p.cooccurrence_score} kit(s)</span><strong>${esc(p.name)}</strong></div>`).join('') : '<p class="form-help">No suggestions for this kit yet.</p>'}</section>
    <section><h3 class="detail-section-title">Community reviews</h3>${l.reviews.length ? l.reviews.slice(0,4).map(r=>`<div class="review"><strong>${esc(r.author)} · ${'★'.repeat(r.rating)}${'☆'.repeat(5-r.rating)}</strong><p>${esc(r.comment || 'Rated this loadout.')}</p></div>`).join('') : '<p class="form-help">No reviews yet. Be the first!</p>'}
      ${l.visibility === 'public' && state.session?.user ? `<form id="reviewForm"><label class="form-field">Your rating<select class="form-control" name="rating"><option value="5">★★★★★ — 5</option><option value="4">★★★★ — 4</option><option value="3">★★★ — 3</option><option value="2">★★ — 2</option><option value="1">★ — 1</option></select></label><label class="form-field" style="margin:9px 0">Short review<textarea name="comment" maxlength="600" class="form-control" placeholder="What do you think?" rows="2"></textarea></label><button class="btn btn-soft" type="submit">Post review</button></form>` : '<p class="form-help">Sign in to rate and review public kits.</p>'}</section></div></div>`;
}
async function openDetail(id) {
  try {
    const [detail, recommendations] = await Promise.all([api(`/api/loadouts/${id}`), api(`/api/loadouts/${id}/recommendations`)]);
    state.current = detail;
    $('#detailContent').innerHTML = detailMarkup(detail, recommendations);
    if (!$('#detailDialog').open) $('#detailDialog').showModal();
  } catch (e) { toast(errorText(e), true); }
}
async function toggleFavorite(id) {
  if (!state.session?.user) return openAuth('login');
  try {
    await api(`/api/loadouts/${id}/favorite`, {method:'POST'});
    toast('Saved kits updated.');
    await openDetail(id);
    await reloadInsights();
    if (state.view !== 'insights') await fetchLoadouts(true);
  } catch(e) { toast(errorText(e), true); }
}
async function deleteKit(id) {
  if (!confirm('Permanently delete this loadout and its reviews/favorites?')) return;
  try {
    await api(`/api/loadouts/${id}`, {method:'DELETE'});
    $('#detailDialog').close(); toast('Loadout deleted.');
    await reloadInsights(); await fetchLoadouts(true);
  } catch(e) { toast(errorText(e),true); }
}
function openAuth(mode='login') {
  state.authMode = mode;
  $('#accountPop').classList.add('hidden');
  const isRegister = mode === 'register';
  $('#authContent').innerHTML = `<div class="modal-pad"><div class="modal-head"><div><div class="auth-logo">loadout<strong>lab</strong> ✳</div><h2>${isRegister ? 'Join the community' : 'Welcome back'}</h2><p>${isRegister ? 'Make an account to build and share your own kits.' : 'Sign in to create, edit, save and rate curated setups.'}</p></div><button class="close-modal" data-close="authDialog">×</button></div>
    <form id="authForm" class="auth-form">${isRegister ? '<label class="form-field">Display name<input class="form-control" name="display_name" required minlength="2" maxlength="80" placeholder="Your name"></label>' : ''}<label class="form-field">Username<input class="form-control" name="username" required minlength="3" placeholder="maya" autocomplete="username"></label><label class="form-field">Password<input class="form-control" name="password" type="password" required minlength="8" placeholder="••••••••" autocomplete="${isRegister ? 'new-password' : 'current-password'}"></label><button type="submit" class="btn btn-lime btn-block">${isRegister ? 'Create account' : 'Sign in'} ↗</button></form>
    ${!isRegister ? '<div class="demo-tip">✳ Demo access: <strong>maya</strong> / <strong>demo12345</strong><br>Also available: leo and nova.</div>' : ''}
    <div class="auth-switch">${isRegister ? 'Already have an account?' : 'New to Loadout Lab?'} <button data-auth="${isRegister ? 'login' : 'register'}">${isRegister ? 'Sign in' : 'Create an account'}</button></div></div>`;
  if (!$('#authDialog').open) $('#authDialog').showModal();
}
async function submitAuth(form) {
  const data = Object.fromEntries(new FormData(form));
  try {
    await api(state.authMode === 'register' ? '/api/register' : '/api/login', {method:'POST',body:data});
    state.session = await api('/api/session');
    updateAccount(); $('#authDialog').close(); toast(`Welcome, ${state.session.user.display_name}!`);
    if (state.view === 'mine' || state.view === 'saved') await fetchLoadouts(true);
    else if (state.view !== 'insights') await fetchLoadouts(true);
  } catch(e) {toast(errorText(e),true);}
}
async function signout() {
  try {
    await api('/api/logout', {method:'POST'});
    state.session = await api('/api/session'); updateAccount();
    $('#accountPop').classList.add('hidden');toast('Signed out.');
    if (state.view === 'mine' || state.view === 'saved') await navigate('discover');
  } catch(e) {toast(errorText(e),true);}
}

async function openEditor(id = null) {
  if (!state.session?.user) return openAuth('login');
  try {
    const editing = id !== null ? await api(`/api/loadouts/${id}`) : null;
    if (editing && !editing.can_edit) { toast('Only owners can edit a loadout.',true); return; }
    const category_id = editing?.category?.id || state.categories.find(c => c.slug === state.category)?.id || state.categories[0].id;
    state.editor = { id, editing, category_id, products:[],
      items: editing ? editing.items.map(p => ({...p,product_id:p.id})) : [] };
    await reloadPickerProducts();
    renderEditor();
    if ($('#detailDialog').open) $('#detailDialog').close();
    $('#editorDialog').showModal();
  } catch(e) {toast(errorText(e),true);}
}
async function reloadPickerProducts() {
  if (!state.editor) return;
  state.editor.products = await api(`/api/products?category_id=${state.editor.category_id}&limit=150`);
}
function renderEditor() {
  const e = state.editor; const l = e.editing;
  $('#editorContent').innerHTML = `<div class="modal-pad"><div class="modal-head"><div><span class="section-kicker">YOUR CURATION STUDIO</span><h2>${l ? 'Edit your loadout' : 'Create a new loadout'}</h2><p>Pick a category, then build your kit from the product catalog.</p></div><button class="close-modal" data-close="editorDialog">×</button></div>
    <form id="editorForm"><div class="form-grid"><label class="form-field wide">Loadout title<input name="title" class="form-control" maxlength="100" minlength="3" required placeholder="e.g. The perfect minimalist desk" value="${esc(l?.title || '')}"></label>
    <label class="form-field wide">Description<textarea class="form-control" name="description" maxlength="1500" placeholder="What makes this setup special?">${esc(l?.description || '')}</textarea></label>
    <label class="form-field">Category<select id="editorCategory" class="form-control" name="category_id">${state.categories.map(c=>`<option value="${c.id}" ${e.category_id === c.id ? 'selected' : ''}>${esc(c.icon)} ${esc(c.name)}</option>`).join('')}</select></label>
    <label class="form-field">Visibility<select class="form-control" name="visibility"><option value="public" ${l?.visibility !== 'private' ? 'selected' : ''}>Public · visible to everyone</option><option value="private" ${l?.visibility === 'private' ? 'selected' : ''}>Private · only you</option></select></label>
    <label class="form-field">Budget (USD, optional)<input class="form-control" name="budget" type="number" min="0" max="1000000" step="0.01" placeholder="1000" value="${l?.budget_cents != null ? (l.budget_cents/100).toFixed(2) : ''}"></label>
    <div class="form-field"><span>Note on product pricing</span><span class="form-help">All prices are synthetic, entered in cents, and exclude taxes and shipping.</span></div></div>
    <hr class="editor-divider"><h3 class="detail-section-title">Pick your gear</h3><div class="products-picker"><div><label class="form-field">Catalog search<input type="search" id="pickerSearch" class="form-control" placeholder="Search products or brands..."></label><div id="pickerResults" class="scroll-list"></div></div><div><label class="form-field">Selected products <small class="muted" id="selectedCount"></small></label><div id="selectedResults" class="scroll-list"></div></div></div>
    <div class="editor-summary"><span>Estimated loadout total</span><strong id="editorTotal">$0</strong></div>
    <div class="modal-actions"><button type="button" data-close="editorDialog" class="btn btn-soft">Cancel</button><button type="submit" class="btn btn-lime">${l ? 'Save changes' : 'Publish loadout'} ↗</button></div></form></div>`;
  renderPicker(); renderSelected();
}
function renderPicker() {
  if (!state.editor) return;
  const query = slug($('#pickerSearch')?.value);
  const listed = state.editor.products.filter(p => slug(p.name + ' ' + p.brand).includes(query)).slice(0,60);
  $('#pickerResults').innerHTML = listed.length ? listed.map(p => {
    const included = state.editor.items.some(i => i.product_id === p.id);
    return `<div class="pick-product"><div class="pick-product-info"><strong>${esc(p.name)}</strong><small>${esc(p.brand)} · ${money(p.price_cents)}</small></div><button class="mini-button" data-add="${p.id}" ${included ? 'disabled' : ''}>${included ? '✓' : '+'}</button></div>`;
  }).join('') : '<p class="form-help">No products in this category match the search.</p>';
}
function renderSelected() {
  if (!state.editor) return;
  const items = state.editor.items;
  $('#selectedCount').textContent = `(${items.length}/30)`;
  $('#selectedResults').innerHTML = items.length ? items.map(i => `<div class="selected-product"><div class="pick-product-info"><strong>${esc(i.name)}</strong><small>${money(i.price_cents)} each</small></div><input type="number" aria-label="Quantity for ${esc(i.name)}" data-quantity="${i.product_id}" min="1" max="99" value="${i.quantity || 1}"><button class="mini-button" type="button" data-remove="${i.product_id}" aria-label="Remove item">×</button></div>`).join('') : '<p class="form-help">No products selected yet. Add items from the catalog on the left.</p>';
  $('#editorTotal').textContent = money(items.reduce((sum,i)=>sum+i.price_cents*(i.quantity || 1),0));
}
async function submitEditor(form) {
  const data = Object.fromEntries(new FormData(form));
  if (!state.editor.items.length) return toast('Select at least one product.',true);
  const budget = data.budget === '' ? null : Math.round(Number(data.budget) * 100);
  if (budget != null && (!Number.isFinite(budget) || budget < 0)) return toast('Enter a valid budget.',true);
  const payload = {title:data.title,description:data.description,visibility:data.visibility,
    category_id:Number(data.category_id),budget_cents:budget,
    items:state.editor.items.map(i=>({product_id:i.product_id,quantity:Number(i.quantity || 1),note:i.note || ''}))};
  const id = state.editor.id;
  try {
    const result = await api(id ? `/api/loadouts/${id}` : '/api/loadouts',
      {method:id ? 'PUT' : 'POST',body:payload});
    $('#editorDialog').close();state.editor=null;toast(id ? 'Loadout updated.' : 'Loadout created!');
    await reloadInsights();
    if (state.view !== 'insights') await fetchLoadouts(true);
    await openDetail(result.id);
  } catch(e) {toast(errorText(e),true);}
}

// Global navigation, card actions and modal controls use delegated click handlers.
document.addEventListener('click', async ev => {
  const target = ev.target.closest('button');
  if (!target) {
    if (!ev.target.closest('.account-wrap')) $('#accountPop').classList.add('hidden');
    return;
  }
  if (target.dataset.close) { $('#' + target.dataset.close)?.close();return; }
  if (target.dataset.view) return navigate(target.dataset.view);
  if (target.dataset.category) {state.category=target.dataset.category;return fetchLoadouts(true);}
  if (target.dataset.open) return openDetail(Number(target.dataset.open));
  if (target.dataset.create !== undefined || target.id === 'createBtn' || target.id === 'sidebarCreate') return openEditor();
  if (target.dataset.edit) return openEditor(Number(target.dataset.edit));
  if (target.dataset.delete) return deleteKit(Number(target.dataset.delete));
  if (target.dataset.favorite) return toggleFavorite(Number(target.dataset.favorite));
  if (target.dataset.auth) return openAuth(target.dataset.auth);
  if (target.dataset.signout !== undefined) return signout();
  if (target.dataset.retry !== undefined) return fetchLoadouts(true);
  if (target.dataset.reload !== undefined) {await reloadInsights();return renderInsights();}
  if (target.id === 'mobileNav') return $('#sidebar').classList.toggle('mobile-open');
  if (target.id === 'accountBtn') return $('#accountPop').classList.toggle('hidden');
  if (target.id === 'moreBtn') { state.page++;return fetchLoadouts(false); }
  if (target.dataset.add) {
    const product = state.editor.products.find(p => p.id === Number(target.dataset.add));
    if (product && state.editor.items.length < 30) state.editor.items.push({...product,product_id:product.id,quantity:1,note:''});
    if (state.editor.items.length >= 30) toast('Maximum 30 items per loadout.');
    renderPicker();renderSelected();return;
  }
  if (target.dataset.remove) {state.editor.items=state.editor.items.filter(p=>p.product_id!==Number(target.dataset.remove));renderPicker();renderSelected();return;}
});
document.addEventListener('change', async ev => {
  if (ev.target.id === 'sortSelect') {state.sort=ev.target.value;await fetchLoadouts(true);}
  if (ev.target.id === 'editorCategory') {
    const next = Number(ev.target.value);
    if (next !== state.editor.category_id) {state.editor.category_id=next;state.editor.items=[];await reloadPickerProducts();renderPicker();renderSelected();}
  }
  if (ev.target.dataset.quantity) {
    const item = state.editor.items.find(i=>i.product_id===Number(ev.target.dataset.quantity));
    if (item) item.quantity = Math.min(99,Math.max(1,Number(ev.target.value)||1));
    ev.target.value=item.quantity; $('#editorTotal').textContent=money(state.editor.items.reduce((sum,i)=>sum+i.price_cents*i.quantity,0));
  }
});
let searchDebounce;
document.addEventListener('input', ev => {
  if (ev.target.id === 'pickerSearch') renderPicker();
  if (ev.target.id === 'globalSearch') {
    clearTimeout(searchDebounce);
    searchDebounce=setTimeout(async()=>{
      state.search=ev.target.value.trim();
      if (state.view === 'insights') state.view='discover';
      updateNav(); await fetchLoadouts(true);
    },300);
  }
});
document.addEventListener('submit', async ev => {
  if (ev.target.id === 'authForm') {ev.preventDefault(); await submitAuth(ev.target);}
  if (ev.target.id === 'editorForm') {ev.preventDefault();await submitEditor(ev.target);}
  if (ev.target.id === 'reviewForm') {
    ev.preventDefault();
    const data=Object.fromEntries(new FormData(ev.target));
    try {await api(`/api/loadouts/${state.current.id}/review`,{method:'POST',body:{rating:Number(data.rating),comment:data.comment}});toast('Review posted.');await openDetail(state.current.id);}
    catch(e){toast(errorText(e),true);}
  }
});
document.addEventListener('keydown', ev => {
  if (ev.key==='/' && !['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)) {ev.preventDefault();$('#globalSearch').focus();}
});
async function boot() {
  try {
    [state.session,state.categories,state.insights]=await Promise.all([
      api('/api/session'),api('/api/categories'),api('/api/insights')]);
    updateAccount();updateNav();await fetchLoadouts(true);
  } catch(e) {
    $('#mainContent').innerHTML=`<div class="empty-state"><div class="big-icon">⚠</div><h3>Connection issue</h3><p>${esc(errorText(e))}</p><button data-retry class="btn btn-lime">Try again</button></div>`;
  }
}
boot();
