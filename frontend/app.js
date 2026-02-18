const container = document.getElementById('cards-container');
const emptySplash = document.getElementById('empty-splash');
const settingsBtn = document.getElementById('settings-btn');
const modalOverlay = document.getElementById('modal-overlay');
const modalClose = document.getElementById('modal-close');
const itemForm = document.getElementById('item-form');
const formId = document.getElementById('form-id');
const formName = document.getElementById('form-name');
const formUrl = document.getElementById('form-url');
const formIp = document.getElementById('form-ip');
const formIcon = document.getElementById('form-icon');
const formCategory = document.getElementById('form-category');
const formSubmitBtn = document.getElementById('form-submit-btn');
const formCancelBtn = document.getElementById('form-cancel-btn');
const itemsList = document.getElementById('items-list');
const categoriesBtn = document.getElementById('categories-btn');
const iconsBtn = document.getElementById('icons-btn');

// Categories modal elements
const catModalOverlay = document.getElementById('cat-modal-overlay');
const catModalClose = document.getElementById('cat-modal-close');
const catForm = document.getElementById('cat-form');
const catFormId = document.getElementById('cat-form-id');
const catFormName = document.getElementById('cat-form-name');
const catFormSubmitBtn = document.getElementById('cat-form-submit-btn');
const catFormCancelBtn = document.getElementById('cat-form-cancel-btn');
const categoriesList = document.getElementById('categories-list');

// Icons modal elements
const iconModalOverlay = document.getElementById('icon-modal-overlay');
const iconModalClose = document.getElementById('icon-modal-close');
const iconForm = document.getElementById('icon-form');
const iconFormName = document.getElementById('icon-form-name');
const iconFormFile = document.getElementById('icon-form-file');
const iconsList = document.getElementById('icons-list');

// Global icons map: { id: { id, name, filename } }
let iconsMap = {};

// Flag to prevent history.back() loop when closing via popstate
let poppingState = false;

async function fetchIcons() {
  const res = await fetch('/api/icons');
  const icons = await res.json();
  iconsMap = {};
  icons.forEach(icon => { iconsMap[icon.id] = icon; });
  return icons;
}

// --- Dashboard rendering (grouped by category) ---

async function loadItems() {
  const [itemsRes, catsRes, icons] = await Promise.all([
    fetch('/api/items'),
    fetch('/api/categories'),
    fetchIcons(),
  ]);
  const items = await itemsRes.json();
  const categories = await catsRes.json();

  container.innerHTML = '';

  // Group items by category_id
  const grouped = {};
  const uncategorized = [];
  items.forEach(item => {
    if (item.category_id) {
      if (!grouped[item.category_id]) grouped[item.category_id] = [];
      grouped[item.category_id].push(item);
    } else {
      uncategorized.push(item);
    }
  });

  // Render each category section (in display_order)
  categories.forEach(cat => {
    const catItems = grouped[cat.id] || [];
    if (catItems.length === 0) return;
    renderCategorySection(cat.name, catItems);
  });

  // Render uncategorized at the end
  if (uncategorized.length > 0) {
    renderCategorySection('Uncategorized', uncategorized);
  }

  // Toggle empty state splash
  emptySplash.style.display = items.length === 0 ? 'flex' : 'none';
}

function getIconFilename(iconId) {
  const icon = iconsMap[iconId];
  return icon ? icon.filename : '';
}

function renderIcon(iconId, name, sizeClass) {
  const icon = iconsMap[iconId];
  if (icon) {
    return `<img src="/icons/${icon.filename}?v=${icon.id}" alt="${name}">`;
  }
  const letter = name ? name.charAt(0) : '?';
  return `<div class="icon-placeholder ${sizeClass}">${letter}</div>`;
}

function renderCategorySection(title, items) {
  const section = document.createElement('div');
  section.className = 'category-section';

  const header = document.createElement('h2');
  header.className = 'category-header';
  header.textContent = title;
  section.appendChild(header);

  const grid = document.createElement('div');
  grid.className = 'category-grid';
  items.forEach(item => {
    const card = document.createElement('a');
    card.className = 'card';
    card.href = item.url;
    card.target = '_blank';
    card.innerHTML = `
      ${renderIcon(item.icon_id, item.name, 'icon-placeholder-lg')}
      <h2>${item.name}</h2>
      <p>${item.ip_address}</p>
    `;
    grid.appendChild(card);
  });
  section.appendChild(grid);

  container.appendChild(section);
}

