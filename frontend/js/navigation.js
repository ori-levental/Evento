function renderListSkeleton(container, rows = 3) {
    if (!container) return;
    container.innerHTML = Array.from({ length: rows }, () => `
        <div class="skeleton-row" aria-hidden="true">
            <div class="skeleton-line skeleton-lg"></div>
            <div class="skeleton-line skeleton-sm"></div>
        </div>`).join("");
}

function _buildContextNavItems(viewId) {
    if (viewId === "event-overview-view") {
        return `
            <button type="button" data-dock="events" onclick="showEventsDashboard()">האירועים שלי</button>
            <button type="button" data-dock="vendors" data-event-tab="vendors" class="${currentEventTab === "vendors" ? "active" : ""}" onclick="switchEventTab('vendors')">ספקים</button>
            <button type="button" data-dock="guests" data-event-tab="guests" class="${currentEventTab === "guests" ? "active" : ""}" onclick="switchEventTab('guests')">מוזמנים</button>
            <button type="button" data-dock="tasks" data-event-tab="tasks" class="${currentEventTab === "tasks" ? "active" : ""}" onclick="switchEventTab('tasks')">משימות</button>
            <button type="button" data-dock="ai" data-event-tab="ai" class="${currentEventTab === "ai" ? "active" : ""}" onclick="switchEventTab('ai')">עוזר AI</button>
            <button type="button" data-dock="collab" data-event-tab="collab" class="${currentEventTab === "collab" ? "active" : ""}" onclick="switchEventTab('collab')">ארגון משותף</button>
        `;
    }
    if (viewId === "events-dashboard-view" || viewId === "event-form-view") {
        return `
            <button type="button" data-dock="events" class="${viewId === "events-dashboard-view" ? "active" : ""}" onclick="switchMainModule('events')">האירועים שלי</button>
            <button type="button" data-dock="create" class="${viewId === "event-form-view" ? "active" : ""}" onclick="showCreateEventForm()">+ אירוע חדש</button>
            <button type="button" data-dock="account" onclick="switchMainModule('account')">הגדרות חשבון</button>
        `;
    }
    return `
        <button type="button" data-dock="events" onclick="switchMainModule('events')">האירועים שלי</button>
        <button type="button" data-dock="account" class="active" onclick="switchMainModule('account')">הגדרות חשבון</button>
    `;
}

function _syncDockScrollVisibility() {
    const dockEl = document.getElementById("event-dock");
    if (!dockEl) return;
    if (HIDE_CONTEXT_BARS_VIEWS.has(currentActiveViewId)) {
        dockEl.classList.add("hidden");
        return;
    }
    dockEl.classList.remove("hidden");
    dockEl.classList.toggle("dock-scroll-hidden", topSubbarVisible);
}

function _initTopSubbarObserver() {
    if (topSubbarObserver) return;
    const subbarEl = document.getElementById("top-subbar");
    if (!subbarEl || typeof IntersectionObserver === "undefined") return;
    topSubbarObserver = new IntersectionObserver(
        (entries) => {
            const entry = entries[0];
            if (!entry) return;
            topSubbarVisible = entry.isIntersecting;
            _syncDockScrollVisibility();
        },
        { threshold: 0.05 }
    );
    topSubbarObserver.observe(subbarEl);
}

function renderFloatingDock(viewId) {
    const subbarEl = document.getElementById("top-subbar");
    const dockEl = document.getElementById("event-dock");
    const hideAll = HIDE_CONTEXT_BARS_VIEWS.has(viewId);

    if (subbarEl) {
        subbarEl.classList.toggle("hidden", hideAll);
        if (!hideAll) {
            subbarEl.innerHTML = _buildContextNavItems(viewId);
        }
    }
    if (!dockEl) return;
    if (hideAll) {
        dockEl.classList.add("hidden");
        return;
    }

    dockEl.classList.toggle("dock-collapsed", dockCollapsed);
    if (dockCollapsed) {
        dockEl.innerHTML = `<button type="button" class="dock-expand-btn" onclick="toggleFloatingDockCollapsed()" aria-label="פתח סרגל ניווט">☰ ניווט</button>`;
    } else {
        dockEl.innerHTML = `${_buildContextNavItems(viewId)}<button type="button" class="dock-collapse-btn" onclick="toggleFloatingDockCollapsed()" aria-label="קפל סרגל הצידה">✕</button>`;
    }

    _initTopSubbarObserver();
    if (subbarEl) {
        const rect = subbarEl.getBoundingClientRect();
        topSubbarVisible = rect.bottom > 4 && rect.top < window.innerHeight;
    }
    _syncDockScrollVisibility();
}

