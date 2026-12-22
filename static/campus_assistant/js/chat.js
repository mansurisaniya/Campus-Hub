// CampusHub Campus Assistant – Frontend UI, Formatting, History & API Interaction

document.addEventListener('DOMContentLoaded', () => {
  const STORAGE_THEME_KEY = 'campushub_assistant_theme';
  const STORAGE_HISTORY_KEY = 'campushub_assistant_chats_v1';
  const MAX_SAVED_CHATS = 10;

  const container = document.getElementById('assistant-container');
  const assistantSidebar = document.getElementById('assistant-sidebar');
  const hamburgerBtn = document.getElementById('hamburger-btn');
  const sidebarCloseBtn = document.getElementById('sidebar-close-btn');
  const overlay = document.getElementById('overlay');

  const assistantBody = document.getElementById('assistant-body');
  const welcomeScreen = document.getElementById('welcome-screen');
  const chatSection = document.getElementById('chat-section');

  const input = document.getElementById('chat-input');
  const sendBtn = document.getElementById('send-btn');
  const charCount = document.getElementById('char-count');

  const newChatBtn = document.getElementById('new-chat-btn');
  const headerNewChatBtn = document.getElementById('header-new-chat-btn');
  const sidebarTopicsToggle = document.getElementById('sidebar-topics-toggle');
  const sidebarTopicsList = document.getElementById('sidebar-topics-list');
  const topicSearchInput = document.getElementById('topic-search');

  const recentChatsSection = document.getElementById('recent-chats-section');
  const recentChatsList = document.getElementById('recent-chats-list');
  const clearHistoryBtn = document.getElementById('clear-history-btn');

  const themeToggleBtn = document.getElementById('theme-toggle-btn');
  const themeToggleIcon = document.getElementById('theme-toggle-icon');

  const apiUrl = (container && container.dataset.apiUrl) || '/assistant/api/';
  let isSending = false;
  let activeChatId = null;

  const getCsrfToken = () => {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  };

  // ── Theme Toggle ───────────────────────────────────────
  function applyTheme(theme) {
    const isDark = theme === 'dark';
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
    if (themeToggleIcon) {
      themeToggleIcon.className = isDark ? 'bi bi-sun' : 'bi bi-moon-stars';
    }
    try {
      localStorage.setItem(STORAGE_THEME_KEY, isDark ? 'dark' : 'light');
    } catch (_) {
      // Ignore storage failures in restricted contexts
    }
  }

  try {
    const savedTheme = localStorage.getItem(STORAGE_THEME_KEY);
    if (savedTheme === 'dark' || savedTheme === 'light') {
      applyTheme(savedTheme);
    }
  } catch (_) {}

  if (themeToggleBtn) {
    themeToggleBtn.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme');
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  }

  // ── Mobile Sidebar Drawer ──────────────────────────────
  function openSidebar() {
    if (assistantSidebar) assistantSidebar.classList.add('open');
    if (overlay) overlay.classList.add('show');
  }

  function closeSidebar() {
    if (assistantSidebar) assistantSidebar.classList.remove('open');
    if (overlay) overlay.classList.remove('show');
  }

  if (hamburgerBtn) hamburgerBtn.addEventListener('click', openSidebar);
  if (sidebarCloseBtn) sidebarCloseBtn.addEventListener('click', closeSidebar);
  if (overlay) overlay.addEventListener('click', closeSidebar);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeSidebar();
  });

  // Sidebar topics collapse toggle
  if (sidebarTopicsToggle && sidebarTopicsList) {
    sidebarTopicsToggle.addEventListener('click', () => {
      const expanded = sidebarTopicsToggle.getAttribute('aria-expanded') === 'true';
      sidebarTopicsToggle.setAttribute('aria-expanded', String(!expanded));
      sidebarTopicsList.style.display = expanded ? 'none' : 'flex';
    });
  }

  // Sidebar live topic filter
  if (topicSearchInput && sidebarTopicsList) {
    topicSearchInput.addEventListener('input', () => {
      const term = topicSearchInput.value.trim().toLowerCase();
      if (term && sidebarTopicsToggle && sidebarTopicsToggle.getAttribute('aria-expanded') === 'false') {
        sidebarTopicsToggle.setAttribute('aria-expanded', 'true');
        sidebarTopicsList.style.display = 'flex';
      }
      Array.from(sidebarTopicsList.children).forEach((li) => {
        const text = (li.textContent || '').toLowerCase();
        li.style.display = text.includes(term) ? '' : 'none';
      });
    });
  }

  // ── Local Chat History ─────────────────────────────────
  function readHistory() {
    try {
      const raw = localStorage.getItem(STORAGE_HISTORY_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (_) {
      return [];
    }
  }

  function writeHistory(items) {
    try {
      localStorage.setItem(STORAGE_HISTORY_KEY, JSON.stringify(items.slice(0, MAX_SAVED_CHATS)));
    } catch (_) {}
  }

  function renderHistorySidebar() {
    if (!recentChatsSection || !recentChatsList) return;
    const history = readHistory();
    recentChatsList.innerHTML = '';

    if (history.length === 0) {
      recentChatsSection.style.display = 'none';
      return;
    }

    recentChatsSection.style.display = 'block';
    history.forEach((session) => {
      const li = document.createElement('li');
      li.className = 'recent-chat-item';

      const loadBtn = document.createElement('button');
      loadBtn.type = 'button';
      loadBtn.className = `recent-chat-btn${session.id === activeChatId ? ' active' : ''}`;
      loadBtn.title = session.title;
      const icon = document.createElement('i');
      icon.className = 'bi bi-chat-left-text';
      const label = document.createElement('span');
      label.textContent = session.title;
      loadBtn.appendChild(icon);
      loadBtn.appendChild(label);
      loadBtn.addEventListener('click', () => loadSavedChat(session.id));

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'recent-chat-del';
      delBtn.title = 'Delete chat';
      delBtn.setAttribute('aria-label', 'Delete chat');
      delBtn.innerHTML = '<i class="bi bi-trash3"></i>';
      delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteSavedChat(session.id);
      });

      li.appendChild(loadBtn);
      li.appendChild(delBtn);
      recentChatsList.appendChild(li);
    });
  }

  function saveMessageToHistory(entry) {
    const history = readHistory();
    if (!activeChatId) {
      activeChatId = `chat_${Date.now()}`;
    }

    let session = history.find((item) => item.id === activeChatId);
    if (!session) {
      session = {
        id: activeChatId,
        title: entry.role === 'user' ? entry.text.slice(0, 42) : 'Campus Chat',
        messages: [],
      };
      history.unshift(session);
    } else if (session.title === 'Campus Chat' && entry.role === 'user') {
      session.title = entry.text.slice(0, 42);
    }

    session.messages.push(entry);
    // Keep most recently updated session at top
    const reordered = [session, ...history.filter((item) => item.id !== activeChatId)];
    writeHistory(reordered);
    renderHistorySidebar();
  }

  function loadSavedChat(chatId) {
    const history = readHistory();
    const session = history.find((item) => item.id === chatId);
    if (!session || !chatSection) return;

    activeChatId = session.id;
    chatSection.innerHTML = '';
    showChatView();

    session.messages.forEach((msg, idx) => {
      const isLastAssistant = idx === session.messages.length - 1 && msg.role === 'assistant';
      appendMessage(msg.text, msg.role, {
        isError: Boolean(msg.isError),
        links: msg.links || [],
        suggestions: isLastAssistant ? (msg.suggestions || []) : [],
        time: msg.time,
        skipHistory: true,
      });
    });

    renderHistorySidebar();
    closeSidebar();
  }

  function deleteSavedChat(chatId) {
    const remaining = readHistory().filter((item) => item.id !== chatId);
    writeHistory(remaining);
    if (activeChatId === chatId) {
      resetChat();
    } else {
      renderHistorySidebar();
    }
  }

  if (clearHistoryBtn) {
    clearHistoryBtn.addEventListener('click', () => {
      writeHistory([]);
      resetChat();
    });
  }

  // ── Composer State ─────────────────────────────────────
  function syncComposerState() {
    if (!input) return;
    input.style.height = 'auto';
    input.style.height = `${Math.min(input.scrollHeight, 132)}px`;
    const length = input.value.length;
    if (charCount) charCount.textContent = `${length} / 500`;
    if (sendBtn) sendBtn.disabled = isSending || input.value.trim().length === 0;
  }

  if (input) {
    input.addEventListener('input', syncComposerState);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        const msg = input.value.trim();
        if (msg) sendMessage(msg);
      }
    });
  }

  if (sendBtn) {
    sendBtn.addEventListener('click', () => {
      if (!input) return;
      const msg = input.value.trim();
      if (msg) sendMessage(msg);
    });
  }

  function scrollToBottom() {
    if (assistantBody) {
      assistantBody.scrollTo({ top: assistantBody.scrollHeight, behavior: 'smooth' });
    }
  }

  function formatTime(isoOrDate) {
    const dt = isoOrDate ? new Date(isoOrDate) : new Date();
    return dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  function createAvatar(role) {
    const avatar = document.createElement('span');
    avatar.className = 'message-avatar';
    const icon = document.createElement('i');
    icon.className = role === 'user' ? 'bi bi-person-fill' : 'bi bi-robot';
    avatar.appendChild(icon);
    return avatar;
  }

  // Safe DOM-based formatter for multi-line assistant replies
  function renderFormattedText(containerEl, text) {
    const lines = String(text || '').split('\n');
    let currentList = null;
    let lastListItem = null;

    const flushList = () => {
      if (currentList) {
        containerEl.appendChild(currentList);
        currentList = null;
        lastListItem = null;
      }
    };

    lines.forEach((rawLine) => {
      const trimmed = rawLine.trim();
      if (!trimmed) {
        flushList();
        return;
      }

      if (trimmed.startsWith('• ')) {
        if (!currentList) {
          currentList = document.createElement('ul');
          currentList.className = 'msg-block msg-list';
        }
        const li = document.createElement('li');
        li.textContent = trimmed.slice(2);
        currentList.appendChild(li);
        lastListItem = li;
        return;
      }

      if ((rawLine.startsWith('  ') || rawLine.startsWith('    ')) && lastListItem) {
        const sub = document.createElement('span');
        sub.className = 'msg-subline';
        sub.textContent = trimmed;
        lastListItem.appendChild(sub);
        return;
      }

      flushList();

      if (trimmed.endsWith(':') && trimmed.length <= 70) {
        const heading = document.createElement('p');
        heading.className = 'msg-block msg-heading';
        heading.textContent = trimmed;
        containerEl.appendChild(heading);
      } else {
        const para = document.createElement('p');
        para.className = 'msg-block msg-para';
        para.textContent = trimmed;
        containerEl.appendChild(para);
      }
    });

    flushList();
  }

  function clearFollowupChips() {
    if (!chatSection) return;
    chatSection.querySelectorAll('.followup-chips').forEach((el) => el.remove());
  }

  function appendMessage(text, role, options = {}) {
    if (!chatSection) return;
    const {
      isError = false,
      links = [],
      suggestions = [],
      time = new Date().toISOString(),
      skipHistory = false,
    } = options;

    if (role === 'user') {
      clearFollowupChips();
    }

    const row = document.createElement('div');
    row.className = `message-row ${role}`;

    const col = document.createElement('div');
    col.className = 'message-col';

    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${role}${isError ? ' is-error' : ''}`;
    if (role === 'assistant' && !isError) {
      renderFormattedText(bubble, text);
    } else {
      bubble.textContent = text;
    }
    col.appendChild(bubble);

    // Clickable CampusHub portal links
    if (role === 'assistant' && Array.isArray(links) && links.length > 0) {
      const linksRow = document.createElement('div');
      linksRow.className = 'message-links';
      links.forEach((lnk) => {
        if (!lnk || !lnk.url || !lnk.label) return;
        const a = document.createElement('a');
        a.className = 'portal-link-pill';
        a.href = lnk.url;
        a.innerHTML = '';
        const span = document.createElement('span');
        span.textContent = lnk.label;
        const arrow = document.createElement('i');
        arrow.className = 'bi bi-arrow-up-right';
        a.appendChild(span);
        a.appendChild(arrow);
        linksRow.appendChild(a);
      });
      if (linksRow.children.length > 0) col.appendChild(linksRow);
    }

    // Timestamp + Copy action
    const meta = document.createElement('div');
    meta.className = 'message-meta';
    const timeEl = document.createElement('span');
    timeEl.textContent = formatTime(time);
    meta.appendChild(timeEl);

    if (role === 'assistant' && !isError) {
      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'copy-btn';
      copyBtn.innerHTML = '<i class="bi bi-clipboard"></i><span>Copy</span>';
      copyBtn.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(text);
          copyBtn.innerHTML = '<i class="bi bi-check2"></i><span>Copied</span>';
          setTimeout(() => {
            copyBtn.innerHTML = '<i class="bi bi-clipboard"></i><span>Copy</span>';
          }, 1500);
        } catch (_) {}
      });
      meta.appendChild(copyBtn);
    }
    col.appendChild(meta);

    // Follow-up quick suggestion chips
    if (role === 'assistant' && Array.isArray(suggestions) && suggestions.length > 0) {
      const chipsWrap = document.createElement('div');
      chipsWrap.className = 'followup-chips';
      suggestions.forEach((label) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'followup-chip';
        chip.textContent = label;
        chip.addEventListener('click', () => sendMessage(label));
        chipsWrap.appendChild(chip);
      });
      col.appendChild(chipsWrap);
    }

    if (role === 'assistant') {
      row.appendChild(createAvatar('assistant'));
      row.appendChild(col);
    } else {
      row.appendChild(col);
      row.appendChild(createAvatar('user'));
    }

    chatSection.appendChild(row);
    scrollToBottom();

    if (!skipHistory) {
      saveMessageToHistory({ role, text, isError, links, suggestions, time });
    }
  }

  function showTyping() {
    if (!chatSection) return;
    removeTyping();
    const row = document.createElement('div');
    row.className = 'message-row assistant';
    row.id = 'typing-indicator';

    const bubble = document.createElement('div');
    bubble.className = 'typing-bubble';
    bubble.setAttribute('aria-label', 'Assistant is typing');
    for (let i = 0; i < 3; i += 1) {
      const dot = document.createElement('span');
      dot.className = 'typing-dot';
      bubble.appendChild(dot);
    }

    row.appendChild(createAvatar('assistant'));
    row.appendChild(bubble);
    chatSection.appendChild(row);
    scrollToBottom();
  }

  function removeTyping() {
    const existing = document.getElementById('typing-indicator');
    if (existing) existing.remove();
  }

  function showChatView() {
    if (welcomeScreen) welcomeScreen.style.display = 'none';
    if (chatSection) chatSection.style.display = 'flex';
  }

  function resetChat() {
    activeChatId = null;
    if (chatSection) {
      chatSection.innerHTML = '';
      chatSection.style.display = 'none';
    }
    if (welcomeScreen) welcomeScreen.style.display = 'block';
    if (input) {
      input.value = '';
      syncComposerState();
      input.focus();
    }
    renderHistorySidebar();
    closeSidebar();
  }

  async function sendMessage(rawMessage) {
    const message = (rawMessage || '').trim();
    if (!message || isSending) return;

    isSending = true;
    showChatView();
    appendMessage(message, 'user');

    if (input) {
      input.value = '';
    }
    syncComposerState();
    showTyping();

    try {
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify({ question: message }),
        credentials: 'same-origin',
      });

      const data = await response.json().catch(() => ({}));
      removeTyping();

      if (response.ok && data.answer) {
        appendMessage(data.answer, 'assistant', {
          links: data.links || [],
          suggestions: data.suggestions || [],
        });
      } else {
        const errText = data.error || 'Sorry, something went wrong. Please try again.';
        appendMessage(errText, 'assistant', { isError: true });
      }
    } catch (_) {
      removeTyping();
      appendMessage('Network error. Please check your connection and try again.', 'assistant', { isError: true });
    } finally {
      isSending = false;
      syncComposerState();
    }
  }

  // Welcome cards & sidebar quick topics
  document.querySelectorAll('.topic-card, .sidebar-topics-list .topic-item').forEach((btn) => {
    btn.addEventListener('click', () => {
      const topic = btn.dataset.topic;
      if (topic) {
        closeSidebar();
        sendMessage(topic);
      }
    });
  });

  if (newChatBtn) newChatBtn.addEventListener('click', resetChat);
  if (headerNewChatBtn) headerNewChatBtn.addEventListener('click', resetChat);

  renderHistorySidebar();
  syncComposerState();
});
