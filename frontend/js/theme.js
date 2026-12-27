let sessionToken = localStorage.getItem("evento_session_token") || "";
let currentUser = null;
let pendingChangeMode = ""; // "email" or "password"
let verifiedCode = "";
let currentOverviewEvent = null;
let currentOverviewAccessLevel = "owner";
let cachedOrganizerEvents = [];

const ALL_VIEWS = [
    "auth-view",
    "forgot-view",
    "rsvp-view",
    "public-join-view",
    "events-dashboard-view",
    "event-form-view",
    "event-overview-view",
    "profile-view",
    "verify-code-view",
    "clean-email-view",
    "clean-password-view",
];

const HIDE_CONTEXT_BARS_VIEWS = new Set([
    "auth-view",
    "forgot-view",
    "rsvp-view",
    "public-join-view",
    "events-dashboard-view",
]);
const EVENT_TAB_SECTIONS = {
    vendors: "vendors-section",
    guests: "guests-section",
    tasks: "tasks-section",
    ai: "ai-assistant-section",
    collab: "collab-section",
};
let currentActiveViewId = "auth-view";
let currentEventTab = "vendors";
let dockCollapsed = localStorage.getItem("evento_dock_collapsed") === "true";
let topSubbarVisible = true;
let topSubbarObserver = null;

const EVENT_COLOR_PALETTES = {
    champagne: {
        id: "champagne",
        label: "חום זהוב",
        primary: "#8c6239",
        deep: "#6b4724",
        soft: "#f7efe4",
        cardScrim: "linear-gradient(180deg, rgba(46, 30, 14, 0.16) 0%, rgba(72, 48, 24, 0.62) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(78, 52, 26, 0.74) 0%, rgba(36, 24, 14, 0.42) 55%, rgba(44, 30, 16, 0.72) 100%)",
    },
    terracotta: {
        id: "terracotta",
        label: "כתום חמרה",
        primary: "#c9562e",
        deep: "#9c3b1a",
        soft: "#fdf0eb",
        cardScrim: "linear-gradient(180deg, rgba(96, 34, 20, 0.16) 0%, rgba(128, 44, 26, 0.6) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(128, 44, 24, 0.74) 0%, rgba(72, 26, 16, 0.4) 55%, rgba(64, 22, 14, 0.7) 100%)",
    },
    cobalt: {
        id: "cobalt",
        label: "כחול רויאל",
        primary: "#0b2c99",
        deep: "#071952",
        soft: "#e9eeff",
        cardScrim: "linear-gradient(180deg, rgba(10, 22, 72, 0.16) 0%, rgba(10, 24, 78, 0.62) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(11, 44, 153, 0.74) 0%, rgba(7, 25, 82, 0.42) 55%, rgba(7, 25, 82, 0.72) 100%)",
    },
    sage: {
        id: "sage",
        label: "ירוק זית",
        primary: "#2e7d62",
        deep: "#1e5945",
        soft: "#eaf5f0",
        cardScrim: "linear-gradient(180deg, rgba(16, 48, 36, 0.16) 0%, rgba(20, 62, 46, 0.62) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(24, 74, 56, 0.74) 0%, rgba(16, 44, 34, 0.4) 55%, rgba(14, 42, 32, 0.7) 100%)",
    },
    plum: {
        id: "plum",
        label: "שזיף",
        primary: "#433878",
        deep: "#2c2452",
        soft: "#f1eef9",
        cardScrim: "linear-gradient(180deg, rgba(32, 26, 62, 0.16) 0%, rgba(40, 32, 76, 0.62) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(48, 38, 92, 0.74) 0%, rgba(26, 22, 54, 0.42) 55%, rgba(24, 20, 48, 0.72) 100%)",
    },
    rose: {
        id: "rose",
        label: "בורדו רך",
        primary: "#9d4b63",
        deep: "#763347",
        soft: "#fcf0f4",
        cardScrim: "linear-gradient(180deg, rgba(84, 32, 48, 0.16) 0%, rgba(102, 42, 58, 0.6) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(110, 44, 64, 0.74) 0%, rgba(62, 24, 36, 0.4) 55%, rgba(56, 22, 34, 0.7) 100%)",
    },
    ocean: {
        id: "ocean",
        label: "טורקיז כהה",
        primary: "#1d5d82",
        deep: "#13415c",
        soft: "#ebf5fa",
        cardScrim: "linear-gradient(180deg, rgba(16, 52, 74, 0.16) 0%, rgba(20, 68, 96, 0.62) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(22, 76, 108, 0.74) 0%, rgba(14, 46, 68, 0.4) 55%, rgba(12, 40, 60, 0.72) 100%)",
    },
    charcoal: {
        id: "charcoal",
        label: "אפור גרפיט",
        primary: "#2c3444",
        deep: "#1a202c",
        soft: "#eef0f4",
        cardScrim: "linear-gradient(180deg, rgba(20, 24, 34, 0.18) 0%, rgba(24, 30, 42, 0.64) 100%)",
        heroScrim: "linear-gradient(125deg, rgba(26, 32, 44, 0.76) 0%, rgba(18, 22, 32, 0.44) 55%, rgba(16, 20, 28, 0.74) 100%)",
    },
};