// --- Load categories into the form select ---

async function loadCategoryOptions(selectedId) {
  const res = await fetch('/api/categories');
  const categories = await res.json();
  formCategory.innerHTML = '<option value="">-- No category --</option>';
  categories.forEach(cat => {
    const opt = document.createElement('option');
    opt.value = cat.id;
    opt.textContent = cat.name;
    formCategory.appendChild(opt);
  });
  if (selectedId) {
    formCategory.value = selectedId;
  }
}

// --- Load icons into select dropdown ---

function loadIconOptions(selectedIconId) {
  const icons = Object.values(iconsMap).sort((a, b) => a.name.localeCompare(b.name));
  formIcon.innerHTML = '';
  icons.forEach(icon => {
    const opt = document.createElement('option');
    opt.value = icon.id;
    opt.textContent = icon.name;
    formIcon.appendChild(opt);
  });
  if (selectedIconId) {
    formIcon.value = selectedIconId;
  }
}

// Move item up or down (within its category group)
async function moveItem(id, direction) {
  // Find the category group containing this item
  const row = itemsList.querySelector(`.item-row[data-id="${id}"]`);
  if (!row) return;
  const group = row.closest('.items-category-group');
  if (!group) return;

  const rows = [...group.querySelectorAll('.item-row')];
  const ids = rows.map(r => parseInt(r.dataset.id));
  const index = ids.indexOf(id);
  if (index < 0) return;
  const swapIndex = index + direction;
  if (swapIndex < 0 || swapIndex >= ids.length) return;
  [ids[index], ids[swapIndex]] = [ids[swapIndex], ids[index]];

  // Collect all IDs across all groups in DOM order
  const allIds = [...itemsList.querySelectorAll('.item-row')]
    .map(r => parseInt(r.dataset.id));
  // Apply the local swap to the global list
  const globalIdx = allIds.indexOf(id);
  const globalSwapIdx = globalIdx + direction;
  [allIds[globalIdx], allIds[globalSwapIdx]] = [allIds[globalSwapIdx], allIds[globalIdx]];

  await fetch('/api/items/reorder', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(allIds),
  });
  await loadItemsList();
  await loadItems();
}

// Load items list in modal (grouped by category)
async function loadItemsList() {
  const [itemsRes, catsRes] = await Promise.all([
    fetch('/api/items'),
    fetch('/api/categories'),
  ]);
  const items = await itemsRes.json();
  const categories = await catsRes.json();
  itemsList.innerHTML = '';

  const grouped = {};
  const uncategorized = [];
  items.forEach(item => {
    if (item.category_id) {
      if (!grouped[item.category_id]) grouped[item.category_id] = [];
      grouped[item.category_id].push(item);
    } else {
      uncategorized.push(item);
    }
  });

  function renderGroup(label, groupItems, categoryId) {
    const header = document.createElement('div');
    header.className = 'items-list-category-header';
    header.textContent = label;
    itemsList.appendChild(header);

    const group = document.createElement('div');
    group.className = 'items-category-group';
    group.dataset.categoryId = categoryId;

    groupItems.forEach((item, index) => {
      const row = document.createElement('div');
      row.className = 'item-row';
      row.dataset.id = item.id;
      row.innerHTML = `
        <div class="item-row-info">
          ${renderIcon(item.icon_id, item.name, 'icon-placeholder-sm')}
          <span>${item.name}</span>
        </div>
        <div class="item-row-actions">
          <button class="move-btn" onclick="moveItem(${item.id}, -1)" ${index === 0 ? 'disabled' : ''}>&#9650;</button>
          <button class="move-btn" onclick="moveItem(${item.id}, 1)" ${index === groupItems.length - 1 ? 'disabled' : ''}>&#9660;</button>
          <button class="edit-btn" title="Edit" onclick="editItem(${item.id})"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/></svg></button>
          <button class="delete-btn" title="Delete" onclick="deleteItem(${item.id}, '${item.name.replace(/'/g, "\\'")}')"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><rect x="5" y="6" width="14" height="14" rx="2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg></button>
        </div>
      `;
      group.appendChild(row);
    });

    itemsList.appendChild(group);
  }

  categories.forEach(cat => {
    const catItems = grouped[cat.id] || [];
    if (catItems.length === 0) return;
    renderGroup(cat.name, catItems, cat.id);
  });

  if (uncategorized.length > 0) {
    renderGroup('Uncategorized', uncategorized, 'none');
  }
}

