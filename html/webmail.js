let webmailState = {
    currentFolder: 'INBOX',
    messages: [],
    selectedMessage: null,
    currentPage: 1,
    pageSize: 50,
    totalMessages: 0,
    unreadCount: 0,
    folders: [],
    searchQuery: '',
    isLoading: false
};

window.renderWebmail = async (container) => {
    webmailState.currentFolder = 'INBOX';
    webmailState.currentPage = 1;
    webmailState.searchQuery = '';
    webmailState.selectedMessage = null;
    container.innerHTML = getWebmailHTML();
    initWebmailUI();
    await loadFolders();
    await loadMessages();
    await loadUnreadCount();
};

function getWebmailHTML() {
    const isKo = state.currentLang === 'ko';
    const guideHtml = isKo ? `
    <div class="card" style="border: 1px solid rgba(212,175,55,0.15); background: rgba(212,175,55,0.02); border-radius: 12px; padding: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.15);">
        <h3 style="margin-top: 0; color: var(--accent-gold); display: flex; align-items: center; gap: 8px; font-size: 1.1rem; border-bottom: 1px solid var(--border-light); padding-bottom: 10px;">
            📬 웹메일 빠른 시작 가이드
        </h3>
        <div style="font-size: 0.85rem; line-height: 1.6; color: var(--text-secondary);">
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">1. 이메일 확인 및 관리</b>
                왼쪽 사이드바의 폴더 패널을 사용하여 받은 편지함, 보낸 편지함, 임시 보관함, 스팸함, 휴지통을 탐색할 수 있습니다. 읽지 않은 메시지는 골드 색상으로 표시됩니다.
            </div>
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">2. 메시지 보내기</b>
                사이드바 또는 툴바에서 <span style="color: var(--accent-gold); font-weight: bold;">편지 쓰기</span> 버튼을 클릭하여 새 이메일 편집기를 엽니다. 쉼표(,)로 구분하여 여러 수신자 주소를 입력할 수 있습니다.
            </div>
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">3. 비밀번호 업데이트</b>
                보안을 위해 언제든지 웹메일 로그인 비밀번호를 변경할 수 있습니다. 오른쪽 상단 툴바에서 프로필 배지를 클릭하여 <b>내 프로필</b> 모달을 열고 "웹메일 비밀번호 변경" 섹션을 작성하십시오.
            </div>
            <div style="border-top: 1px dashed var(--border-light); padding-top: 12px; font-size: 0.8rem; color: var(--accent-gold); font-style: italic;">
                💡 <b>팁:</b> 공식 TeloXLife 시스템 업데이트, 직급 달성 및 트랜잭션 보고서를 수신하기 위해 수시로 편지함을 확인하십시오.
            </div>
        </div>
    </div>
    ` : `
    <div class="card" style="border: 1px solid rgba(212,175,55,0.15); background: rgba(212,175,55,0.02); border-radius: 12px; padding: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.15);">
        <h3 style="margin-top: 0; color: var(--accent-gold); display: flex; align-items: center; gap: 8px; font-size: 1.1rem; border-bottom: 1px solid var(--border-light); padding-bottom: 10px;">
            📬 Webmail Quick Start Guide
        </h3>
        <div style="font-size: 0.85rem; line-height: 1.6; color: var(--text-secondary);">
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">1. Checking and Organizing Emails</b>
                Use the folders panel on the left sidebar to navigate your inbox, sent items, drafts, spam, and trash. Unread messages are marked with a gold indicator.
            </div>
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">2. Sending Messages</b>
                Click the <span style="color: var(--accent-gold); font-weight: bold;">Compose</span> button in the sidebar or toolbar to open the new email editor. You can input multiple recipient addresses separated by commas.
            </div>
            <div style="margin-bottom: 15px;">
                <b style="color: var(--text-primary); display: block; margin-bottom: 4px;">3. Updating Your Password</b>
                For your security, you can change your Webmail login password at any time. Simply click your profile badge at the top-right toolbar to open the <b>My Profile</b> modal, and fill in the "Change Webmail Password" section.
            </div>
            <div style="border-top: 1px dashed var(--border-light); padding-top: 12px; font-size: 0.8rem; color: var(--accent-gold); font-style: italic;">
                💡 <b>Tip:</b> Make sure to check your inbox regularly for official TeloXLife system updates, rank achievements, and transaction reports.
            </div>
        </div>
    </div>
    `;

    return `
<div class="webmail-app">
    <div class="webmail-sidebar">
        <div class="webmail-header">
            <h2>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path>
                    <polyline points="22,6 12,13 2,6"></polyline>
                </svg>
                TeloxLife Mail
            </h2>
            <button class="btn-compose" onclick="showComposeModal()">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16">
                    <line x1="22" y1="2" x2="11" y2="13"></line>
                    <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                </svg>
                <span data-i18n="webmail.compose">Compose</span>
            </button>
        </div>
        <div class="webmail-folders">
            <h3 data-i18n="webmail.folders">Folders</h3>
            <ul id="folder-list" class="folder-list">
                <li data-folder="INBOX" class="folder-item active">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2"></path>
                    </svg>
                    <span data-i18n="webmail.inbox">Inbox</span>
                    <span class="folder-count" id="count-INBOX">0</span>
                </li>
                <li data-folder="SENT" class="folder-item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <line x1="22" y1="2" x2="11" y2="13"></line>
                        <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                    </svg>
                    <span data-i18n="webmail.sent">Sent</span>
                    <span class="folder-count" id="count-SENT">0</span>
                </li>
                <li data-folder="DRAFTS" class="folder-item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <path d="M11 4a2 2 0 1 1-4 0 2 2 0 0 1 4 0z"></path>
                        <path d="M7 8.5v14"></path>
                        <path d="M17 8.5v14"></path>
                    </svg>
                    <span data-i18n="webmail.drafts">Drafts</span>
                    <span class="folder-count" id="count-DRAFTS">0</span>
                </li>
                <li data-folder="TRASH" class="folder-item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <polyline points="3 6 5 6 21 6"></polyline>
                        <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                    </svg>
                    <span data-i18n="webmail.trash">Trash</span>
                    <span class="folder-count" id="count-TRASH">0</span>
                </li>
                <li data-folder="JUNK" class="folder-item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="4.93" y1="4.93" x2="19.07" y2="19.07"></line>
                    </svg>
                    <span data-i18n="webmail.junk">Junk</span>
                    <span class="folder-count" id="count-JUNK">0</span>
                </li>
            </ul>
        </div>
        <div class="webmail-quota">
            <span data-i18n="webmail.storage">Storage</span>
            <div class="quota-bar">
                <div class="quota-fill" id="quota-fill" style="width: 0%"></div>
            </div>
            <span class="quota-text" id="quota-text">0 MB / 1024 MB</span>
        </div>
    </div>
    <div class="webmail-message-list">
        <div class="message-list-header">
            <div class="list-search">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                    <circle cx="11" cy="11" r="8"></circle>
                    <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                </svg>
                <input type="text" id="message-search" placeholder="Search emails..." oninput="debounceSearch(this.value)">
            </div>
            <select id="folder-filter" onchange="filterChanged(this.value)">
                <option value="all" data-i18n="webmail.all_folders">All Folders</option>
                <option value="inbox" data-i18n="webmail.inbox">Inbox</option>
                <option value="sent" data-i18n="webmail.sent">Sent</option>
                <option value="drafts" data-i18n="webmail.drafts">Drafts</option>
                <option value="trash" data-i18n="webmail.trash">Trash</option>
                <option value="junk" data-i18n="webmail.junk">Junk</option>
            </select>
        </div>
        <div class="message-list-toolbar">
            <div class="toolbar-left">
                <label class="checkbox-container">
                    <input type="checkbox" id="select-all" onchange="toggleSelectAll()">
                    <span class="checkmark"></span>
                </label>
                <span id="selected-count" class="selected-count"></span>
            </div>
            <div class="toolbar-right">
                <button class="btn-icon" onclick="refreshMessages()" title="Refresh">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <polyline points="23 4 23 10 17 10"></polyline>
                        <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>
                    </svg>
                </button>
                <button class="btn-icon" onclick="showComposeModal()" title="Compose">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18">
                        <line x1="22" y1="2" x2="11" y2="13"></line>
                        <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                    </svg>
                </button>
            </div>
        </div>
        <div class="messages-container" id="messages-container">
            <div class="loading-indicator" id="loading-indicator" style="display:none;">
                <div class="spinner"></div>
                <span data-i18n="webmail.loading">Loading...</span>
            </div>
            <table class="messages-table" id="messages-table">
                <thead>
                    <tr>
                        <th><input type="checkbox" id="thead-select-all" onchange="toggleSelectAll()"></th>
                        <th data-i18n="webmail.from">From</th>
                        <th data-i18n="webmail.subject">Subject</th>
                        <th data-i18n="webmail.date">Date</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody id="messages-body"></tbody>
            </table>
            <div class="empty-state" id="empty-state" style="display:none;">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="64" height="64">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1-.9 2-2-2z"></path>
                    <polyline points="22,6 12,13 2,6"></polyline>
                </svg>
                <p data-i18n="webmail.no_messages">No messages in this folder</p>
            </div>
            <div class="pagination" id="pagination" style="display:none;">
                <button class="btn-secondary" id="prev-page" onclick="changePage(-1)" data-i18n="webmail.prev">Previous</button>
                <span id="page-info"></span>
                <button class="btn-secondary" id="next-page" onclick="changePage(1)" data-i18n="webmail.next">Next</button>
            </div>
        </div>
    </div>
    <div class="webmail-message-detail" id="message-detail">
        <div class="detail-placeholder" id="detail-placeholder" style="display: flex; flex-direction: column; align-items: stretch; padding: 25px; text-align: left; overflow-y: auto;">
            <div style="text-align: center; margin-bottom: 25px; display: flex; flex-direction: column; align-items: center; justify-content: center;">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="56" height="56" style="color: var(--accent-gold); margin-bottom: 12px;">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path>
                    <polyline points="22,6 12,13 2,6"></polyline>
                </svg>
                <p style="margin: 0; font-size: 0.95rem; font-weight: 600; color: var(--text-primary);" data-i18n="webmail.select_message">Select a message to read</p>
            </div>
            ${guideHtml}
        </div>
        <div class="detail-content" id="detail-content" style="display: none; padding: 20px; overflow-y: auto; height: 100%;">
            <div class="detail-header" style="border-bottom: 1px solid var(--border-light); padding-bottom: 15px; margin-bottom: 15px;">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px; flex-wrap: wrap; gap: 10px;">
                    <h2 id="detail-subject" style="margin: 0; font-size: 1.2rem; color: var(--text-primary); flex: 1; min-width: 200px;"></h2>
                    <div class="detail-actions" style="display: flex; gap: 6px; flex-wrap: wrap;">
                        <button class="btn-outline" style="padding: 5px 10px; font-size: 0.75rem;" onclick="replyToMessage()">
                            ↩️ Reply
                        </button>
                        <button class="btn-outline" style="padding: 5px 10px; font-size: 0.75rem;" onclick="forwardMessage()">
                            ➡️ Forward
                        </button>
                        <button class="btn-outline" style="padding: 5px 10px; font-size: 0.75rem;" onclick="toggleMessageFlag()">
                            🏳️ <span id="flag-text">Flag</span>
                        </button>
                        <button class="btn-outline" style="padding: 5px 10px; font-size: 0.75rem;" onclick="markAsRead()">
                            📖 <span id="read-text">Mark Read</span>
                        </button>
                        <button class="btn-outline" style="padding: 5px 10px; font-size: 0.75rem; color: #ef4444; border-color: rgba(239, 68, 68, 0.2);" onclick="moveMessageToTrash()">
                            🗑️ Delete
                        </button>
                    </div>
                </div>
                <div style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 5px;">
                    <strong>From:</strong> <span id="detail-from" style="color: var(--accent-gold);"></span>
                </div>
                <div id="detail-to" style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 5px;"></div>
                <div id="detail-date" style="font-size: 0.75rem; color: var(--text-secondary);"></div>
            </div>
            <div id="detail-body" class="detail-body" style="font-size: 0.9rem; line-height: 1.6; white-space: pre-wrap; color: var(--text-primary); min-height: 200px; padding: 10px 0;"></div>
        </div>
    </div>
</div>
<div class="modal-overlay" id="compose-modal" style="display:none;">
    <div class="modal compose-modal">
        <div class="modal-header">
            <h3 data-i18n="webmail.compose">Compose New Email</h3>
            <button class="modal-close" onclick="closeComposeModal()">&times;</button>
        </div>
        <form id="compose-form">
            <div class="form-group">
                <label data-i18n="webmail.to">To</label>
                <input type="email" id="compose-to" required placeholder="recipient@example.com">
            </div>
            <div class="form-group">
                <label data-i18n="webmail.cc">CC</label>
                <input type="email" id="compose-cc" placeholder="cc@example.com">
            </div>
            <div class="form-group">
                <label data-i18n="webmail.subject">Subject</label>
                <input type="text" id="compose-subject" required placeholder="Email subject">
            </div>
            <div class="form-group">
                <label data-i18n="webmail.body">Message</label>
                <textarea id="compose-body" rows="12" placeholder="Write your message here..."></textarea>
            </div>
            <div class="form-actions">
                <button type="button" class="btn-secondary" onclick="closeComposeModal()" data-i18n="webmail.cancel">Cancel</button>
                <button type="button" class="btn-secondary" onclick="saveDraft()" data-i18n="webmail.save_draft">Save Draft</button>
                <button type="submit" class="btn-primary" data-i18n="webmail.send">Send</button>
            </div>
        </form>
    </div>
</div>
<div class="modal-overlay" id="reply-modal" style="display:none;">
    <div class="modal compose-modal">
        <div class="modal-header">
            <h3 id="reply-modal-title">Reply to Email</h3>
            <button class="modal-close" onclick="closeReplyModal()">&times;</button>
        </div>
        <form id="reply-form">
            <div class="form-group">
                <label data-i18n="webmail.to">To</label>
                <input type="email" id="reply-to" required placeholder="recipient@example.com">
            </div>
            <div class="form-group">
                <label data-i18n="webmail.subject">Subject</label>
                <input type="text" id="reply-subject" required placeholder="Email subject">
            </div>
            <div class="form-group">
                <label data-i18n="webmail.body">Message</label>
                <textarea id="reply-body" rows="12" placeholder="Write your message here..."></textarea>
            </div>
            <div class="form-actions">
                <button type="button" class="btn-secondary" onclick="closeReplyModal()" data-i18n="webmail.cancel">Cancel</button>
                <button type="submit" class="btn-primary">Send</button>
            </div>
        </form>
    </div>
</div>`;
}

