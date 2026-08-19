/**
 * BigQuery Release Notes Web Application
 * Vanilla JavaScript (ES6+) for feed viewing, filtering, refreshing, and tweet composing.
 */

(function () {
  'use strict';

  // --- State ---
  const state = {
    feedData: null,
    selectedItemIds: new Set(),
    activeCategory: 'All',
    searchQuery: '',
    viewMode: 'grouped', // 'grouped' | 'flat'
    modalItems: [],
    modalStyle: 'standard',
    isFetching: false,
    lastFetchedAt: null
  };

  // --- DOM Elements ---
  const dom = {
    refreshBtn: document.getElementById('refresh-btn'),
    lastUpdatedText: document.getElementById('last-updated-text'),
    statusDot: document.querySelector('.status-dot'),
    themeToggleBtn: document.getElementById('theme-toggle-btn'),
    searchInput: document.getElementById('search-input'),
    clearSearchBtn: document.getElementById('clear-search-btn'),
    categoryPills: document.getElementById('category-pills'),
    viewGroupedBtn: document.getElementById('view-grouped-btn'),
    viewFlatBtn: document.getElementById('view-flat-btn'),
    feedContainer: document.getElementById('feed-container'),
    summaryText: document.getElementById('summary-text'),
    emptyState: document.getElementById('empty-state'),
    errorState: document.getElementById('error-state'),
    errorMessage: document.getElementById('error-message'),
    retryBtn: document.getElementById('retry-btn'),
    resetFiltersBtn: document.getElementById('reset-filters-btn'),
    selectAllVisibleBtn: document.getElementById('select-all-visible-btn'),

    // Selection Bar
    selectionBar: document.getElementById('selection-bar'),
    selectedCount: document.getElementById('selected-count'),
    tweetSelectedBtn: document.getElementById('tweet-selected-btn'),
    copySelectedBtn: document.getElementById('copy-selected-btn'),
    clearSelectionBtn: document.getElementById('clear-selection-btn'),

    // Tweet Modal
    tweetModal: document.getElementById('tweet-modal'),
    closeModalBtn: document.getElementById('close-modal-btn'),
    tweetTextarea: document.getElementById('tweet-textarea'),
    charCount: document.getElementById('char-count'),
    charProgressFill: document.getElementById('char-progress-fill'),
    modalTweetBtn: document.getElementById('modal-tweet-btn'),
    modalCopyBtn: document.getElementById('modal-copy-btn'),
    previewCategory: document.getElementById('preview-category'),
    previewDate: document.getElementById('preview-date'),
    previewPlainText: document.getElementById('preview-plain-text'),
    templateButtons: document.querySelectorAll('.template-btn'),

    // Toast Container
    toastContainer: document.getElementById('toast-container')
  };

  // --- Theme Management ---
  function initTheme() {
    const savedTheme = localStorage.getItem('bq_theme') || 
      (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    document.documentElement.setAttribute('data-theme', savedTheme);
  }

  function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('bq_theme', newTheme);
    showToast(`Switched to ${newTheme} mode`);
  }

  // --- Toast Notifications ---
  function showToast(message, icon = 'ℹ️') {
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<span>${icon}</span><span>${escapeHtml(message)}</span>`;
    dom.toastContainer.appendChild(toast);
    setTimeout(() => {
      if (toast.parentNode) {
        toast.parentNode.removeChild(toast);
      }
    }, 3000);
  }

  // --- Helpers ---
  function escapeHtml(str) {
    if (!str) return '';
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function formatRelativeTime(date) {
    if (!date) return 'Unknown';
    const seconds = Math.floor((new Date() - date) / 1000);
    if (seconds < 5) return 'Just now';
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    return `${hours}h ago`;
  }

  function updateTimestampDisplay() {
    if (state.lastFetchedAt) {
      dom.lastUpdatedText.textContent = `Updated ${formatRelativeTime(state.lastFetchedAt)}`;
    }
  }

  // Update relative time every 30 seconds
  setInterval(updateTimestampDisplay, 30000);

  // --- Feed Fetching ---
  async function fetchFeed(forceRefresh = false) {
    if (state.isFetching) return;
    
    state.isFetching = true;
    dom.refreshBtn.classList.add('spinning');
    dom.refreshBtn.setAttribute('disabled', 'true');
    dom.statusDot.classList.add('loading');
    dom.lastUpdatedText.textContent = forceRefresh ? 'Refreshing feed...' : 'Loading feed...';

    const url = forceRefresh ? '/api/feed?refresh=1' : '/api/feed';

    try {
      const response = await fetch(url);
      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.error || data.message || 'Failed to fetch release notes.');
      }

      state.feedData = data;
      state.lastFetchedAt = new Date();
      updateTimestampDisplay();

      updateCategoryCounts(data.stats.categories, data.stats.total_items);
      renderFeed();
      
      if (forceRefresh) {
        showToast(`Feed refreshed with ${data.stats.total_items} updates!`, '🔄');
      }
    } catch (err) {
      console.error('Error loading feed:', err);
      showError(err.message || 'Unable to connect to Google Cloud feed.');
    } finally {
      state.isFetching = false;
      dom.refreshBtn.classList.remove('spinning');
      dom.refreshBtn.removeAttribute('disabled');
      dom.statusDot.classList.remove('loading');
    }
  }

  function showError(msg) {
    dom.feedContainer.innerHTML = '';
    dom.emptyState.style.display = 'none';
    dom.errorMessage.textContent = msg;
    dom.errorState.style.display = 'flex';
  }

  function updateCategoryCounts(categoryCounts, totalItems) {
    const countAllEl = document.getElementById('count-all');
    if (countAllEl) countAllEl.textContent = totalItems || 0;

    const countFeatureEl = document.getElementById('count-feature');
    if (countFeatureEl) countFeatureEl.textContent = categoryCounts['Feature'] || 0;

    const countAnnEl = document.getElementById('count-announcement');
    if (countAnnEl) countAnnEl.textContent = categoryCounts['Announcement'] || 0;

    const countChangeEl = document.getElementById('count-change');
    if (countChangeEl) countChangeEl.textContent = (categoryCounts['Change'] || 0) + (categoryCounts['Changed'] || 0);

    const countSecEl = document.getElementById('count-security');
    if (countSecEl) countSecEl.textContent = categoryCounts['Security'] || 0;

    const countIssueEl = document.getElementById('count-issue');
    if (countIssueEl) countIssueEl.textContent = categoryCounts['Issue'] || 0;
  }

  // --- Filtering Logic ---
  function getFilteredItems() {
    if (!state.feedData || !state.feedData.items) return [];

    return state.feedData.items.filter(item => {
      // Category filter
      if (state.activeCategory !== 'All') {
        const cat = item.category.toLowerCase();
        const active = state.activeCategory.toLowerCase();
        if (active === 'change' && (cat === 'change' || cat === 'changed')) {
          // match both change & changed
        } else if (cat !== active) {
          return false;
        }
      }

      // Search filter
      if (state.searchQuery) {
        const q = state.searchQuery.toLowerCase();
        const inText = item.plain_text.toLowerCase().includes(q);
        const inDate = item.date.toLowerCase().includes(q);
        const inCat = item.category.toLowerCase().includes(q);
        if (!inText && !inDate && !inCat) return false;
      }

      return true;
    });
  }

  // --- Rendering Functions ---
  function renderFeed() {
    dom.errorState.style.display = 'none';

    const filteredItems = getFilteredItems();
    const totalCount = state.feedData ? state.feedData.items.length : 0;

    dom.summaryText.textContent = `Showing ${filteredItems.length} of ${totalCount} release notes`;

    if (filteredItems.length === 0) {
      dom.feedContainer.innerHTML = '';
      dom.emptyState.style.display = 'flex';
      return;
    }

    dom.emptyState.style.display = 'none';

    if (state.viewMode === 'flat') {
      renderFlatCards(filteredItems);
    } else {
      renderGroupedTimeline(filteredItems);
    }

    updateSelectionUI();
  }

  function getCategoryTagClass(category) {
    const cat = (category || '').toLowerCase();
    if (cat.includes('feature')) return 'tag-feature';
    if (cat.includes('announcement')) return 'tag-announcement';
    if (cat.includes('change')) return 'tag-change';
    if (cat.includes('security')) return 'tag-security';
    if (cat.includes('issue')) return 'tag-issue';
    return 'tag-general';
  }

  function renderCardHTML(item) {
    const isSelected = state.selectedItemIds.has(item.id);
    const tagClass = getCategoryTagClass(item.category);
    
    // Badges (Preview, GA, etc.)
    const badgesHtml = (item.badges || []).map(b => 
      `<span class="stage-badge ${escapeHtml(b.type)}">${escapeHtml(b.label)}</span>`
    ).join(' ');

    return `
      <article class="update-card ${isSelected ? 'selected' : ''}" data-item-id="${escapeHtml(item.id)}">
        <div class="card-header-row">
          <div class="card-badges">
            <span class="category-tag ${tagClass}">${escapeHtml(item.category)}</span>
            ${badgesHtml}
          </div>
          <span class="card-date-stamp">${escapeHtml(item.date)}</span>
        </div>

        <div class="card-content">
          ${item.content_html || escapeHtml(item.plain_text)}
        </div>

        <div class="card-actions">
          <label class="card-select-label" title="Select to Tweet or export">
            <input type="checkbox" class="card-checkbox" data-id="${escapeHtml(item.id)}" ${isSelected ? 'checked' : ''} />
            <span>Select</span>
          </label>

          <div class="card-buttons">
            <button class="btn btn-card-tweet" data-tweet-id="${escapeHtml(item.id)}" title="Compose Tweet for this update">
              <!-- X Logo -->
              <svg viewBox="0 0 24 24" width="13" height="13" fill="currentColor" style="vertical-align: -2px; margin-right: 4px;">
                <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
              </svg>
              Tweet
            </button>
            <button class="btn btn-card-copy" data-copy-id="${escapeHtml(item.id)}" title="Copy summary text">
              Copy
            </button>
            <a href="${escapeHtml(item.link)}" target="_blank" rel="noopener noreferrer" class="btn-card-link" title="Open in official Google Cloud docs">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>
            </a>
          </div>
        </div>
      </article>
    `;
  }

  function renderGroupedTimeline(items) {
    dom.feedContainer.className = 'feed-container';

    // Group items by date
    const groups = new Map();
    items.forEach(item => {
      if (!groups.has(item.date)) {
        groups.set(item.date, []);
      }
      groups.get(item.date).push(item);
    });

    let html = '';
    groups.forEach((groupItems, dateStr) => {
      const itemsHtml = groupItems.map(item => renderCardHTML(item)).join('');
      html += `
        <section class="date-group">
          <div class="date-group-header">
            <div class="date-group-title">
              <svg class="date-icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect>
                <line x1="16" y1="2" x2="16" y2="6"></line>
                <line x1="8" y1="2" x2="8" y2="6"></line>
                <line x1="3" y1="10" x2="21" y2="10"></line>
              </svg>
              <span>${escapeHtml(dateStr)}</span>
            </div>
            <span class="date-items-count">${groupItems.length} ${groupItems.length === 1 ? 'update' : 'updates'}</span>
          </div>
          <div class="date-group-items">
            ${itemsHtml}
          </div>
        </section>
      `;
    });

    dom.feedContainer.innerHTML = html;
  }

  function renderFlatCards(items) {
    dom.feedContainer.className = 'feed-container view-flat';
    dom.feedContainer.innerHTML = items.map(item => renderCardHTML(item)).join('');
  }

  // --- Selection Management ---
  function toggleItemSelection(id, isSelected) {
    if (isSelected) {
      state.selectedItemIds.add(id);
    } else {
      state.selectedItemIds.delete(id);
    }
    updateSelectionUI();
  }

  function updateSelectionUI() {
    const count = state.selectedItemIds.size;
    dom.selectedCount.textContent = count;
    document.getElementById('selected-text').textContent = count === 1 ? 'update selected' : 'updates selected';

    if (count > 0) {
      dom.selectionBar.classList.add('active');
    } else {
      dom.selectionBar.classList.remove('active');
    }

    // Update card styling and checkbox states
    document.querySelectorAll('.update-card').forEach(card => {
      const id = card.getAttribute('data-item-id');
      const isSelected = state.selectedItemIds.has(id);
      card.classList.toggle('selected', isSelected);
      const cb = card.querySelector('.card-checkbox');
      if (cb) cb.checked = isSelected;
    });
  }

  function clearAllSelection() {
    state.selectedItemIds.clear();
    updateSelectionUI();
  }

  function selectAllVisible() {
    const items = getFilteredItems();
    items.forEach(it => state.selectedItemIds.add(it.id));
    updateSelectionUI();
    showToast(`Selected all ${items.length} visible updates`);
  }

  // --- Tweet Composer Modal ---
  function openTweetModal(items, style = 'standard') {
    if (!items || items.length === 0) return;

    state.modalItems = items;
    state.modalStyle = style;

    // Set template active state
    dom.templateButtons.forEach(btn => {
      btn.classList.toggle('active', btn.dataset.style === style);
    });

    // Populate preview info
    if (items.length === 1) {
      const item = items[0];
      dom.previewCategory.textContent = item.category;
      dom.previewDate.textContent = item.date;
      dom.previewPlainText.textContent = item.plain_text;
      dom.previewCategory.parentElement.parentElement.style.display = 'block';
    } else {
      dom.previewCategory.textContent = `${items.length} Updates`;
      dom.previewDate.textContent = items[0].date;
      dom.previewPlainText.textContent = items.map(it => `• [${it.category}] ${it.plain_text.substring(0, 70)}...`).join('\n');
      dom.previewCategory.parentElement.parentElement.style.display = 'block';
    }

    generateDraftAndSet();
    dom.tweetModal.style.display = 'flex';
    dom.tweetTextarea.focus();
  }

  function generateDraftAndSet() {
    const items = state.modalItems;
    const style = state.modalStyle;

    if (!items || items.length === 0) return;

    let text = '';
    if (items.length === 1) {
      const item = items[0];
      const emoji = {
        Feature: '🚀',
        Announcement: '📢',
        Change: '🔄',
        Security: '🔒',
        Issue: '⚠️'
      }[item.category] || '✨';

      // First sentence or trimmed summary
      const sentences = item.plain_text.split(/(?<=[.!?])\s+/);
      let snippet = sentences[0] || item.plain_text;
      if (snippet.length > 150) {
        snippet = snippet.substring(0, 147) + '...';
      }

      if (style === 'spotlight') {
        text = `${emoji} BigQuery ${item.category} Spotlight (${item.date}):\n\n${snippet}\n\n🔗 ${item.link}\n\n#BigQuery #GoogleCloud #DataEngineering`;
      } else if (style === 'short') {
        text = `BigQuery ${item.category} (${item.date}): ${snippet} ${item.link} #BigQuery`;
      } else { // standard
        text = `${emoji} BigQuery Update (${item.date}) - ${item.category}:\n\n${snippet}\n\n🔗 ${item.link}\n\n#BigQuery #GoogleCloud #DataEngineering`;
      }
    } else {
      // Multiple items
      const dateStr = items[0].date;
      const bullets = items.slice(0, 3).map(it => {
        let sent = it.plain_text.split('.')[0].trim();
        if (sent.length > 50) sent = sent.substring(0, 47) + '...';
        return `• [${it.category}] ${sent}`;
      }).join('\n');
      const moreStr = items.length > 3 ? `\n(+${items.length - 3} more)` : '';
      text = `🚀 BigQuery Updates (${dateStr}):\n\n${bullets}${moreStr}\n\n🔗 ${items[0].link}\n\n#BigQuery #GoogleCloud`;
    }

    dom.tweetTextarea.value = text;
    updateCharCounter();
  }

  function updateCharCounter() {
    const text = dom.tweetTextarea.value;
    const count = text.length;
    dom.charCount.textContent = count;

    const percentage = Math.min(100, (count / 280) * 100);
    dom.charProgressFill.style.width = `${percentage}%`;

    dom.charCount.parentElement.classList.toggle('over-limit', count > 280);
    dom.charProgressFill.classList.toggle('warning', count >= 240 && count <= 280);
    dom.charProgressFill.classList.toggle('danger', count > 280);
  }

  function closeTweetModal() {
    dom.tweetModal.style.display = 'none';
  }

  function postToTwitter() {
    const text = dom.tweetTextarea.value.trim();
    if (!text) {
      showToast('Tweet content is empty!', '⚠️');
      return;
    }

    const intentUrl = `https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}`;
    window.open(intentUrl, '_blank', 'noopener,noreferrer,width=600,height=480');
    showToast('Opening Twitter / X Composer...', '🚀');
  }

  async function copyToClipboard(text, successMsg = 'Copied to clipboard!') {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        // Fallback
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
      }
      showToast(successMsg, '📋');
    } catch (err) {
      console.error('Clipboard copy error:', err);
      showToast('Failed to copy to clipboard', '❌');
    }
  }

  // --- Event Listeners Setup ---
  function setupEventListeners() {
    // Theme toggle
    dom.themeToggleBtn.addEventListener('click', toggleTheme);

    // Refresh button
    dom.refreshBtn.addEventListener('click', () => fetchFeed(true));

    // Retry button
    dom.retryBtn.addEventListener('click', () => fetchFeed(true));

    // Search input (instant debounced)
    let searchDebounceTimer;
    dom.searchInput.addEventListener('input', (e) => {
      clearTimeout(searchDebounceTimer);
      searchDebounceTimer = setTimeout(() => {
        state.searchQuery = e.target.value.trim();
        dom.clearSearchBtn.style.display = state.searchQuery ? 'block' : 'none';
        renderFeed();
      }, 150);
    });

    dom.clearSearchBtn.addEventListener('click', () => {
      dom.searchInput.value = '';
      state.searchQuery = '';
      dom.clearSearchBtn.style.display = 'none';
      renderFeed();
      dom.searchInput.focus();
    });

    // Reset filters
    dom.resetFiltersBtn.addEventListener('click', () => {
      state.searchQuery = '';
      dom.searchInput.value = '';
      dom.clearSearchBtn.style.display = 'none';
      state.activeCategory = 'All';
      document.querySelectorAll('.pill').forEach(p => {
        p.classList.toggle('active', p.dataset.category === 'All');
      });
      renderFeed();
    });

    // Category pills click
    dom.categoryPills.addEventListener('click', (e) => {
      const pill = e.target.closest('.pill');
      if (!pill) return;
      const category = pill.dataset.category;
      state.activeCategory = category;

      document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
      pill.classList.add('active');

      renderFeed();
    });

    // View toggle (Grouped vs Flat)
    dom.viewGroupedBtn.addEventListener('click', () => {
      state.viewMode = 'grouped';
      dom.viewGroupedBtn.classList.add('active');
      dom.viewFlatBtn.classList.remove('active');
      renderFeed();
    });

    dom.viewFlatBtn.addEventListener('click', () => {
      state.viewMode = 'flat';
      dom.viewFlatBtn.classList.add('active');
      dom.viewGroupedBtn.classList.remove('active');
      renderFeed();
    });

    // Select all visible
    dom.selectAllVisibleBtn.addEventListener('click', selectAllVisible);

    // Delegated clicks on feed container (checkboxes, tweet buttons, copy buttons)
    dom.feedContainer.addEventListener('click', (e) => {
      // Checkbox click
      const cb = e.target.closest('.card-checkbox');
      if (cb) {
        const id = cb.dataset.id;
        toggleItemSelection(id, cb.checked);
        return;
      }

      // Tweet button click on card
      const tweetBtn = e.target.closest('[data-tweet-id]');
      if (tweetBtn) {
        const id = tweetBtn.dataset.tweetId;
        const item = (state.feedData && state.feedData.items) ? state.feedData.items.find(it => it.id === id) : null;
        if (item) {
          openTweetModal([item]);
        }
        return;
      }

      // Copy button click on card
      const copyBtn = e.target.closest('[data-copy-id]');
      if (copyBtn) {
        const id = copyBtn.dataset.copyId;
        const item = (state.feedData && state.feedData.items) ? state.feedData.items.find(it => it.id === id) : null;
        if (item) {
          copyToClipboard(`${item.category} (${item.date}):\n${item.plain_text}\n\n${item.link}`, 'Update copied to clipboard!');
        }
        return;
      }
    });

    // Selection Bar Actions
    dom.clearSelectionBtn.addEventListener('click', clearAllSelection);

    dom.tweetSelectedBtn.addEventListener('click', () => {
      const selected = (state.feedData && state.feedData.items)
        ? state.feedData.items.filter(it => state.selectedItemIds.has(it.id))
        : [];
      if (selected.length > 0) {
        openTweetModal(selected);
      }
    });

    dom.copySelectedBtn.addEventListener('click', () => {
      const selected = (state.feedData && state.feedData.items)
        ? state.feedData.items.filter(it => state.selectedItemIds.has(it.id))
        : [];
      if (selected.length === 0) return;
      
      const combined = selected.map(it => `[${it.category} - ${it.date}]\n${it.plain_text}\nLink: ${it.link}`).join('\n\n---\n\n');
      copyToClipboard(combined, `Copied ${selected.length} updates to clipboard!`);
    });

    // Modal Actions
    dom.closeModalBtn.addEventListener('click', closeTweetModal);
    dom.tweetModal.addEventListener('click', (e) => {
      if (e.target === dom.tweetModal) closeTweetModal();
    });

    dom.tweetTextarea.addEventListener('input', updateCharCounter);

    dom.modalTweetBtn.addEventListener('click', postToTwitter);

    dom.modalCopyBtn.addEventListener('click', () => {
      copyToClipboard(dom.tweetTextarea.value, 'Tweet draft copied to clipboard!');
    });

    // Modal style templates
    dom.templateButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        dom.templateButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        state.modalStyle = btn.dataset.style;
        generateDraftAndSet();
      });
    });

    // Keyboard Shortcuts
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && dom.tweetModal.style.display === 'flex') {
        closeTweetModal();
      }
      if (e.key === '/' && document.activeElement !== dom.searchInput && document.activeElement !== dom.tweetTextarea) {
        e.preventDefault();
        dom.searchInput.focus();
      }
    });
  }

  // --- Initialize App ---
  function init() {
    initTheme();
    setupEventListeners();
    fetchFeed(false);
  }

  // Start on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