// --- Open settings modal ---

settingsBtn.addEventListener('click', async () => {
  modalOverlay.classList.add('active');
  history.pushState({ popup: 'settings' }, '');
  await fetchIcons();
  await Promise.all([loadIconOptions(), loadCategoryOptions(), loadItemsList()]);
});

// Close modal
function closeModal() {
  modalOverlay.classList.remove('active');
  resetForm();
  if (!poppingState) history.back();
}

modalClose.addEventListener('click', closeModal);
modalOverlay.addEventListener('click', (e) => {
  if (e.target === modalOverlay) closeModal();
});

// Reset form to "add" mode
function resetForm() {
  formId.value = '';
  itemForm.reset();
  formUrl.value = 'https://';
  formSubmitBtn.textContent = 'Add Item';
  formCancelBtn.style.display = 'none';
}

formCancelBtn.addEventListener('click', resetForm);

// Submit form (add or edit)
itemForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const url = formUrl.value;
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    alert("L'URL doit commencer par http:// ou https://");
    return;
  }
  const categoryVal = formCategory.value;
  const data = {
    name: formName.value,
    url: formUrl.value,
    ip_address: formIp.value,
    icon_id: parseInt(formIcon.value),
    category_id: categoryVal ? parseInt(categoryVal) : null,
  };

  const id = formId.value;
  if (id) {
    await fetch(`/api/items/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  } else {
    await fetch('/api/items', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  }

  resetForm();
  await loadItems();
  await loadItemsList();
});

// Edit item — populate form
async function editItem(id) {
  const res = await fetch('/api/items');
  const items = await res.json();
  const item = items.find(i => i.id === id);
  if (!item) return;

  formId.value = item.id;
  formName.value = item.name;
  formUrl.value = item.url;
  formIp.value = item.ip_address;

  await fetchIcons();
  loadIconOptions(item.icon_id);

  await loadCategoryOptions(item.category_id);

  formSubmitBtn.textContent = 'Update Item';
  formCancelBtn.style.display = 'inline-block';
  modalOverlay.querySelector('.modal').scrollTo({ top: 0, behavior: 'smooth' });
}

// Delete item
async function deleteItem(id, name) {
  if (!confirm(`Delete "${name}"?`)) return;
  await fetch(`/api/items/${id}`, { method: 'DELETE' });
  await loadItems();
  await loadItemsList();
}

// =====================
// Categories Modal
// =====================

categoriesBtn.addEventListener('click', () => {
  catModalOverlay.classList.add('active');
  history.pushState({ popup: 'categories' }, '');
  loadCategoriesList();
});

function closeCatModal() {
  if (poppingState) {
    catModalOverlay.classList.remove('active');
    resetCategoryForm();
  } else {
    history.back();
  }
}

catModalClose.addEventListener('click', closeCatModal);
catModalOverlay.addEventListener('click', (e) => {
  if (e.target === catModalOverlay) closeCatModal();
});

function resetCategoryForm() {
  catFormId.value = '';
  catForm.reset();
  catFormSubmitBtn.textContent = 'Add Category';
  catFormCancelBtn.style.display = 'none';
}

catFormCancelBtn.addEventListener('click', resetCategoryForm);

// Move category up or down
async function moveCategory(id, direction) {
  const rows = [...categoriesList.querySelectorAll('.item-row')];
  const ids = rows.map(r => parseInt(r.dataset.id));
  const index = ids.indexOf(id);
  if (index < 0) return;
  const swapIndex = index + direction;
  if (swapIndex < 0 || swapIndex >= ids.length) return;
  [ids[index], ids[swapIndex]] = [ids[swapIndex], ids[index]];
  await fetch('/api/categories/reorder', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(ids),
  });
  await loadCategoriesList();
  await loadItems();
}

async function loadCategoriesList() {
  const res = await fetch('/api/categories');
  const categories = await res.json();
  categoriesList.innerHTML = '';

  categories.forEach((cat, index) => {
    const row = document.createElement('div');
    row.className = 'item-row';
    row.dataset.id = cat.id;
    row.innerHTML = `
      <div class="item-row-info">
        <span>${cat.name}</span>
      </div>
      <div class="item-row-actions">
        <button class="move-btn" onclick="moveCategory(${cat.id}, -1)" ${index === 0 ? 'disabled' : ''}>&#9650;</button>
        <button class="move-btn" onclick="moveCategory(${cat.id}, 1)" ${index === categories.length - 1 ? 'disabled' : ''}>&#9660;</button>
        <button class="edit-btn" title="Edit" onclick="editCategory(${cat.id})"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/></svg></button>
        <button class="delete-btn" title="Delete" onclick="deleteCategory(${cat.id}, '${cat.name.replace(/'/g, "\\'")}')"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><rect x="5" y="6" width="14" height="14" rx="2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg></button>
      </div>
    `;
    categoriesList.appendChild(row);
  });
}

// Submit category form (add or edit)
catForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const data = { name: catFormName.value };

  const id = catFormId.value;
  if (id) {
    await fetch(`/api/categories/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  } else {
    await fetch('/api/categories', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  }

  resetCategoryForm();
  await loadCategoriesList();
  await loadCategoryOptions();
  await loadItems();
});