const EVENT_TYPE_DEFAULT_COLOR = {
    Wedding: "champagne",
    Birthday: "terracotta",
    Party: "cobalt",
    "Family Gathering": "sage",
    Other: "plum",
};

const THEME_GALLERY_ITEMS = [
    { url: "/assets/themes/wedding.jpg", category: "Wedding", label: "שולחן חתונה בגן" },
    { url: "/assets/themes/wedding_02.jpg", category: "Wedding", label: "שביל חופה ופרחים" },
    { url: "/assets/themes/wedding_03.jpg", category: "Wedding", label: "כוסות שמפניה ונרות" },
    { url: "/assets/themes/wedding_04.jpg", category: "Wedding", label: "סחלבים לבנים" },
    { url: "/assets/themes/wedding_05.jpg", category: "Wedding", label: "סחלבים באווירת ערב" },
    { url: "/assets/themes/wedding_06.jpg", category: "Wedding", label: "שולחן ארוחה חגיגי" },
    { url: "/assets/themes/wedding_07.jpg", category: "Wedding", label: "טבע ופרחים לבנים" },
    { url: "/assets/themes/wedding_08.jpg", category: "Wedding", label: "פריחת סחלב" },
    { url: "/assets/themes/wedding_09.jpg", category: "Wedding", label: "פרחים לבנים בגן" },
    { url: "/assets/themes/wedding_10.jpg", category: "Wedding", label: "סידור סחלבים" },
    { url: "/assets/themes/birthday.jpg", category: "Birthday", label: "עוגת יום הולדת ונרות" },
    { url: "/assets/themes/birthday_02.jpg", category: "Birthday", label: "שולחן חגיגי ובלונים" },
    { url: "/assets/themes/birthday_03.jpg", category: "Birthday", label: "עוגת שוקולד חגיגית" },
    { url: "/assets/themes/birthday_04.jpg", category: "Birthday", label: "עוגה עם נרות דולקים" },
    { url: "/assets/themes/birthday_05.jpg", category: "Birthday", label: "עוגת קרם לבנה" },
    { url: "/assets/themes/birthday_06.jpg", category: "Birthday", label: "קינוח ומקרונים" },
    { url: "/assets/themes/birthday_07.jpg", category: "Birthday", label: "מארזי מקרונים צבעוניים" },
    { url: "/assets/themes/birthday_08.jpg", category: "Birthday", label: "מקרון פיסטוק" },
    { url: "/assets/themes/birthday_09.jpg", category: "Birthday", label: "מקרון קלאסי" },
    { url: "/assets/themes/birthday_10.jpg", category: "Birthday", label: "שורת מקרונים חגיגית" },
    { url: "/assets/themes/party_02.jpg", category: "Party", label: "חצר ערב ואורות אדיסון" },
    { url: "/assets/themes/party.jpg", category: "Party", label: "זיקוקי חוף בערב" },
    { url: "/assets/themes/party_03.jpg", category: "Party", label: "מופע זיקוקים" },
    { url: "/assets/themes/party_04.jpg", category: "Party", label: "אורות לילה וחגיגה" },
    { url: "/assets/themes/party_05.jpg", category: "Party", label: "זיקוקים אדומים בשמיים" },
    { url: "/assets/themes/party_06.jpg", category: "Party", label: "זיקוקים צבעוניים" },
    { url: "/assets/themes/party_07.jpg", category: "Party", label: "פסטיבל אורות מעל העיר" },
    { url: "/assets/themes/party_08.jpg", category: "Party", label: "זיקוקים זהובים" },
    { url: "/assets/themes/party_09.jpg", category: "Party", label: "זיקוקים סגולים" },
    { url: "/assets/themes/party_10.jpg", category: "Party", label: "זיקוקים מעל המים" },
    { url: "/assets/themes/family.jpg", category: "Family Gathering", label: "בראנץ׳ משפחתי בגינה" },
    { url: "/assets/themes/family_02.jpg", category: "Family Gathering", label: "שולחן פרגולה וחגיגה" },
    { url: "/assets/themes/family_03.jpg", category: "Family Gathering", label: "הכנת ארוחה ביתית" },
    { url: "/assets/themes/family_04.jpg", category: "Family Gathering", label: "מטבח חוץ משפחתי" },
    { url: "/assets/themes/family_05.jpg", category: "Family Gathering", label: "אגוזים על שולחן עץ" },
    { url: "/assets/themes/family_06.jpg", category: "Family Gathering", label: "שולחן מטבח כפרי" },
    { url: "/assets/themes/family_07.jpg", category: "Family Gathering", label: "פינת ישיבה בחצר" },
    { url: "/assets/themes/family_08.jpg", category: "Family Gathering", label: "שולחנות בגינה מול האגם" },
    { url: "/assets/themes/family_09.jpg", category: "Family Gathering", label: "ישיבה משפחתית על הדשא" },
    { url: "/assets/themes/family_10.jpg", category: "Family Gathering", label: "שולחן גן פורח" },
    { url: "/assets/themes/other.jpg", category: "Other", label: "חצר אבן וילונות פשתן" },
    { url: "/assets/themes/other_02.jpg", category: "Other", label: "לאונג׳ עץ ונרות" },
    { url: "/assets/themes/other_03.jpg", category: "Other", label: "חממה בוטנית וגן" },
    { url: "/assets/themes/other_04.jpg", category: "Other", label: "מבנה זכוכית בגן" },
    { url: "/assets/themes/other_05.jpg", category: "Other", label: "גן פרחים מקורה" },
    { url: "/assets/themes/other_06.jpg", category: "Other", label: "קונסרבטוריון ירוק" },
    { url: "/assets/themes/other_07.jpg", category: "Other", label: "כניסה לאולם בוטני" },
    { url: "/assets/themes/other_08.jpg", category: "Other", label: "בריכת נוי וחממה" },
    { url: "/assets/themes/other_09.jpg", category: "Other", label: "אדריכלות זכוכית וצלליות" },
    { url: "/assets/themes/other_10.jpg", category: "Other", label: "ביתן דקלים בשקיעה" },
];

