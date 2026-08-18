window.renderNetwork = async (c) => {
    const isKo = state.currentLang === 'ko';

    if (!state.user) {
        c.innerHTML = `
            <div class="view-title">${t('navNetwork')}</div>
            <div class="card" style="text-align:center; padding: 40px 20px;">
                <div style="font-size: 3rem; margin-bottom: 20px;">🌐</div>
                <h3 style="margin-bottom: 10px;">${isKo ? '네트워크는 비공개입니다' : 'Network is Private'}</h3>
                <p style="color: var(--text-secondary); margin-bottom: 20px;">
                    ${isKo ? '네트워크 구조를 확인하시려면 먼저 로그인을 해주세요.' : 'Network view is totally private. Please log in for you to look into your network.'}
                </p>
                <button class="btn-primary" onclick="showModal('login')">${t('loginBtn')}</button>
            </div>
        `;
        return;
    }

    try {
        const isAdminUser = window.isAdmin(state.user);

        // Guide Button mapping
        let lang = state.currentLang || 'en';
        const guideFile = lang === 'en' ? 'incentive_guide.pdf' : 'incentive_guide_' + lang + '.pdf';

        c.innerHTML += `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 20px;">
            <div class="view-title" style="margin:0;">${t('navNetwork')}</div>
            <button class="btn-outline" onclick="window.open('${guideFile}', '_blank')">
                <span style="margin-right: 5px;">📖</span> ${t('guide') || 'Guide'}
            </button>
        </div>
        <div class="card" id="network-loading-card" style="text-align:center; padding:40px; background:var(--bg-tertiary);">
            <div style="width:40px; height:40px; border:3px solid var(--accent-gold); border-top-color:transparent; border-radius:50%; animation:spin 1s linear infinite; margin:0 auto 20px;"></div>
            <p style="color:var(--text-secondary)">Loading network structure...</p>
        </div>`;

        // Personal Network tab always shows restricted view (Parent + Lineage)
        // Admin tab has its own separate Global Tree View
        let tree = await apiCall('/api/network/tree', 'POST');

        const loadingCard = document.getElementById('network-loading-card');
        if (loadingCard) loadingCard.remove();

        const container = document.createElement('div');
        container.id = 'tree-canvas-container';
        container.style.cssText = 'width:100%; height:80vh; overflow:auto; background:#0b0e14; border:1px solid #333; border-radius:12px; position:relative;';

        const canvas = document.createElement('canvas');
        canvas.id = 'network-canvas';
        canvas.style.cssText = 'cursor:grab; background:#0b0e14;';
        container.appendChild(canvas);
        c.appendChild(container);

        // Use Member Mode (isAdmin=false) for the personal tab to show invitation form
        NetworkVisualizer.init(canvas, tree, false);
    } catch (e) {
        showToast(e.message);
    }
};

window.confirmPlacement = function (node, target, callback) {
    showConfirmModal(
        'Confirm Placement Change',
        `Are you sure you want to move <b>${node.name || node.email}</b> to the <b>${target.position}</b> leg of <b>${target.email}</b>?`,
        callback
    );
};

