window.fmt = (n, d = 2) => Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d });

let _actionLock = false;

window.withLock = function(btn, asyncFn) {
    if (_actionLock) return;
    _actionLock = true;
    const origText = btn.textContent;
    btn.disabled = true;
    btn.textContent = '⏳ Processing...';
    btn.style.opacity = '0.6';
    asyncFn().finally(() => {
        _actionLock = false;
        btn.disabled = false;
        btn.textContent = origText;
        btn.style.opacity = '1';
    });
};

window.showToast = function(msg, type = '') {
    // Remove existing toast if present
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const t = document.createElement('div');
    t.className = 'toast' + (type ? ' ' + type : '');
    t.textContent = msg;
    document.body.appendChild(t);
    
    // Trigger transition
    setTimeout(() => t.classList.add('show'), 10);
    
    // Remove after 5 seconds
    setTimeout(() => {
        if (t.parentElement) {
            t.classList.remove('show');
            setTimeout(() => t.remove(), 500);
        }
    }, 5000);
};

window.closeModal = function() {
    document.getElementById('modal-container').classList.add('hidden');
    document.getElementById('modal-container').innerHTML = '';
    if (state.user && window.updateNotifBadge) updateNotifBadge();
};

window.isAdmin = (u) => u && (u.is_admin || ['branfordross@gmail.com', 'usazeus1@gmail.com', 'admin@teloxlife.com'].includes(u.email));

window.getCartCount = () => state.cart.reduce((a, b) => a + b.quantity, 0);
window.getCartTotal = () => state.cart.reduce((a, b) => a + (b.price * b.quantity), 0);

window.showConfirmModal = function(title, msg, cb) {
    const w = document.createElement('div');
    w.innerHTML = `<div class="modal-backdrop" style="z-index:9999;">
        <div class="modal-content" style="text-align:center">
            <h2>${title}</h2>
            <p style="color:var(--text-secondary);margin:20px 0">${msg}</p>
            <div style="display:flex;gap:12px">
                <button class="btn-secondary" id="c-cancel-btn" style="flex:1;padding:12px;border-radius:8px">Cancel</button>
                <button class="btn-primary" id="c-ok-btn" style="flex:1;padding:12px;border-radius:8px">Confirm</button>
            </div>
        </div>
    </div>`;
    document.body.appendChild(w);
    document.getElementById('c-cancel-btn').onclick = () => w.remove();
    document.getElementById('c-ok-btn').onclick = () => {
        const btn = document.getElementById('c-ok-btn');
        if (btn.disabled) return;
        btn.disabled = true;
        btn.textContent = '⏳ Processing...';
        btn.style.opacity = '0.6';
        cb();
        w.remove();
    };
};