const THEME_GALLERY_TABS = [
    { id: "all", label: "הכול" },
    { id: "Wedding", label: "חתונה" },
    { id: "Birthday", label: "יום הולדת" },
    { id: "Party", label: "מסיבה" },
    { id: "Family Gathering", label: "משפחה" },
    { id: "Other", label: "כללי" },
    { id: "mine", label: "התמונות שלי" },
];

let currentThemeGalleryTab = "all";

function _currentUserThemeScope() {
    return (currentUser && currentUser.email ? currentUser.email : "anon").trim().toLowerCase();
}

function _eventThemeStorageKey(eventId) {
    return `evento_event_theme_${_currentUserThemeScope()}_${eventId}`;
}

function _eventColorStorageKey(eventId) {
    return `evento_event_color_${_currentUserThemeScope()}_${eventId}`;
}

function _userPhotosStorageKey() {
    return `evento_user_photos_${_currentUserThemeScope()}`;
}

function _getUserPrivatePhotos() {
    try {
        const raw = localStorage.getItem(_userPhotosStorageKey());
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
        return [];
    }
}

function _saveUserPrivatePhotos(list) {
    localStorage.setItem(_userPhotosStorageKey(), JSON.stringify(list));
}

function _hashEventId(str) {
    let h = 0;
    const s = String(str || "");
    for (let i = 0; i < s.length; i++) {
        h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    }
    return Math.abs(h);
}