// Edit category
async function editCategory(id) {
  const res = await fetch('/api/categories');
  const categories = await res.json();
  const cat = categories.find(c => c.id === id);
  if (!cat) return;

  catFormId.value = cat.id;
  catFormName.value = cat.name;
  catFormSubmitBtn.textContent = 'Update Category';
  catFormCancelBtn.style.display = 'inline-block';
  catModalOverlay.querySelector('.modal').scrollTo({ top: 0, behavior: 'smooth' });
}

// Delete category
async function deleteCategory(id, name) {
  if (!confirm(`Delete category "${name}"? Items will become uncategorized.`)) return;
  await fetch(`/api/categories/${id}`, { method: 'DELETE' });
  await loadCategoriesList();
  await loadCategoryOptions();
  await loadItems();
}

// =====================
// Icons Modal
// =====================

iconsBtn.addEventListener('click', () => {
  iconModalOverlay.classList.add('active');
  history.pushState({ popup: 'icons' }, '');
  loadIconsList();
});

function closeIconModal() {
  if (poppingState) {
    iconModalOverlay.classList.remove('active');
    iconForm.reset();
  } else {
    history.back();
  }
}

iconModalClose.addEventListener('click', closeIconModal);
iconModalOverlay.addEventListener('click', (e) => {
  if (e.target === iconModalOverlay) closeIconModal();
});

async function loadIconsList() {
  const icons = await fetchIcons();
  iconsList.innerHTML = '';

  icons.forEach(icon => {
    const row = document.createElement('div');
    row.className = 'item-row';
    row.innerHTML = `
      <div class="item-row-info">
        <img src="/icons/${icon.filename}?v=${icon.id}" alt="${icon.name}">
        <span>${icon.name}</span>
        <span style="color:#888">(${icon.filename})</span>
      </div>
      <div class="item-row-actions">
        <button class="delete-btn" title="Delete" onclick="deleteIcon(${icon.id}, '${icon.name.replace(/'/g, "\\'")}')"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><rect x="5" y="6" width="14" height="14" rx="2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg></button>
      </div>
    `;
    iconsList.appendChild(row);
  });
}

// Submit icon form (upload)
iconForm.addEventListener('submit', async (e) => {
  e.preventDefault();

  const file = iconFormFile.files[0];
  if (!file) return;

  // Client-side size check
  if (file.size > 2 * 1024 * 1024) {
    alert('File size must not exceed 2 MB');
    return;
  }

  const formData = new FormData();
  formData.append('name', iconFormName.value.trim());
  formData.append('file', file);

  const res = await fetch('/api/icons', { method: 'POST', body: formData });

  if (!res.ok) {
    const err = await res.json();
    alert(err.detail || 'Upload failed');
    return;
  }

  iconForm.reset();
  await loadIconsList();
  // Refresh icon options in the item form
  loadIconOptions();
});

// Delete icon
async function deleteIcon(id, name) {
  if (!confirm(`Delete icon "${name}"?`)) return;

  const res = await fetch(`/api/icons/${id}`, { method: 'DELETE' });

  if (!res.ok) {
    const err = await res.json();
    alert(err.detail || 'Delete failed');
    return;
  }

  await loadIconsList();
  // Refresh icon options in the item form
  loadIconOptions();
}

// =====================
// Search Popup
// =====================

const searchBtn = document.getElementById('search-btn');

