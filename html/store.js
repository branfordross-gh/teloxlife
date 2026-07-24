window._products = [];

window.renderStore = async (c) => {
    c.innerHTML = '<div class="view-title">' + t('navStore') + '</div>';
    if (getCartCount() > 0) {
        c.innerHTML += `<div class="cart-float-bar" onclick="navigateTo('cart')">
            <span style="display:flex; align-items:center; gap:8px;">🛒 ${getCartCount()} items</span>
            <span style="font-weight:700;">$${fmt(getCartTotal())} → ${t('viewCart')}</span>
        </div>`;
    }
    try {
        const products = await api.getProducts();
        window._products = products;
        let html = '';
        products.forEach(p => {
            const inCart = state.cart.find(x => x.product_id === p.id);
            html += `<div class="product-card" style="cursor:pointer" onclick="viewProduct('${p.id}')">
                <div class="product-img"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="36" height="36"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" /></svg></div>
                <div class="product-info">
                    <div class="product-name">${p.name_en}</div>
                    <div class="product-desc">${p.description}</div>
                    <div class="product-price">$${fmt(p.price)}</div>
                    <div class="product-actions" style="display:flex; gap:10px; align-items:center;">
                        <input type="number" id="qty-${p.id}" value="1" min="1" class="product-qty-input" onclick="event.stopPropagation()">
                        ${inCart
                            ? `<button class="add-cart-btn in-cart" style="flex:1" onclick="event.stopPropagation(); navigateTo('cart')">🛒 ${t('goToCart')}</button>`
                            : `<button class="add-cart-btn" style="flex:1" onclick="event.stopPropagation(); addToCartById('${p.id}', document.getElementById('qty-${p.id}').value)">${t('addToCart')}</button>`
                        }
                    </div>
                </div>
            </div>`;
        });
        c.innerHTML += html;
    } catch (e) {
        c.innerHTML += '<div class="card" style="text-align:center">Unable to load products.</div>';
    }
};

window.viewProduct = (id) => {
    state.selectedProductId = id;
    navigateTo('product-detail');
};

window.addToCartById = async (pid, qty = 1) => {
    if (!state.user) {
        showModal('login');
        return;
    }
    if (!window._products.length) {
        try {
            window._products = await api.getProducts();
        } catch (e) {
            return;
        }
    }
    const p = window._products.find(x => x.id === pid);
    if (p) {
        addToCart(p, qty);
        // Trigger UI update to refresh buttons and cart badges immediately
        UI.requestUpdate();
    }
    navigateTo('store');
};

window.renderProductDetail = async (c) => {
    if (!state.selectedProductId) {
        c.innerHTML = '<div class="card" style="text-align:center">Product not found.</div>';
        return;
    }
    try {
        if (!window._products.length) {
            window._products = await api.getProducts();
        }
        const p = window._products.find(x => x.id === state.selectedProductId);
        if (!p) {
            c.innerHTML = '<div class="card" style="text-align:center">Product not found.</div>';
            return;
        }
        const inCart = state.cart.find(x => x.product_id === p.id);
        c.innerHTML = `
            <div class="view-title">${p.name_en}</div>
            <div class="card card-glow" style="text-align:center; padding:30px;">
                <div style="width:120px; height:120px; background:var(--bg-tertiary); border-radius:20px; margin:0 auto 20px; display:flex; align-items:center; justify-content:center;">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="64" height="64"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" /></svg>
                </div>
                <h2 style="margin-bottom:10px; color:var(--accent-gold)">${p.name_en}</h2>
                <p style="color:var(--text-secondary); line-height:1.6; margin-bottom:25px; font-size:1.1rem;">${p.description}</p>
                <div style="font-size:2rem; font-weight:700; margin-bottom:30px;">$${fmt(p.price)}</div>

                <div style="display:flex; gap:10px; max-width:300px; margin: 0 auto 20px; align-items:center;">
                    <input type="number" id="detail-qty" value="1" min="1" class="product-qty-input" style="width:70px; padding:12px; font-size:1.1rem;">
                    <button class="btn-primary" style="flex:1; padding:15px; font-size:1.1rem;" onclick="addToCartById('${p.id}', document.getElementById('detail-qty').value)">
                        ${inCart ? '➕ ' + t('addMore') : t('addToCart')}
                    </button>
                </div>
                ${inCart ? `
                <div style="margin-bottom:20px;">
                    <button class="btn-outline" style="width:100%; max-width:300px; padding:14px; border-color:var(--accent-green); color:var(--accent-green); font-weight:700; font-size:1.05rem;" onclick="navigateTo('cart')">
                        🛒 ${t('goToCart')}
                    </button>
                </div>` : ''}
                <div style="margin-top:20px;">
                    <button class="btn-outline" style="width:100%; max-width:300px; padding:12px;" onclick="navigateTo('store')">← Back to Products</button>
                </div>
            </div>`;
    } catch (e) {
        c.innerHTML = '<div class="card" style="text-align:center">Unable to load product details.</div>';
    }
};