function getEventTheme(eventType, eventId = "") {
    const defaultColorId = EVENT_TYPE_DEFAULT_COLOR[eventType] || "plum";
    const savedColorId = eventId ? localStorage.getItem(_eventColorStorageKey(eventId)) : null;
    const palette = EVENT_COLOR_PALETTES[savedColorId] || EVENT_COLOR_PALETTES[defaultColorId] || EVENT_COLOR_PALETTES.cobalt;

    const savedImg = eventId ? localStorage.getItem(_eventThemeStorageKey(eventId)) : null;
    let imageUrl = savedImg;
    if (!imageUrl) {
        const typePhotos = THEME_GALLERY_ITEMS.filter((it) => it.category === eventType);
        const pool = typePhotos.length > 0 ? typePhotos : THEME_GALLERY_ITEMS;
        const idx = eventId ? (_hashEventId(eventId) % pool.length) : 0;
        imageUrl = pool[idx].url;
    }

    return {
        slug: palette.id,
        palette,
        image: imageUrl,
        gradient: palette.cardScrim,
        spotlightGradient: palette.heroScrim,
        isCustom: Boolean(savedImg),
    };
}

function applyActiveEventTheme(eventObj) {
    const picker = document.getElementById("event-theme-picker");
    const root = document.documentElement.style;
    if (!eventObj) {
        delete document.body.dataset.eventTheme;
        root.removeProperty("--active-event-bg");
        root.removeProperty("--active-event-gradient");
        root.removeProperty("--event-accent");
        root.removeProperty("--event-accent-deep");
        root.removeProperty("--event-accent-soft");
        if (picker) picker.classList.add("hidden");
        return;
    }
    const theme = getEventTheme(eventObj.event_type, eventObj.event_id);
    document.body.dataset.eventTheme = theme.slug;
    root.setProperty("--active-event-bg", `url('${theme.image}')`);
    root.setProperty("--active-event-gradient", theme.spotlightGradient);
    root.setProperty("--event-accent", theme.palette.primary);
    root.setProperty("--event-accent-deep", theme.palette.deep);
    root.setProperty("--event-accent-soft", theme.palette.soft);
    const themeBtn = document.getElementById("overview-theme-btn");
    if (themeBtn) themeBtn.classList.toggle("hidden", isReadOnlyViewer());
    _syncModalBackdrop();
}

let _confirmModalResolver = null;

function _syncModalBackdrop() {
    const backdrop = document.getElementById("app-modal-backdrop");
    const themeOpen = Boolean(document.getElementById("event-theme-picker") && !document.getElementById("event-theme-picker").classList.contains("hidden"));
    const editModalOpen = Boolean(document.getElementById("event-form-view") && document.getElementById("event-form-view").classList.contains("is-modal-overlay") && !document.getElementById("event-form-view").classList.contains("hidden"));
    const confirmOpen = Boolean(document.getElementById("confirm-modal") && !document.getElementById("confirm-modal").classList.contains("hidden"));
    const photoModalOpen = Boolean(document.getElementById("profile-photo-modal") && !document.getElementById("profile-photo-modal").classList.contains("hidden"));
    const anyOpen = themeOpen || editModalOpen || confirmOpen || photoModalOpen;
    if (backdrop) backdrop.classList.toggle("hidden", !anyOpen);
    document.body.classList.toggle("modal-open", anyOpen);
}

function openConfirmModal({ title = "אישור פעולה", message = "", confirmText = "אישור", isDanger = false }) {
    const modal = document.getElementById("confirm-modal");
    const titleEl = document.getElementById("confirm-modal-title");
    const msgEl = document.getElementById("confirm-modal-message");
    const okBtn = document.getElementById("confirm-modal-ok");
    if (!modal || !okBtn) return Promise.resolve(window.confirm(message));
    if (titleEl) titleEl.textContent = title;
    if (msgEl) msgEl.textContent = message;
    okBtn.textContent = confirmText;
    okBtn.className = isDanger ? "btn btn-danger" : "btn btn-primary";
    modal.classList.remove("hidden");
    _syncModalBackdrop();
    okBtn.focus();
    return new Promise((resolve) => {
        _confirmModalResolver = resolve;
    });
}

function closeConfirmModal(result) {
    const modal = document.getElementById("confirm-modal");
    if (modal) modal.classList.add("hidden");
    const resolver = _confirmModalResolver;
    _confirmModalResolver = null;
    _syncModalBackdrop();
    if (resolver) resolver(Boolean(result));
}

function closeEventFormModal() {
    const formView = document.getElementById("event-form-view");
    if (formView) {
        formView.classList.remove("is-modal-overlay");
        formView.classList.add("hidden");
    }
    _syncModalBackdrop();
}

function cancelEventForm() {
    const formView = document.getElementById("event-form-view");
    if (formView && formView.classList.contains("is-modal-overlay")) {
        closeEventFormModal();
        return;
    }
    showEventsDashboard();
}