document.querySelector('.header-brand').addEventListener('click', () => {
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

const searchOverlay = document.getElementById('search-overlay');
const searchInput = document.getElementById('search-input');
const searchResults = document.getElementById('search-results');

let searchItemsCache = [];
let searchSelectedIndex = -1;

async function openSearch() {
  const [itemsRes] = await Promise.all([fetch('/api/items'), fetchIcons()]);
  searchItemsCache = await itemsRes.json();
  searchInput.value = '';
  searchResults.innerHTML = '';
  renderSearchResults(searchItemsCache);
  searchOverlay.classList.add('active');
  history.pushState({ popup: 'search' }, '');
  searchInput.focus();
}

function closeSearch() {
  searchOverlay.classList.remove('active');
  searchInput.value = '';
  searchResults.innerHTML = '';
  if (!poppingState) history.back();
}

function renderSearchResults(items) {
  searchResults.innerHTML = '';
  searchSelectedIndex = -1;
  if (items.length === 0) {
    searchResults.innerHTML = '<div class="search-no-results">No results found</div>';
    return;
  }
  items.forEach((item, index) => {
    const div = document.createElement('div');
    div.className = 'search-result-item';
    div.dataset.index = index;
    div.innerHTML = `
      ${renderIcon(item.icon_id, item.name, 'icon-placeholder-md')}
      <span class="search-item-name">${item.name}</span>
      <span class="search-item-ip">${item.ip_address}</span>
    `;
    div.addEventListener('click', () => {
      window.open(item.url, '_blank');
      closeSearch();
    });
    div.addEventListener('mouseenter', () => {
      searchSelectedIndex = index;
      updateSearchSelection();
    });
    searchResults.appendChild(div);
  });
}

function updateSearchSelection() {
  const items = searchResults.querySelectorAll('.search-result-item');
  items.forEach(item => item.classList.remove('selected'));
  if (searchSelectedIndex >= 0 && searchSelectedIndex < items.length) {
    items[searchSelectedIndex].classList.add('selected');
    items[searchSelectedIndex].scrollIntoView({ block: 'nearest' });
  }
}

searchBtn.addEventListener('click', openSearch);

searchOverlay.addEventListener('click', (e) => {
  if (e.target === searchOverlay) closeSearch();
});

searchInput.addEventListener('input', () => {
  searchSelectedIndex = -1;
  const query = searchInput.value.toLowerCase().trim();
  if (!query) {
    renderSearchResults(searchItemsCache);
    return;
  }
  const filtered = searchItemsCache.filter(item =>
    item.name.toLowerCase().includes(query) ||
    item.ip_address.toLowerCase().includes(query)
  );
  renderSearchResults(filtered);
});

searchInput.addEventListener('keydown', (e) => {
  const items = searchResults.querySelectorAll('.search-result-item');
  if (items.length === 0) return;

  if (e.key === 'ArrowDown') {
    e.preventDefault();
    searchSelectedIndex = searchSelectedIndex < items.length - 1 ? searchSelectedIndex + 1 : 0;
    updateSearchSelection();
  } else if (e.key === 'ArrowUp') {
    e.preventDefault();
    searchSelectedIndex = searchSelectedIndex > 0 ? searchSelectedIndex - 1 : items.length - 1;
    updateSearchSelection();
  } else if (e.key === 'Enter' && searchSelectedIndex >= 0) {
    e.preventDefault();
    const query = searchInput.value.toLowerCase().trim();
    const filteredItems = query
      ? searchItemsCache.filter(item => item.name.toLowerCase().includes(query) || item.ip_address.toLowerCase().includes(query))
      : searchItemsCache;
    if (filteredItems[searchSelectedIndex]) {
      window.open(filteredItems[searchSelectedIndex].url, '_blank');
      closeSearch();
    }
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    if (iconModalOverlay.classList.contains('active')) closeIconModal();
    else if (catModalOverlay.classList.contains('active')) closeCatModal();
    else if (modalOverlay.classList.contains('active')) closeModal();
    else if (searchOverlay.classList.contains('active')) closeSearch();
  }
  if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
    e.preventDefault();
    if (searchOverlay.classList.contains('active')) {
      closeSearch();
    } else {
      openSearch();
    }
  }
});

window.addEventListener('popstate', () => {
  poppingState = true;
  if (iconModalOverlay.classList.contains('active')) closeIconModal();
  else if (catModalOverlay.classList.contains('active')) closeCatModal();
  else if (modalOverlay.classList.contains('active')) closeModal();
  else if (searchOverlay.classList.contains('active')) closeSearch();
  poppingState = false;
});

// Splash "Add First Node" button opens settings modal
document.getElementById('splash-add-btn').addEventListener('click', () => {
  settingsBtn.click();
});

// Initial load
loadItems();