function handleTopBrandClick() {
    if (currentActiveViewId === "events-dashboard-view") return;
    switchMainModule("events");
}

function toggleFloatingDockCollapsed() {
    dockCollapsed = !dockCollapsed;
    localStorage.setItem("evento_dock_collapsed", String(dockCollapsed));
    renderFloatingDock(currentActiveViewId);
}

let _isHandlingHistoryNav = false;

function _syncBrowserRoute(hashPath, { replace = false } = {}) {
    if (_isHandlingHistoryNav) return;
    if (window.location.search && (window.location.search.includes("rsvp=") || window.location.search.includes("join="))) {
        return;
    }
    const targetHash = hashPath.startsWith("#") ? hashPath : `#${hashPath}`;
    if (window.location.hash === targetHash) return;
    try {
        if (replace) {
            history.replaceState(null, "", targetHash);
        } else {
            history.pushState(null, "", targetHash);
        }
    } catch (e) {
        // Ignore history API restrictions
    }
}

async function _applyRouteFromHash(rawHash = window.location.hash) {
    if (!currentUser || !sessionToken) return false;
    const cleaned = String(rawHash || "").replace(/^#\/?/, "").trim();
    if (!cleaned || cleaned === "events") {
        _isHandlingHistoryNav = true;
        try {
            showEventsDashboard();
        } finally {
            _isHandlingHistoryNav = false;
        }
        return true;
    }
    if (cleaned === "profile") {
        _isHandlingHistoryNav = true;
        try {
            showProfileView(currentUser);
        } finally {
            _isHandlingHistoryNav = false;
        }
        return true;
    }
    if (cleaned === "event/new") {
        _isHandlingHistoryNav = true;
        try {
            openCreateEventForm();
        } finally {
            _isHandlingHistoryNav = false;
        }
        return true;
    }
    const evMatch = cleaned.match(/^event\/([^/]+)(?:\/([^/]+))?$/);
    if (evMatch) {
        const eventId = decodeURIComponent(evMatch[1]);
        const tab = evMatch[2] || "vendors";
        _isHandlingHistoryNav = true;
        try {
            if (currentActiveViewId === "event-overview-view" && currentOverviewEvent && currentOverviewEvent.event_id === eventId) {
                switchEventTab(tab);
            } else {
                const ok = await openOverview(eventId, tab);
                if (!ok) {
                    showEventsDashboard();
                    history.replaceState(null, "", "#/events");
                }
            }
        } finally {
            _isHandlingHistoryNav = false;
        }
        return true;
    }
    return false;
}

window.addEventListener("popstate", () => {
    if (!currentUser || !sessionToken) return;
    _applyRouteFromHash(window.location.hash);
});

const loadedEventTabs = new Set();

function _loadEventTabData(tabName) {
    if (!currentOverviewEvent) return Promise.resolve();
    loadedEventTabs.add(tabName);
    if (tabName === "vendors") return loadVendors();
    if (tabName === "guests") return loadGuests();
    if (tabName === "tasks") return loadTasks();
    if (tabName === "ai") return loadAiHistory();
    if (tabName === "collab") return refreshCollaborators();
    return Promise.resolve();
}

function switchEventTab(tabName) {
    const picker = document.getElementById("event-theme-picker");
    if (picker) picker.classList.add("hidden");
    closeEventFormModal();
    const validTab = EVENT_TAB_SECTIONS[tabName] ? tabName : "vendors";
    currentEventTab = validTab;
    Object.entries(EVENT_TAB_SECTIONS).forEach(([key, sectionId]) => {
        const el = document.getElementById(sectionId);
        if (el) el.classList.toggle("hidden", key !== validTab);
    });
    renderFloatingDock(currentActiveViewId);
    if (currentOverviewEvent) {
        _syncBrowserRoute(`#/event/${encodeURIComponent(currentOverviewEvent.event_id)}/${validTab}`);
    }
    if (currentOverviewEvent && !loadedEventTabs.has(validTab)) {
        _loadEventTabData(validTab);
    }
    if (validTab === "ai") {
        requestAnimationFrame(() => scrollAiChatToBottom(false));
    }
}

function showOnlyView(viewId) {
    currentActiveViewId = viewId;
    ALL_VIEWS.forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
            if (id === viewId) {
                el.classList.remove("hidden");
            } else {
                el.classList.add("hidden");
            }
        }
    });
    document.body.classList.toggle("auth-active", viewId === "auth-view");
    const dashBg = document.getElementById("dashboard-theme-backdrop");
    if (dashBg) dashBg.classList.toggle("hidden", viewId !== "events-dashboard-view" && viewId !== "profile-view");
    if (viewId !== "event-overview-view") {
        applyActiveEventTheme(null);
    }
    const brandEl = document.getElementById("top-brand");
    const onHome = viewId === "events-dashboard-view";
    if (brandEl) {
        brandEl.classList.toggle("is-static", onHome);
    }
    const navbarEl = document.getElementById("top-navbar");
    if (navbarEl) {
        navbarEl.classList.toggle("is-home-bare", onHome);
    }
    renderFloatingDock(viewId);
    const fabEl = document.getElementById("ai-fab-btn");
    if (fabEl) fabEl.classList.toggle("hidden", viewId !== "event-overview-view");
    if (viewId === "auth-view" && typeof window.syncLiquidBorderSizes === "function") {
        requestAnimationFrame(window.syncLiquidBorderSizes);
    }
    if (typeof window.setLiquidAuthRunning === "function") {
        window.setLiquidAuthRunning(viewId === "auth-view");
    }
}