function toggleEventThemePicker(forceState = null) {
    const picker = document.getElementById("event-theme-picker");
    if (!picker || !currentOverviewEvent) return;
    const shouldOpen = forceState !== null ? Boolean(forceState) : picker.classList.contains("hidden");
    picker.classList.toggle("hidden", !shouldOpen);
    if (shouldOpen) {
        currentThemeGalleryTab = "all";
        renderEventThemePicker();
    }
    _syncModalBackdrop();
}

function setThemeGalleryTab(tabId) {
    currentThemeGalleryTab = tabId;
    renderEventThemePicker();
}

function renderEventThemePicker() {
    if (!currentOverviewEvent) return;
    const active = getEventTheme(currentOverviewEvent.event_type, currentOverviewEvent.event_id);

    const swatchesEl = document.getElementById("event-color-swatches");
    if (swatchesEl) {
        swatchesEl.innerHTML = Object.values(EVENT_COLOR_PALETTES).map((p) => {
            const isSel = active.palette.id === p.id;
            return `<button type="button" class="etp-swatch ${isSel ? "is-active" : ""}" onclick="selectEventColorTheme('${p.id}')">
                <span class="etp-swatch-dot" style="background:${p.primary}"></span>
                <span>${p.label}</span>
            </button>`;
        }).join("");
    }

    const tabsEl = document.getElementById("event-theme-tabs");
    const myPhotos = _getUserPrivatePhotos();
    if (tabsEl) {
        tabsEl.innerHTML = THEME_GALLERY_TABS.map((t) => {
            const countSuffix = t.id === "mine" && myPhotos.length > 0 ? ` (${myPhotos.length})` : "";
            return `<button type="button" class="etp-tab ${currentThemeGalleryTab === t.id ? "active" : ""}" onclick="setThemeGalleryTab('${t.id}')">${t.label}${countSuffix}</button>`;
        }).join("");
    }

    const grid = document.getElementById("event-theme-grid");
    if (!grid) return;

    if (currentThemeGalleryTab === "mine") {
        if (myPhotos.length === 0) {
            grid.innerHTML = `<div class="muted-text small etp-empty">עדיין לא הוספת תמונות אישיות לפרופיל שלך. לחץ על "+ הוסף תמונה אישית".</div>`;
            return;
        }
        grid.innerHTML = myPhotos.map((item) => {
            const isCurrent = active.image === item.url;
            return `<div class="etp-thumb-wrap">
                <button type="button" class="etp-thumb ${isCurrent ? "is-active" : ""}" onclick="selectEventThemeById('${item.id}')" aria-label="תמונה אישית"><img class="etp-thumb-img" src="${item.url}" loading="lazy" decoding="async" alt=""></button>
                <button type="button" class="etp-thumb-del" onclick="deleteUserPrivatePhoto('${item.id}')" aria-label="הסר תמונה">✕</button>
            </div>`;
        }).join("");
        return;
    }

    const items = currentThemeGalleryTab === "all"
        ? [...myPhotos.map((m) => ({ ...m, isUser: true })), ...THEME_GALLERY_ITEMS]
        : THEME_GALLERY_ITEMS.filter((it) => it.category === currentThemeGalleryTab);

    grid.innerHTML = items.map((item, idx) => {
        const isCurrent = active.image === item.url;
        if (item.isUser) {
            return `<div class="etp-thumb-wrap">
                <button type="button" class="etp-thumb ${isCurrent ? "is-active" : ""}" onclick="selectEventThemeById('${item.id}')" aria-label="תמונה אישית"><img class="etp-thumb-img" src="${item.url}" loading="lazy" decoding="async" alt=""></button>
                <button type="button" class="etp-thumb-del" onclick="deleteUserPrivatePhoto('${item.id}')" aria-label="הסר תמונה">✕</button>
            </div>`;
        }
        const safeLabel = escapeHtml(item.label || `רקע ${idx + 1}`);
        return `<button type="button" class="etp-thumb ${isCurrent ? "is-active" : ""}" onclick="selectEventThemeImage('${item.url}')" aria-label="${safeLabel}"><img class="etp-thumb-img" src="${item.url}" loading="lazy" decoding="async" alt="${safeLabel}"></button>`;
    }).join("");
}