window.NetworkVisualizer = {
    init(canvas, treeData, isAdmin) {
        if (this.animId) cancelAnimationFrame(this.animId);
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.treeData = treeData;
        this.isAdmin = isAdmin;
        this.nodes = [];
        this.zoom = 1;
        this.isDragging = false;
        this.lastMouse = null;
        this.lastMouseDown = null;
        this.hoverNode = null;
        this.dragTarget = null;
        this.needsLayout = true;
        const resize = () => {
            canvas.width = canvas.parentElement.clientWidth;
            canvas.height = 1500;
            this.needsLayout = true;
        };
        resize();
        window.addEventListener('resize', resize);
        this.offset = { x: canvas.width / 2, y: 80 };
        this.setupEvents();
        this.animate();
    },
    resetView() { if (!this.canvas) return; this.zoom = 1; this.offset = { x: this.canvas.width / 2, y: 80 } },
    zoomIn() { this.zoom *= 1.2; }, zoomOut() { this.zoom /= 1.2; },
    isDownlineNode(nodeId) {
        if (!state.user || !nodeId) return false;
        let currId = nodeId;
        while (currId) {
            if (String(currId) === String(state.user.id)) return true;
            const pNode = this.nodes.find(x => String(x.id) === String(currId));
            if (!pNode) break;
            currId = pNode.parentId;
        }
        return false;
    },
    setupEvents() {
        this.canvas.onmousedown = (e) => {
            this.isDragging = true;
            this.lastMouse = { x: e.clientX, y: e.clientY };
            this.lastMouseDown = { x: e.clientX, y: e.clientY };
            this.canvas.style.cursor = 'grabbing';
            if (this.hoverNode && !this.hoverNode.isPlaceholder && this.isAdmin) { this.dragTarget = this.hoverNode; }
        };
        this.canvas.onclick = (e) => {
            const dist = Math.hypot(e.clientX - (this.lastMouseDown?.x || e.clientX), e.clientY - (this.lastMouseDown?.y || e.clientY));
            if (dist > 5) return;
            if (this.hoverNode && this.hoverNode.isPlaceholder) {
                const parentNode = this.nodes.find(n => String(n.id) === String(this.hoverNode.parentId));
                const display = parentNode ? (parentNode.username || parentNode.name || parentNode.telox_id || parentNode.email) : this.hoverNode.parentId;
                showAddMemberModal(this.hoverNode.parentId, this.hoverNode.position, display);
            } else if (this.isAdmin && this.hoverNode && !this.hoverNode.isPlaceholder) {
                const u = {
                    id: this.hoverNode.id, full_name: this.hoverNode.name, email: this.hoverNode.email,
                    rank: this.hoverNode.rank, accumulated_sales: this.hoverNode.sales,
                    accumulated_income: this.hoverNode.income, left_leg_volume: this.hoverNode.left_leg_volume,
                    right_leg_volume: this.hoverNode.right_leg_volume, status: this.hoverNode.status,
                    cash_wallet: this.hoverNode.cash_wallet
                };
                window.editAdminUser(encodeURIComponent(JSON.stringify(u)));
            }
        };
        window.onmousemove = (e) => {
            if (!this.canvas || !document.body.contains(this.canvas)) {
                const tip = document.getElementById(this.isAdmin ? 'admin-node-tooltip' : 'node-tooltip');
                if (tip) tip.classList.add('hidden');
                return;
            }
            const rect = this.canvas.getBoundingClientRect();
            const mouseX = (e.clientX - rect.left - this.offset.x) / this.zoom;
            const mouseY = (e.clientY - rect.top - this.offset.y) / this.zoom;
            if (this.isDragging && !this.dragTarget) {
                const dx = e.clientX - this.lastMouse.x;
                const dy = e.clientY - this.lastMouse.y;
                this.offset.x += dx;
                this.offset.y += dy;
                this.lastMouse = { x: e.clientX, y: e.clientY }
            } else if (this.dragTarget) {
                this.dragTarget.dragX = mouseX;
                this.dragTarget.dragY = mouseY;
            };
            this.hoverNode = null;
            for (const node of this.nodes) {
                if (!this.isAdmin && state.user && String(node.id) === String(state.user.parent_id)) continue;
                const dist = Math.hypot(node.x - mouseX, node.y - mouseY);
                if (dist < 25) { this.hoverNode = node; break; }
            };
            this.updateTooltip(e.clientX, e.clientY);
            if (this.canvas && !this.isDragging) {
                this.canvas.style.cursor = (this.hoverNode) ? 'pointer' : 'grab';
            }
        };
        window.onmouseup = async (e) => {
            if (this.dragTarget && this.hoverNode && this.hoverNode.isPlaceholder && this.isAdmin) {
                const target = this.hoverNode;
                const node = this.dragTarget;
                const targetEmail = this.nodes.find(n => n.id == target.parentId)?.email || 'Unknown';
                confirmPlacement(node, { email: targetEmail, position: target.position }, async () => {
                    try {
                        await api.updateUserPlacement(node.id, target.parentId, target.position);
                        showToast('Placement updated');
                        const tree = this.isAdmin ? await api.getAdminNetworkTree() : await apiCall('/api/network/tree', 'POST');
                        this.treeData = tree;
                        this.needsLayout = true;
                    } catch (err) { showToast(err.message); }
                });
            }
            if (this.dragTarget) { delete this.dragTarget.dragX; delete this.dragTarget.dragY; };
            this.isDragging = false;
            this.dragTarget = null;
            if (this.canvas) this.canvas.style.cursor = 'grab';
        };
        this.canvas.onwheel = (e) => {
            e.preventDefault();
            const delta = e.deltaY > 0 ? 0.9 : 1.1;
            this.zoom *= delta;
        };

        // Touch interaction handlers for Android (Samsung Galaxy) & iPhone
        this.canvas.addEventListener('touchstart', (e) => {
            if (e.touches.length === 1) {
                this.isDragging = true;
                const touch = e.touches[0];
                this.lastMouse = { x: touch.clientX, y: touch.clientY };
                this.lastMouseDown = { x: touch.clientX, y: touch.clientY };
                
                const rect = this.canvas.getBoundingClientRect();
                const mouseX = (touch.clientX - rect.left - this.offset.x) / this.zoom;
                const mouseY = (touch.clientY - rect.top - this.offset.y) / this.zoom;
                this.hoverNode = null;
                for (const node of this.nodes) {
                    if (!this.isAdmin && state.user && String(node.id) === String(state.user.parent_id)) continue;
                    const dist = Math.hypot(node.x - mouseX, node.y - mouseY);
                    if (dist < 25) { this.hoverNode = node; break; }
                }
                if (this.hoverNode && !this.hoverNode.isPlaceholder && this.isAdmin) { 
                    this.dragTarget = this.hoverNode; 
                }
            } else if (e.touches.length === 2) {
                this.isDragging = false;
                this.isPinching = true;
                this.startTouchDistance = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
                this.startZoom = this.zoom;
            }
        }, { passive: true });

        this.canvas.addEventListener('touchmove', (e) => {
            if (this.isPinching && e.touches.length === 2) {
                e.preventDefault();
                const currentDistance = Math.hypot(
                    e.touches[0].clientX - e.touches[1].clientX,
                    e.touches[0].clientY - e.touches[1].clientY
                );
                const ratio = currentDistance / (this.startTouchDistance || 1);
                this.zoom = Math.max(0.2, Math.min(5, this.startZoom * ratio));
            } else if (this.isDragging && e.touches.length === 1) {
                e.preventDefault();
                const touch = e.touches[0];
                const dx = touch.clientX - this.lastMouse.x;
                const dy = touch.clientY - this.lastMouse.y;
                this.offset.x += dx;
                this.offset.y += dy;
                this.lastMouse = { x: touch.clientX, y: touch.clientY };

                const rect = this.canvas.getBoundingClientRect();
                const mouseX = (touch.clientX - rect.left - this.offset.x) / this.zoom;
                const mouseY = (touch.clientY - rect.top - this.offset.y) / this.zoom;
                
                if (this.dragTarget) {
                    this.dragTarget.dragX = mouseX;
                    this.dragTarget.dragY = mouseY;
                }
                
                this.hoverNode = null;
                for (const node of this.nodes) {
                    if (!this.isAdmin && state.user && String(node.id) === String(state.user.parent_id)) continue;
                    const dist = Math.hypot(node.x - mouseX, node.y - mouseY);
                    if (dist < 25) { this.hoverNode = node; break; }
                }
                this.updateTooltip(touch.clientX, touch.clientY);
            }
        }, { passive: false });

        this.canvas.addEventListener('touchend', async (e) => {
            if (this.dragTarget) { 
                delete this.dragTarget.dragX; 
                delete this.dragTarget.dragY; 
            }
            
            if (this.isDragging && e.changedTouches.length === 1 && this.lastMouseDown) {
                const touch = e.changedTouches[0];
                const dist = Math.hypot(
                    touch.clientX - this.lastMouseDown.x,
                    touch.clientY - this.lastMouseDown.y
                );
                if (dist <= 10) {
                    const rect = this.canvas.getBoundingClientRect();
                    const mouseX = (touch.clientX - rect.left - this.offset.x) / this.zoom;
                    const mouseY = (touch.clientY - rect.top - this.offset.y) / this.zoom;
                    
                    this.hoverNode = null;
                    for (const node of this.nodes) {
                        if (!this.isAdmin && state.user && String(node.id) === String(state.user.parent_id)) continue;
                        const dist = Math.hypot(node.x - mouseX, node.y - mouseY);
                        if (dist < 25) { this.hoverNode = node; break; }
                    }
                    
                    if (this.hoverNode) {
                        if (this.hoverNode.isPlaceholder) {
                            const parentNode = this.nodes.find(n => String(n.id) === String(this.hoverNode.parentId));
                            const display = parentNode ? (parentNode.username || parentNode.name || parentNode.telox_id || parentNode.email) : this.hoverNode.parentId;
                            showAddMemberModal(this.hoverNode.parentId, this.hoverNode.position, display);
                        } else if (this.isAdmin) {
                            const u = {
                                id: this.hoverNode.id, full_name: this.hoverNode.name, email: this.hoverNode.email,
                                rank: this.hoverNode.rank, accumulated_sales: this.hoverNode.sales,
                                accumulated_income: this.hoverNode.income, left_leg_volume: this.hoverNode.left_leg_volume,
                                right_leg_volume: this.hoverNode.right_leg_volume, status: this.hoverNode.status,
                                cash_wallet: this.hoverNode.cash_wallet
                            };
                            window.editAdminUser(encodeURIComponent(JSON.stringify(u)));
                        }
                    }
                }
            }
            
            this.isDragging = false;
            this.isPinching = false;
            this.dragTarget = null;
            
            const tip = document.getElementById(this.isAdmin ? 'admin-node-tooltip' : 'node-tooltip');
            if (tip && !this.hoverNode) tip.classList.add('hidden');
        });
    },
    updateTooltip(screenX, screenY) {
        const tip = document.getElementById(this.isAdmin ? 'admin-node-tooltip' : 'node-tooltip');
        if (!tip) return;
        if (this.hoverNode && !this.hoverNode.isPlaceholder) {
            const isMe = state.user && this.hoverNode.id === state.user.id;

            // Check if hovered node is a descendant (walk up from hovered to find current user)
            let isDownline = false;
            if (!isMe && state.user) {
                let curr = this.hoverNode;
                while (curr) {
                    if (String(curr.id) === String(state.user.id)) { isDownline = true; break; }
                    if (curr.parentId === null || curr.parentId === undefined) break;
                    const pNode = this.nodes.find(n => String(n.id) === String(curr.parentId));
                    if (!pNode) break;
                    curr = pNode;
                }
            }

            // Check if hovered node is an ancestor/upline (walk up from current user)
            let isUpline = false;
            if (!isMe && !isDownline && state.user) {
                const myNode = this.nodes.find(n => String(n.id) === String(state.user.id));
                let curr = myNode;
                while (curr) {
                    if (String(curr.parentId) === String(this.hoverNode.id)) { isUpline = true; break; }
                    if (curr.parentId === null || curr.parentId === undefined) break;
                    const pNode = this.nodes.find(n => String(n.id) === String(curr.parentId));
                    if (!pNode) break;
                    curr = pNode;
                }
            }

            // Admin Tree View: can see everything. Member Tab: self + downline + upline (limited)
            let canSee = this.isAdmin || isMe || isDownline || isUpline;
            if (!canSee) { tip.classList.add('hidden'); return; }

            tip.classList.remove('hidden');
            tip.style.left = (screenX + 12) + 'px';
            tip.style.top = (screenY - 10) + 'px';
            const n = this.hoverNode;
            const isKo = state.currentLang === 'ko';

            // In Member Tab: upline/root nodes show name + rank ONLY (no financial data)
            if (!this.isAdmin && isUpline) {
                tip.innerHTML = `<div style="font-weight:bold; color:var(--accent-gold);">${n.username || n.name || n.email.split('@')[0]}</div><div style="color:#aaa; font-size:0.65rem; word-break:break-all;">${n.email || ''}</div><div style="color:#aaa; font-size:0.7rem;">${isKo ? '직급' : 'Rank'}: ${n.rank || 'General'}</div><div style="margin-top:5px; color:#666; font-size:0.65rem; font-style:italic;">${isKo ? '상위 라인 (재무 정보 비공개)' : 'Upline (financial info private)'}</div>`;
                return;
            }

            const countDescendants = (childNode) => {
                if (!childNode || childNode.isPlaceholder) return { count: 0, sales: 0 };
                let res = { count: 1, sales: childNode.sales || 0 };
                if (childNode.left_children) { childNode.left_children.forEach(c => { const r = countDescendants(c); res.count += r.count; res.sales += r.sales; }); };
                if (childNode.right_children) { childNode.right_children.forEach(c => { const r = countDescendants(c); res.count += r.count; res.sales += r.sales; }); };
                return res;
            };
            let leftCount = 0, rightCount = 0, leftVol = 0, rightVol = 0;
            if (n.left_children) { n.left_children.forEach(c => { const r = countDescendants(c); leftCount += r.count; leftVol += r.sales; }); };
            if (n.right_children) { n.right_children.forEach(c => { const r = countDescendants(c); rightCount += r.count; rightVol += r.sales; }); }

            const sponsorLine = (n.sponsorEmail && n.sponsorEmail !== 'admin@teloxlife.com') ? `<div style="margin-top:5px; color:#888; font-size:0.7rem;"><div>${isKo ? '스폰서' : 'Sponsor'}: ${n.sponsorEmail}</div></div>` : '';

            tip.innerHTML = `<div style="font-weight:bold; color:var(--accent-gold);">${n.username || n.name || n.email.split('@')[0]}</div><div style="color:#aaa; font-size:0.65rem; word-break:break-all;">${n.email || ''}</div>${this.isAdmin ? `<div style="color:#aaa; font-size:0.7rem;">ID: ${n.telox_id}</div>` : ''}<div style="margin-top:5px; border-top:1px solid #333; padding-top:5px;"><div>${isKo ? '구매금액' : 'Purchases'}: $${fmt(n.sales, 0)}</div><div>${isKo ? '수익' : 'Income'}: $${fmt(n.income || 0, 0)}</div><div style="margin-top:5px; padding-top:5px; border-top:1px dashed #444;"><div style="color:var(--accent-green); font-size:0.8rem;">${isKo ? '왼쪽 총합' : 'Left Total'}: $${fmt(leftVol, 0)} (${leftCount}${isKo ? '명' : ' members'})</div><div style="color:var(--accent-gold); font-size:0.8rem;">${isKo ? '오른쪽 총합' : 'Right Total'}: $${fmt(rightVol, 0)} (${rightCount}${isKo ? '명' : ' members'})</div></div>${sponsorLine}</div>`;
        } else if (this.hoverNode && this.hoverNode.isPlaceholder && !this.isAdmin) {
            tip.classList.remove('hidden');
            tip.style.left = (screenX + 12) + 'px';
            tip.style.top = (screenY - 10) + 'px';
            tip.innerHTML = `<div style="color:var(--accent-gold); font-weight:bold;">${state.currentLang === 'ko' ? '+ 신규 회원 등록' : '+ Register New Member'}</div><div style="color:#aaa; font-size:0.7rem;">${state.currentLang === 'ko' ? '회원을 등록하려면 클릭하세요' : 'Click to register new member'}</div>`;
        } else {
            tip.classList.add('hidden');
        }
    },
    layout() {
        this.nodes = [];
        const gapY = 100;
        const minGapX = 70;

        const measure = (node) => {
            if (!node || !node.id) return 1;
            const lefts = node.left_children || [];
            const rights = node.right_children || [];
            let lw = 0;
            if (lefts.length > 0) lefts.forEach(c => lw += measure(c)); else lw = 1;
            let rw = 0;
            if (rights.length > 0) rights.forEach(c => rw += measure(c)); else rw = 1;
            node._width = lw + rw;
            return node._width;
        }

        const position = (node, xStart, y, parentX, parentY, parentId) => {
            if (!node || !node.id) return;

            // Requirement: "make invisible other admins than TeloX at Admin tab: Network Tree View"
            // AND "don't show the orphaned Admin member in the network tree"
            // Filter out nodes that are admins and NOT the root node (TeloX)
            if (this.isAdmin && node.is_admin && node.parentId !== null) {
                return; // Skip these nodes in the layout
            }

            const totalWidth = node._width * minGapX;
            const x = xStart + totalWidth / 2;
            const nData = {
                id: node.id, username: node.username, email: node.email, name: node.name, telox_id: node.telox_id,
                rank: node.rank, sales: node.sales || 0, income: node.income || 0,
                left_leg_volume: node.left_leg_volume || 0, right_leg_volume: node.right_leg_volume || 0,
                status: node.status, cash_wallet: node.cash_wallet || 0,
                sponsorEmail: node.sponsorEmail,
                x, y, parentX, parentY, parentId, position: node.position, left_children: node.left_children, right_children: node.right_children
            }
            this.nodes.push(nData);
            const lefts = node.left_children || [];
            const rights = node.right_children || [];
            let currentX = xStart;
            if (lefts.length > 0) {
                lefts.forEach(child => {
                    const childWidth = child._width * minGapX;
                    position(child, currentX, y + gapY, x, y, node.id);
                    currentX += childWidth;
                });
            } else {
                this.nodes.push({ isPlaceholder: true, x: currentX + minGapX / 2, y: y + gapY, parentX: x, parentY: y, position: 'LEFT', parentId: node.id });
                currentX += minGapX;
            }
            if (rights.length > 0) {
                rights.forEach(child => {
                    const childWidth = child._width * minGapX;
                    position(child, currentX, y + gapY, x, y, node.id);
                    currentX += childWidth;
                });
            } else {
                this.nodes.push({ isPlaceholder: true, x: currentX + minGapX / 2, y: y + gapY, parentX: x, parentY: y, position: 'RIGHT', parentId: node.id});
                currentX += minGapX;
            }
        }

        const roots = Array.isArray(this.treeData) ? this.treeData : [this.treeData];
        let totalTreeWidth = 0;
        roots.forEach(r => {
            if (r) {
                // If we are in Admin mode, only allow root if it's the main TeloX admin
                // In this specific implementation, we filter out other admin nodes from the layout if they are at the root level
                // assuming the primary TeloX admin is the one we want to keep.
                // Since the requirement is "invisible other admins than TeloX", and typically only one is root:
                totalTreeWidth += measure(r) * minGapX;
            }
        });
        let currentX = -totalTreeWidth / 2;
        roots.forEach(r => {
            if (r) {
                // Filter: If this is the Admin Network Tree, and the node is an admin but NOT the primary root, skip it.
                // However, layout() needs to be robust.
                // A better way is to filter the treeData before calling layout or inside the position recursion.
                const w = r._width * minGapX;
                position(r, currentX, 0, null, null, null);
                currentX += w;
            }
        });
    },
    animate() {
        if (!this.canvas || !document.body.contains(this.canvas)) return;
        if (this.needsLayout) { this.layout(); this.needsLayout = false; }
        this.draw();
        this.animId = requestAnimationFrame(() => this.animate());
    },
    draw() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.ctx.save();
        this.ctx.translate(this.offset.x, this.offset.y);
        this.ctx.scale(this.zoom, this.zoom);

        this.nodes.forEach(n => {
            if (n.parentX !== null) {
                if (n.isPlaceholder && !this.isAdmin && !this.isDownlineNode(n.parentId)) return;
                const isHoveredNode = this.hoverNode === n;
                const isParentHovered = this.hoverNode && this.hoverNode.id != null && n.parentId != null && String(this.hoverNode.id) === String(n.parentId);
                if (n.isPlaceholder && this.isAdmin && !this.isDragging && !isHoveredNode && !isParentHovered) return;
                let isHighlightedPath = isHoveredNode || isParentHovered;
                this.ctx.beginPath();
                this.ctx.moveTo(n.parentX, n.parentY);
                this.ctx.lineTo(n.x, n.y);
                if (isHighlightedPath) {
                    this.ctx.strokeStyle = '#D4AF37';
                    this.ctx.lineWidth = 2;
                } else {
                    this.ctx.strokeStyle = n.isPlaceholder ? '#222' : '#444';
                    this.ctx.lineWidth = 1;
                }
                this.ctx.setLineDash(n.isPlaceholder ? [5, 5] : []);
                this.ctx.stroke();
                this.ctx.lineWidth = 1;
            }
        });

        this.ctx.setLineDash([]);
        this.nodes.forEach(n => {
            if (n.isPlaceholder) {
                if (!this.isAdmin && !this.isDownlineNode(n.parentId)) return;
                const isHoveredNode = this.hoverNode === n;
                const isParentHovered = this.hoverNode && this.hoverNode.id != null && n.parentId != null && String(this.hoverNode.id) === String(n.parentId);
                if (this.isAdmin && !this.isDragging && !isHoveredNode && !isParentHovered) return;
                this.ctx.beginPath();
                this.ctx.arc(n.x, n.y, 15, 0, Math.PI * 2);
                this.ctx.strokeStyle = (isHoveredNode || isParentHovered) ? '#D4AF37' : '#333';
                this.ctx.setLineDash([3, 3]);
                this.ctx.stroke();
                this.ctx.setLineDash([]);
                this.ctx.fillStyle = isHoveredNode ? '#D4AF37' : '#888';
                this.ctx.textAlign = 'center';
                this.ctx.font = 'bold 16px Inter, sans-serif';
                this.ctx.fillText('+', n.x, n.y + 6);
                return;
            }
            if (!this.isAdmin && state.user && String(n.id) === String(state.user.parent_id)) {
                return;
            }
            const isMe = state.user && String(n.id) === String(state.user.id);
            const isTopNode = n.parentId === null || n.parentId === undefined;
            const isCloud = n.is_cloud === true || (isTopNode && !isMe);

            if (this.hoverNode === n) {
                this.ctx.beginPath();
                if (isCloud) {
                    this.ctx.ellipse(n.x, n.y, 60, 40, 0, 0, Math.PI * 2);
                } else {
                    this.ctx.arc(n.x, n.y, 35, 0, Math.PI * 2);
                }
                this.ctx.fillStyle = 'rgba(255, 215, 0, 0.1)';
                this.ctx.fill();
            }
            if (isCloud) {
                // Cloud illustration completely removed
                return;
            } else {
                this.ctx.beginPath();
                this.ctx.arc(n.x, n.y, 25, 0, Math.PI * 2);
                this.ctx.fillStyle = isMe ? '#FFD700' : '#1a1f26';
                this.ctx.fill();
                this.ctx.strokeStyle = isMe ? '#000' : '#444';
                this.ctx.lineWidth = 2;
                this.ctx.stroke();

                this.ctx.fillStyle = isMe ? '#000' : '#fff';
                this.ctx.textAlign = 'center';
                // Both username and email are unique. Show username inside circle (short), email below.
                const username = (n.username && n.username.trim()) ? n.username : (n.name || n.email.split('@')[0]);
                const emailLocal = n.email ? n.email.split('@')[0] : '';
                this.ctx.font = 'bold 10px Inter, sans-serif';
                this.ctx.fillText(username.substring(0, 8), n.x, n.y + 4);
                // Show email below the circle (truncated to fit)
                this.ctx.fillStyle = isMe ? 'rgba(0,0,0,0.7)' : 'rgba(255,255,255,0.55)';
                this.ctx.font = '8px Inter, sans-serif';
                const emailDisplay = emailLocal.length > 14 ? emailLocal.substring(0, 14) + '...' : emailLocal;
                this.ctx.fillText(emailDisplay, n.x, n.y + 38);
            }
        });
        this.ctx.restore();
    }
};