function initWebmailUI() {
    document.querySelectorAll('.folder-item').forEach(item => {
        item.addEventListener('click', () => selectFolder(item.dataset.folder));
    });
    window.debounceSearch = debounce(async (query) => {
        webmailState.searchQuery = query;
        webmailState.currentPage = 1;
        await loadMessages();
    }, 300);
    document.getElementById('thead-select-all').addEventListener('change', toggleSelectAll);
    document.getElementById('select-all').addEventListener('change', toggleSelectAll);

    const compForm = document.getElementById('compose-form');
    if (compForm) {
        compForm.addEventListener('submit', handleComposeSubmit);
    }
    const repForm = document.getElementById('reply-form');
    if (repForm) {
        repForm.addEventListener('submit', handleReplySubmit);
    }
}

function selectFolder(folder) {
    webmailState.currentFolder = folder;
    webmailState.currentPage = 1;
    webmailState.selectedMessage = null;
    webmailState.searchQuery = '';
    document.getElementById('message-search').value = '';
    document.getElementById('folder-filter').value = folder.toLowerCase();
    document.querySelectorAll('.folder-item').forEach(item => {
        item.classList.toggle('active', item.dataset.folder === folder);
    });
    loadMessages();
    showDetailPlaceholder();
}

async function loadFolders() {
    try {
        const res = await apiCall('/api/webmail/folders');
        webmailState.folders = res;
        updateFolderCounts(res);
    } catch (e) {
        console.error('Failed to load folders:', e);
    }
}