function selectEventColorTheme(paletteId) {
    if (!currentOverviewEvent || !EVENT_COLOR_PALETTES[paletteId]) return;
    localStorage.setItem(_eventColorStorageKey(currentOverviewEvent.event_id), paletteId);
    applyActiveEventTheme(currentOverviewEvent);
    renderEventThemePicker();
    showAlert(`ערכת הצבעים "${EVENT_COLOR_PALETTES[paletteId].label}" נשמרה לאירוע.`, "success");
}

function selectEventThemeById(photoId) {
    const found = _getUserPrivatePhotos().find((p) => p.id === photoId);
    if (found) selectEventThemeImage(found.url);
}

function selectEventThemeImage(imgUrl) {
    if (!currentOverviewEvent) return;
    try {
        localStorage.setItem(_eventThemeStorageKey(currentOverviewEvent.event_id), imgUrl);
    } catch (e) {
        showAlert("אחסון הדפדפן מלא — נסה תמונה קטנה יותר או מחק תמונות אישיות ישנות.", "error");
        return;
    }
    applyActiveEventTheme(currentOverviewEvent);
    renderEventThemePicker();
    showAlert("תמונת הרקע עודכנה ונשמרה לאירוע.", "success");
}

function deleteUserPrivatePhoto(photoId) {
    const photos = _getUserPrivatePhotos();
    const target = photos.find((p) => p.id === photoId);
    const updated = photos.filter((p) => p.id !== photoId);
    _saveUserPrivatePhotos(updated);
    if (currentOverviewEvent && target && localStorage.getItem(_eventThemeStorageKey(currentOverviewEvent.event_id)) === target.url) {
        localStorage.removeItem(_eventThemeStorageKey(currentOverviewEvent.event_id));
        applyActiveEventTheme(currentOverviewEvent);
    }
    renderEventThemePicker();
    showAlert("התמונה הוסרה מהמאגר האישי שלך.", "success");
}

function triggerEventThemeUpload() {
    const input = document.getElementById("event-theme-upload");
    if (input) {
        input.value = "";
        input.click();
    }
}

function handleUploadEventTheme(event) {
    const file = event.target.files && event.target.files[0];
    if (!file || !currentOverviewEvent) return;
    if (!file.type.startsWith("image/")) {
        showAlert("יש לבחור קובץ תמונה תקין.", "error");
        return;
    }
    const reader = new FileReader();
    reader.onload = () => {
        const img = new Image();
        img.onload = () => {
            const maxW = 1200;
            const scale = img.width > maxW ? (maxW / img.width) : 1;
            const canvas = document.createElement("canvas");
            canvas.width = Math.round(img.width * scale);
            canvas.height = Math.round(img.height * scale);
            const ctx2d = canvas.getContext("2d");
            ctx2d.drawImage(img, 0, 0, canvas.width, canvas.height);
            const dataUrl = canvas.toDataURL("image/jpeg", 0.76);
            try {
                const existing = _getUserPrivatePhotos();
                const entry = { id: `u_${Date.now()}`, url: dataUrl };
                _saveUserPrivatePhotos([entry, ...existing.slice(0, 14)]);
                localStorage.setItem(_eventThemeStorageKey(currentOverviewEvent.event_id), dataUrl);
            } catch (e) {
                showAlert("אחסון הדפדפן מלא — נסה תמונה קטנה יותר או מחק תמונות ישנות.", "error");
                return;
            }
            applyActiveEventTheme(currentOverviewEvent);
            renderEventThemePicker();
            showAlert("התמונה נשמרה במאגר האישי שלך והוחלה כרקע לאירוע.", "success");
        };
        img.onerror = () => showAlert("לא ניתן היה לקרוא את התמונה שנבחרה.", "error");
        img.src = String(reader.result || "");
    };
    reader.readAsDataURL(file);
}

const UI_ICONS = {
    check: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"></polyline></svg>`,
    maybe: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"></circle><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>`,
    cross: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>`,
    dietary: `<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"></path><path d="M7 2v20"></path><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"></path></svg>`,
    calendar: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>`,
    users: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M22 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>`,
    user: `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>`,
    store: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m2 7 4.41-4.41A2 2 0 0 1 7.83 2h8.34a2 2 0 0 1 1.42.59L22 7"></path><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"></path><path d="M15 22v-4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4"></path><path d="M2 7h20"></path></svg>`,
    checklist: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 11l3 3L22 4"></path><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"></path></svg>`,
    guestsEmpty: `<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><line x1="19" y1="8" x2="19" y2="14"></line><line x1="22" y1="11" x2="16" y2="11"></line></svg>`,
};