function setNavbarVisible(isVisible) {
    const navbar = document.getElementById("top-navbar");
    if (!navbar) return;
    if (isVisible) {
        navbar.classList.remove("hidden");
    } else {
        navbar.classList.add("hidden");
    }
}

function setActiveNavTab(moduleName) {
    const btnAccount = document.getElementById("nav-btn-account");
    if (btnAccount) btnAccount.classList.toggle("active", moduleName === "account");
}

function _profilePhotoStorageKey() {
    return `evento_profile_photo_${_currentUserThemeScope()}`;
}

function _getProfilePhoto() {
    try {
        return localStorage.getItem(_profilePhotoStorageKey()) || "";
    } catch (e) {
        return "";
    }
}

function _saveProfilePhoto(dataUrl) {
    try {
        localStorage.setItem(_profilePhotoStorageKey(), dataUrl);
        return true;
    } catch (e) {
        showAlert("לא ניתן לשמור את תמונת הפרופיל מקומית (שטח האחסון בדפדפן מלא).", "error");
        return false;
    }
}

function _removeProfilePhoto() {
    try {
        localStorage.removeItem(_profilePhotoStorageKey());
    } catch (e) {
        // Ignore storage access errors
    }
}

function _applyAvatarVisual(el, initial, photo) {
    if (!el) return;
    if (photo) {
        el.style.backgroundImage = `url("${photo}")`;
        el.classList.add("has-photo");
        el.textContent = "";
    } else {
        el.style.backgroundImage = "";
        el.classList.remove("has-photo");
        el.textContent = initial;
    }
}