function updateFolderCounts(folders) {
    folders.forEach(f => {
        const countEl = document.getElementById('count-' + f.name);
        if (countEl) {
            countEl.textContent = f.unread > 0 ? f.unread : '';
            countEl.style.display = f.unread > 0 ? 'inline-flex' : 'none';
        }
    });
}

async function loadMessages() {
    const table = document.getElementById('messages-table');
    const loading = document.getElementById('loading-indicator');
    const empty = document.getElementById('empty-state');
    const pagination = document.getElementById('pagination');
    
    table.style.display = 'none';
    empty.style.display = 'none';
    loading.style.display = 'flex';
    pagination.style.display = 'none';
    
    try {
        const params = new URLSearchParams({
            folder: webmailState.currentFolder,
            page: webmailState.currentPage,
            page_size: webmailState.pageSize
        });
        if (webmailState.searchQuery) {
            params.append('search', webmailState.searchQuery);
        }
        
        const res = await apiCall('/api/webmail/messages?' + params);
        webmailState.messages = res.messages;
        webmailState.totalMessages = res.total;
        webmailState.unreadCount = res.unread_count;
        
        renderMessageList(res.messages);
        updatePagination(res.total, res.page, res.page_size);
        
        table.style.display = webmailState.messages.length > 0 ? 'table' : 'none';
        empty.style.display = webmailState.messages.length === 0 ? 'flex' : 'none';
        loading.style.display = 'none';
        pagination.style.display = webmailState.totalMessages > webmailState.pageSize ? 'flex' : 'none';
        
    } catch (e) {
        console.error('Failed to load messages:', e);
        loading.style.display = 'none';
        empty.style.display = 'flex';
    }
}