function _renderUserAvatars(user) {
    const u = user || currentUser;
    const ch = ((u && (u.first_name || u.email)) || "E").trim().charAt(0).toUpperCase() || "E";
    const photo = _getProfilePhoto();
    _applyAvatarVisual(document.getElementById("nav-user-avatar"), ch, photo);
    _applyAvatarVisual(document.getElementById("profile-avatar-preview"), ch, photo);

    const uploadBtn = document.getElementById("profile-photo-upload-btn");
    const removeBtn = document.getElementById("profile-photo-remove-btn");
    if (uploadBtn) {
        uploadBtn.textContent = photo ? "החלף תמונה" : "העלה תמונת פרופיל";
    }
    if (removeBtn) {
        removeBtn.classList.toggle("hidden", !photo);
    }
}

const _profileCropState = {
    img: null,
    zoom: 1,
    offsetX: 0,
    offsetY: 0,
    dragging: false,
    lastX: 0,
    lastY: 0,
    circleDiameter: 200,
    canvasSize: 240,
    bound: false,
};

function _clampProfileCropOffsets() {
    const st = _profileCropState;
    if (!st.img) return;
    const baseScale = st.circleDiameter / Math.min(st.img.width, st.img.height);
    const drawW = st.img.width * baseScale * st.zoom;
    const drawH = st.img.height * baseScale * st.zoom;
    const maxX = Math.max(0, (drawW - st.circleDiameter) / 2);
    const maxY = Math.max(0, (drawH - st.circleDiameter) / 2);
    st.offsetX = Math.max(-maxX, Math.min(maxX, st.offsetX));
    st.offsetY = Math.max(-maxY, Math.min(maxY, st.offsetY));
}

function _drawProfileCropPreview() {
    const canvas = document.getElementById("profile-crop-canvas");
    const st = _profileCropState;
    if (!canvas || !st.img) return;
    _clampProfileCropOffsets();
    const ctx = canvas.getContext("2d");
    const size = st.canvasSize;
    const r = st.circleDiameter / 2;
    const cx = size / 2;
    const cy = size / 2;

    const baseScale = st.circleDiameter / Math.min(st.img.width, st.img.height);
    const drawW = st.img.width * baseScale * st.zoom;
    const drawH = st.img.height * baseScale * st.zoom;
    const dx = cx - drawW / 2 + st.offsetX;
    const dy = cy - drawH / 2 + st.offsetY;

    ctx.clearRect(0, 0, size, size);
    ctx.drawImage(st.img, dx, dy, drawW, drawH);

    // Dim area outside the circular avatar region
    ctx.save();
    ctx.fillStyle = "rgba(15, 22, 38, 0.58)";
    ctx.beginPath();
    ctx.rect(0, 0, size, size);
    ctx.arc(cx, cy, r, 0, Math.PI * 2, true);
    ctx.fill("evenodd");

    // Crisp white circle outline showing the exact final avatar crop
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
}

function _bindProfileCropEvents() {
    if (_profileCropState.bound) return;
    const canvas = document.getElementById("profile-crop-canvas");
    if (!canvas) return;
    _profileCropState.bound = true;

    canvas.addEventListener("pointerdown", (e) => {
        _profileCropState.dragging = true;
        _profileCropState.lastX = e.clientX;
        _profileCropState.lastY = e.clientY;
        if (canvas.setPointerCapture) canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => {
        if (!_profileCropState.dragging) return;
        _profileCropState.offsetX += e.clientX - _profileCropState.lastX;
        _profileCropState.offsetY += e.clientY - _profileCropState.lastY;
        _profileCropState.lastX = e.clientX;
        _profileCropState.lastY = e.clientY;
        _drawProfileCropPreview();
    });
    const stopDrag = () => {
        _profileCropState.dragging = false;
    };
    canvas.addEventListener("pointerup", stopDrag);
    canvas.addEventListener("pointercancel", stopDrag);
}

function openProfilePhotoModal(img) {
    const modal = document.getElementById("profile-photo-modal");
    const zoomInput = document.getElementById("profile-crop-zoom");
    if (!modal) return;
    _profileCropState.img = img;
    _profileCropState.zoom = 1;
    _profileCropState.offsetX = 0;
    _profileCropState.offsetY = 0;
    if (zoomInput) zoomInput.value = "1";
    _bindProfileCropEvents();
    modal.classList.remove("hidden");
    _syncModalBackdrop();
    _drawProfileCropPreview();
}

function closeProfilePhotoModal() {
    const modal = document.getElementById("profile-photo-modal");
    if (modal) modal.classList.add("hidden");
    _profileCropState.img = null;
    _syncModalBackdrop();
}

function updateProfilePhotoZoom(val) {
    _profileCropState.zoom = Math.max(1, Math.min(3, parseFloat(val) || 1));
    _drawProfileCropPreview();
}

function confirmProfilePhotoCrop() {
    const st = _profileCropState;
    if (!st.img) return;
    _clampProfileCropOffsets();

    const outSize = 256;
    const outCanvas = document.createElement("canvas");
    outCanvas.width = outSize;
    outCanvas.height = outSize;
    const ctx = outCanvas.getContext("2d");

    const ratio = outSize / st.circleDiameter;
    const baseScale = st.circleDiameter / Math.min(st.img.width, st.img.height);
    const drawW = st.img.width * baseScale * st.zoom * ratio;
    const drawH = st.img.height * baseScale * st.zoom * ratio;
    const dx = outSize / 2 - drawW / 2 + st.offsetX * ratio;
    const dy = outSize / 2 - drawH / 2 + st.offsetY * ratio;

    ctx.drawImage(st.img, dx, dy, drawW, drawH);
    const dataUrl = outCanvas.toDataURL("image/jpeg", 0.86);
    if (_saveProfilePhoto(dataUrl)) {
        _renderUserAvatars(currentUser);
        closeProfilePhotoModal();
        showAlert("תמונת הפרופיל עודכנה (נשמרה מקומית בלבד).", "success");
    }
}

function handleProfilePhotoUpload(event) {
    const input = event && event.target;
    const file = input && input.files && input.files[0];
    if (!file) return;
    if (!file.type || !file.type.startsWith("image/")) {
        showAlert("יש לבחור קובץ תמונה תקין.", "error");
        input.value = "";
        return;
    }

    const reader = new FileReader();
    reader.onload = () => {
        const img = new Image();
        img.onload = () => openProfilePhotoModal(img);
        img.onerror = () => showAlert("לא ניתן היה לקרוא את קובץ התמונה.", "error");
        img.src = reader.result;
    };
    reader.readAsDataURL(file);
    input.value = "";
}

function handleRemoveProfilePhoto() {
    _removeProfilePhoto();
    _renderUserAvatars(currentUser);
    showAlert("תמונת הפרופיל הוסרה.", "success");
}

function updateUserInfoInUI(user) {
    currentUser = user;
    const navNameEl = document.getElementById("nav-user-name");
    if (navNameEl) {
        navNameEl.textContent = `${user.first_name} ${user.last_name}`;
    }
    _renderUserAvatars(user);
    document.getElementById("profile-full-name").textContent = `${user.first_name} ${user.last_name}`;
    document.getElementById("profile-email").textContent = user.email;
    document.getElementById("profile-first-name").value = user.first_name;
    document.getElementById("profile-last-name").value = user.last_name;
}

function switchMainModule(moduleName) {
    hideAlert();
    setActiveNavTab(moduleName);
    if (moduleName === "events") {
        showEventsDashboard();
    } else {
        showProfileView(currentUser);
    }
}

let alertHideTimer = null;

function showAlert(message, type = "success") {
    const box = document.getElementById("alert-box");
    if (!box) return;
    if (alertHideTimer) {
        clearTimeout(alertHideTimer);
        alertHideTimer = null;
    }
    box.textContent = message;
    box.className = `alert ${type}`;
    box.onclick = hideAlert;
    const duration = type === "error" ? 6500 : 4500;
    alertHideTimer = setTimeout(() => {
        hideAlert();
    }, duration);
}

function hideAlert() {
    if (alertHideTimer) {
        clearTimeout(alertHideTimer);
        alertHideTimer = null;
    }
    const box = document.getElementById("alert-box");
    if (box) box.className = "alert hidden";
}

function switchAuthTab(tab) {
    hideAlert();
    const loginTab = document.getElementById("m-tab-login");
    const regTab = document.getElementById("m-tab-register");
    const isReg = tab !== "login";

    if (loginTab) loginTab.classList.toggle("active", !isReg);
    if (regTab) regTab.classList.toggle("active", isReg);
    document.body.classList.toggle("liquid-mobile-register", isReg);

    if (typeof window.setLiquidAuthMode === "function") {
        window.setLiquidAuthMode(isReg);
    }
}

function showAuthView() {
    hideAlert();
    setNavbarVisible(false);
    showOnlyView("auth-view");
    if (window.location.hash && !(window.location.search && (window.location.search.includes("rsvp=") || window.location.search.includes("join=")))) {
        try {
            history.replaceState(null, "", window.location.pathname + window.location.search);
        } catch (e) {
            // Ignore history API restrictions
        }
    }
}

function showForgotView() {
    hideAlert();
    setNavbarVisible(false);
    showOnlyView("forgot-view");
}

async function enterLoggedInWorkspace(user) {
    updateUserInfoInUI(user);
    setNavbarVisible(true);
    setActiveNavTab("events");
    const existingHash = String(window.location.hash || "").replace(/^#\/?/, "").trim();
    if (existingHash && existingHash !== "events") {
        const handled = await _applyRouteFromHash(window.location.hash);
        if (handled) return;
    }
    _syncBrowserRoute("#/events", { replace: true });
    showEventsDashboard();
}

function showProfileView(user) {
    if (user) {
        updateUserInfoInUI(user);
    }
    setNavbarVisible(true);
    setActiveNavTab("account");
    showOnlyView("profile-view");
    _syncBrowserRoute("#/profile");
}

function backToProfile() {
    hideAlert();
    if (currentUser) {
        showProfileView(currentUser);
    } else {
        showAuthView();
    }
}

function openVerifyScreen(mode) {
    hideAlert();
    pendingChangeMode = mode;
    verifiedCode = "";
    document.getElementById("verify-code-form").reset();

    const titleEl = document.getElementById("verify-screen-title");
    if (mode === "email") {
        titleEl.textContent = "אימות במייל לפני שינוי כתובת אימייל";
    } else if (mode === "password") {
        titleEl.textContent = "אימות במייל לפני שינוי סיסמה";
    } else {
        titleEl.textContent = "אימות במייל לפני מחיקת חשבון לצמיתות";
    }

    setActiveNavTab("account");
    showOnlyView("verify-code-view");
}

function updatePasswordChecklist() {
    const pw = document.getElementById("reg-password").value;
    const confirmPw = document.getElementById("reg-confirm-password").value;

    toggleRule("rule-len", pw.length >= 8);
    toggleRule("rule-upper", /[A-Z]/.test(pw));
    toggleRule("rule-digit", /[0-9]/.test(pw));
    toggleRule("rule-special", /[^A-Za-z0-9\s]/.test(pw));
    toggleRule("rule-match", pw.length > 0 && pw === confirmPw);
}

function toggleRule(elementId, isValid) {
    const el = document.getElementById(elementId);
    if (isValid) {
        el.classList.add("valid");
    } else {
        el.classList.remove("valid");
    }
}

const EMAIL_TRIGGER_PATHS = new Set([
    "/api/auth/forgot-password/request",
    "/api/auth/credentials/request-code",
    "/api/collaboration/add",
]);

async function apiRequest(path, method = "GET", body = null) {
    const headers = { "Content-Type": "application/json" };
    if (sessionToken) {
        headers["Authorization"] = `Bearer ${sessionToken}`;
    }
    const options = { method, headers };
    if (body) {
        options.body = JSON.stringify(body);
    }
    const res = await fetch(path, options);
    const data = await res.json();
    const basePath = path.split("?")[0];
    if (EMAIL_TRIGGER_PATHS.has(basePath)) {
        await refreshDevEmails();
    }
    return { status: res.status, data };
}