function renderMessageList(messages) {
    const tbody = document.getElementById('messages-body');
    tbody.innerHTML = messages.map(msg => '<tr class="message-row ' + (msg.is_read ? '' : 'unread') + '" data-id="' + msg.id + '" onclick="selectMessage(\' + msg.id + \')"><td><input type="checkbox" class="msg-checkbox" value="' + msg.id + '" onclick="event.stopPropagation()"></td><td class="msg-from">' + escapeHtml(msg.from_address) + '</td><td class="msg-subject">' + (msg.is_flagged ? '<svg class="flag-icon" viewBox="0 0 24 24" fill="currentColor" width="14" height="14"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"></path><line x1="4" y1="22" x2="4" y2="15"></line></svg>' : '') + escapeHtml(msg.subject || '(No Subject)') + '</td><td class="msg-date">' + formatDate(msg.received_at) + '</td><td><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="18"><polyline points="5 9 12 12 19 5"></polyline></svg></td></tr>').join('');
    
    document.querySelectorAll('.msg-checkbox').forEach(cb => {
        cb.addEventListener('click', (e) => e.stopPropagation());
    });
    
    document.getElementById('select-all').checked = false;
    document.getElementById('thead-select-all').checked = false;
    updateSelectedCount();
}

function selectMessage(messageId) {
    const msg = webmailState.messages.find(m => m.id === messageId);
    if (!msg) return;
    
    webmailState.selectedMessage = msg;
    
    document.querySelectorAll('.message-row').forEach(row => {
        row.classList.toggle('selected', row.dataset.id === messageId);
    });
    
    showMessageDetail(msg);
    
    if (!msg.is_read) {
        markMessageRead(msg.id, true);
    }
}

async function markMessageRead(messageId, isRead) {
    try {
        await apiCall('/api/webmail/messages/' + messageId + '/read', 'PATCH', { is_read: isRead });
        const msg = webmailState.messages.find(m => m.id === messageId);
        if (msg) msg.is_read = isRead;
        renderMessageList(webmailState.messages);
    } catch (e) {
        console.error('Failed to mark read:', e);
    }
}

async function showMessageDetail(msg) {
    const placeholder = document.getElementById('detail-placeholder');
    const content = document.getElementById('detail-content');
    const attachments = document.getElementById('detail-attachments');
    
    placeholder.style.display = 'none';
    content.style.display = 'block';
    
    document.getElementById('detail-subject').textContent = msg.subject || '(No Subject)';
    document.getElementById('detail-from').textContent = msg.from_address;
    document.getElementById('detail-date').textContent = formatDateTime(msg.received_at);
    document.getElementById('detail-to').innerHTML = '<strong>To:</strong> ' + msg.to_addresses + (msg.cc_addresses ? ', <strong>CC:</strong> ' + msg.cc_addresses : '');
    
    const bodyEl = document.getElementById('detail-body');
    if (msg.body_html) {
        bodyEl.innerHTML = msg.body_html;
    } else {
        bodyEl.textContent = msg.body_text || '';
    }
    
    const flagBtn = document.querySelector('[onclick="toggleMessageFlag()"]');
    const flagText = document.getElementById('flag-text');
    if (msg.is_flagged) {
        flagBtn.classList.add('active');
        flagText.textContent = t('webmail.unflag');
    } else {
        flagBtn.classList.remove('active');
        flagText.textContent = t('webmail.flag');
    }
    
    const readBtn = document.querySelector('[onclick="markAsRead()"]');
    const readText = document.getElementById('read-text');
    if (msg.is_read) {
        readBtn.classList.remove('active');
        readText.textContent = t('webmail.mark_unread');
    } else {
        readBtn.classList.add('active');
        readText.textContent = t('webmail.mark_read');
    }
}

function showDetailPlaceholder() {
    document.getElementById('detail-placeholder').style.display = 'flex';
    document.getElementById('detail-content').style.display = 'none';
}

async function toggleMessageFlag() {
    if (!webmailState.selectedMessage) return;
    const newFlag = !webmailState.selectedMessage.is_flagged;
    try {
        await apiCall('/api/webmail/messages/' + webmailState.selectedMessage.id + '/flag', 'PATCH', { is_flagged: newFlag });
        webmailState.selectedMessage.is_flagged = newFlag;
        showMessageDetail(webmailState.selectedMessage);
        renderMessageList(webmailState.messages);
    } catch (e) {
        console.error('Failed to toggle flag:', e);
    }
}

async function markAsRead() {
    if (!webmailState.selectedMessage) return;
    const newRead = !webmailState.selectedMessage.is_read;
    await markMessageRead(webmailState.selectedMessage.id, newRead);
    showMessageDetail(webmailState.selectedMessage);
}

async function moveMessageToTrash() {
    if (!webmailState.selectedMessage) return;
    if (!confirm(t('webmail.confirm_delete'))) return;
    try {
        await apiCall('/api/webmail/messages/' + webmailState.selectedMessage.id + '/move', 'PATCH', { folder: 'TRASH' });
        webmailState.selectedMessage = null;
        showDetailPlaceholder();
        await loadMessages();
    } catch (e) {
        console.error('Failed to delete:', e);
    }
}

async function replyToMessage() {
    if (!webmailState.selectedMessage) return;
    const msg = webmailState.selectedMessage;
    document.getElementById('reply-to').value = msg.from_address;
    document.getElementById('reply-subject').value = msg.subject.startsWith('Re: ') ? msg.subject : 'Re: ' + msg.subject;
    document.getElementById('reply-body').value = '\\n\\n--- Original Message ---\\nFrom: ' + msg.from_address + '\\nDate: ' + formatDateTime(msg.received_at) + '\\n\\n' + (msg.body_text || '');
    document.getElementById('reply-modal').style.display = 'flex';
}

async function forwardMessage() {
    if (!webmailState.selectedMessage) return;
    const msg = webmailState.selectedMessage;
    document.getElementById('reply-to').value = '';
    document.getElementById('reply-subject').value = msg.subject.startsWith('Fwd: ') ? msg.subject : 'Fwd: ' + msg.subject;
    document.getElementById('reply-body').value = '\\n\\n--- Forwarded Message ---\\nFrom: ' + msg.from_address + '\\nDate: ' + formatDateTime(msg.received_at) + '\\n\\n' + (msg.body_text || '');
    document.getElementById('reply-modal-title').textContent = t('webmail.forward');
    document.getElementById('reply-modal').style.display = 'flex';
}

function closeReplyModal() {
    document.getElementById('reply-modal').style.display = 'none';
    document.getElementById('reply-form').reset();
}

async function handleReplySubmit(e) {
    e.preventDefault();
    if (!webmailState.selectedMessage) return;
    
    const msg = webmailState.selectedMessage;
    const to = document.getElementById('reply-to').value;
    const subject = document.getElementById('reply-subject').value;
    const body = document.getElementById('reply-body').value;
    
    try {
        await apiCall('/api/webmail/send', 'POST', {
            to: [to],
            subject: subject,
            body_text: body,
            body_html: body.replace(/\\n/g, '<br>')
        });
        closeReplyModal();
        showToast(t('webmail.sent'));
        await loadMessages();
    } catch (err) {
        showToast(t('webmail.send_failed') + ': ' + err.message, 'error');
    }
}

function showComposeModal() {
    document.getElementById('compose-form').reset();
    document.getElementById('compose-modal').style.display = 'flex';
}

function closeComposeModal() {
    document.getElementById('compose-modal').style.display = 'none';
    document.getElementById('compose-form').reset();
}

async function handleComposeSubmit(e) {
    e.preventDefault();
    
    const to = document.getElementById('compose-to').value.split(',').map(s => s.trim()).filter(Boolean);
    const cc = document.getElementById('compose-cc').value.split(',').map(s => s.trim()).filter(Boolean);
    const subject = document.getElementById('compose-subject').value;
    const body = document.getElementById('compose-body').value;
    
    if (to.length === 0) {
        showToast(t('webmail.add_recipient'), 'error');
        return;
    }
    
    try {
        await apiCall('/api/webmail/send', 'POST', {
            to: to,
            cc: cc.length ? cc : undefined,
            subject: subject,
            body_text: body,
            body_html: body.replace(/\\n/g, '<br>')
        });
        closeComposeModal();
        showToast(t('webmail.sent'));
        await loadMessages();
        selectFolder('SENT');
    } catch (err) {
        showToast(t('webmail.send_failed') + ': ' + err.message, 'error');
    }
}

async function saveDraft() {
    showToast(t('webmail.draft_saved'));
}

function changePage(delta) {
    const newPage = webmailState.currentPage + delta;
    if (newPage < 1) return;
    const totalPages = Math.ceil(webmailState.totalMessages / webmailState.pageSize);
    if (newPage > totalPages) return;
    webmailState.currentPage = newPage;
    loadMessages();
}

function updatePagination(total, page, pageSize) {
    const totalPages = Math.ceil(total / pageSize);
    document.getElementById('page-info').textContent = 'Page ' + page + ' of ' + totalPages;
    document.getElementById('prev-page').disabled = page <= 1;
    document.getElementById('next-page').disabled = page >= totalPages;
}

function filterChanged(value) {
    if (value === 'all') {
        selectFolder(webmailState.currentFolder);
    } else {
        selectFolder(value.toUpperCase());
    }
}

function toggleSelectAll() {
    const selectAll = document.getElementById('thead-select-all').checked;
    document.getElementById('select-all').checked = selectAll;
    document.querySelectorAll('.msg-checkbox').forEach(cb => {
        cb.checked = selectAll;
    });
    updateSelectedCount();
}

function updateSelectedCount() {
    const count = document.querySelectorAll('.msg-checkbox:checked').length;
    const el = document.getElementById('selected-count');
    if (count > 0) {
        el.textContent = count + ' selected';
        el.style.display = 'inline';
    } else {
        el.style.display = 'none';
    }
}

function refreshMessages() {
    loadMessages();
}

async function loadUnreadCount() {
    try {
        const res = await apiCall('/api/webmail/folders');
        webmailState.folders = res;
        updateFolderCounts(res);
        
        const totalUnread = res.reduce((sum, f) => sum + f.unread, 0);
        const badge = document.getElementById('notif-badge');
        if (badge) {
            badge.textContent = totalUnread;
            badge.style.display = totalUnread > 0 ? 'flex' : 'none';
        }
    } catch (e) {
        console.error('Failed to load unread:', e);
    }
}

function updateFolderCounts(folders) {
    folders.forEach(f => {
        const countEl = document.getElementById('count-' + f.name);
        if (countEl) {
            countEl.textContent = f.unread > 0 ? f.unread : '';
            countEl.style.display = f.unread > 0 ? 'inline-flex' : 'none';
        }
    });
}

function debounce(fn, delay) {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => fn(...args), delay);
    };
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
    const days = diff / (1000 * 60 * 60 * 24);
    
    if (days < 1) {
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } else if (days < 7) {
        return date.toLocaleDateString([], { weekday: 'short' });
    } else {
        return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
    }
}

function formatDateTime(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' }) + 
           ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

window.cleanupWebmail = () => {
    const composeModal = document.getElementById('compose-modal');
    const replyModal = document.getElementById('reply-modal');
    if (composeModal) composeModal.style.display = 'none';
    if (replyModal) replyModal.style.display = 'none';
    webmailState.selectedMessage = null;
};