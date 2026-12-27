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

/* ==========================================================
   AUTH & ACCOUNT HANDLERS (MODULE 1)
   ========================================================== */

async function handleRegister(event) {
    event.preventDefault();
    hideAlert();

    const payload = {
        first_name: document.getElementById("reg-first-name").value,
        last_name: document.getElementById("reg-last-name").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-password").value,
        confirm_password: document.getElementById("reg-confirm-password").value,
    };

    const { data } = await apiRequest("/api/auth/register", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    document.getElementById("login-email").value = payload.email;
    document.getElementById("register-form").reset();
    updatePasswordChecklist();
    switchAuthTab("login");
    showAlert(data.message, "success");
}

async function handleLogin(event) {
    event.preventDefault();
    hideAlert();

    const payload = {
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-password").value,
    };

    const { data } = await apiRequest("/api/auth/login", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    sessionToken = data.session_token;
    localStorage.setItem("evento_session_token", sessionToken);
    document.getElementById("login-form").reset();

    // Immediately transition to the main Events Management & Validation screen with Top Navbar
    enterLoggedInWorkspace(data.user);
    showAlert(data.message, "success");
}

async function handleLogout() {
    hideAlert();
    await apiRequest("/api/auth/logout", "POST", { session_token: sessionToken });
    sessionToken = "";
    currentUser = null;
    localStorage.removeItem("evento_session_token");
    showAuthView();
    showAlert("התנתקת מהמערכת בהצלחה.", "success");
}

async function handleForgotRequestCode(event) {
    event.preventDefault();
    hideAlert();

    const email = document.getElementById("forgot-email").value;
    const { data } = await apiRequest("/api/auth/forgot-password/request", "POST", { email });
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message + " (ראה בתיבת הדואר למטה)", "success");
}

async function handleForgotResetPassword(event) {
    event.preventDefault();
    hideAlert();

    const payload = {
        email: document.getElementById("forgot-email").value,
        code: document.getElementById("forgot-code").value,
        new_password: document.getElementById("forgot-new-password").value,
        confirm_new_password: document.getElementById("forgot-confirm-password").value,
    };

    const { data } = await apiRequest("/api/auth/forgot-password/reset", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    document.getElementById("forgot-reset-form").reset();
    showAuthView();
    switchAuthTab("login");
    document.getElementById("login-email").value = payload.email;
    showAlert(data.message, "success");
}

async function handleUpdateName(event) {
    event.preventDefault();
    hideAlert();

    const payload = {
        session_token: sessionToken,
        first_name: document.getElementById("profile-first-name").value,
        last_name: document.getElementById("profile-last-name").value,
    };

    const { data } = await apiRequest("/api/auth/profile/update-name", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    showProfileView(data.user);
    showAlert(data.message, "success");
}

async function handleRequestCredentialCode() {
    hideAlert();
    const { data } = await apiRequest("/api/auth/credentials/request-code", "POST", {
        session_token: sessionToken,
    });
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message + " (הקוד מופיע בתיבת הדואר למטה)", "success");
}

async function handleVerifyCodeAndProceed(event) {
    event.preventDefault();
    hideAlert();

    const codeInput = document.getElementById("verify-code-input").value.trim();
    const { data } = await apiRequest("/api/auth/credentials/verify-code", "POST", {
        session_token: sessionToken,
        code: codeInput,
    });

    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    verifiedCode = codeInput;
    if (pendingChangeMode === "email") {
        document.getElementById("clean-email-form").reset();
        showOnlyView("clean-email-view");
    } else if (pendingChangeMode === "password") {
        document.getElementById("clean-password-form").reset();
        showOnlyView("clean-password-view");
    } else if (pendingChangeMode === "delete") {
        const { data: delData } = await apiRequest("/api/auth/credentials/delete-account", "POST", {
            session_token: sessionToken,
            code: verifiedCode,
        });
        if (!delData.ok) {
            showAlert(delData.error, "error");
            return;
        }
        verifiedCode = "";
        sessionToken = "";
        currentUser = null;
        localStorage.removeItem("evento_session_token");
        showAuthView();
        showAlert(delData.message, "success");
    }
}

async function handleSubmitNewEmail(event) {
    event.preventDefault();
    hideAlert();

    const newEmail = document.getElementById("clean-new-email").value.trim();
    const { data } = await apiRequest("/api/auth/credentials/change-email", "POST", {
        session_token: sessionToken,
        code: verifiedCode,
        new_email: newEmail,
    });

    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    verifiedCode = "";
    showProfileView(data.user);
    showAlert(data.message, "success");
}

async function handleSubmitNewPassword(event) {
    event.preventDefault();
    hideAlert();

    const newPassword = document.getElementById("clean-new-password").value;
    const confirmPassword = document.getElementById("clean-confirm-password").value;
    const { data } = await apiRequest("/api/auth/credentials/change-password", "POST", {
        session_token: sessionToken,
        code: verifiedCode,
        new_password: newPassword,
        confirm_new_password: confirmPassword,
    });

    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    verifiedCode = "";
    showProfileView(data.user);
    showAlert(data.message, "success");
}

/* ==========================================================
   EVENT MANAGEMENT HANDLERS (MODULE 2)
   ========================================================== */

function getActiveOrganizerEmail() {
    return currentUser ? currentUser.email : "israel.israeli@example.com";
}

function showEventsDashboard() {
    setNavbarVisible(true);
    setActiveNavTab("events");
    showOnlyView("events-dashboard-view");
    _syncBrowserRoute("#/events");
    loadEvents();
}

function openCreateEventForm() {
    hideAlert();
    document.getElementById("event-form-title").textContent = "יצירת אירוע חדש";
    document.getElementById("edit-event-id").value = "";
    document.getElementById("event-form").reset();
    showOnlyView("event-form-view");
    _syncBrowserRoute("#/event/new");
}

function openEditFromOverview() {
    if (!currentOverviewEvent) return;
    hideAlert();
    document.getElementById("event-form-title").textContent = "עריכת פרטי אירוע";
    document.getElementById("edit-event-id").value = currentOverviewEvent.event_id;
    document.getElementById("event-name").value = currentOverviewEvent.name;
    document.getElementById("event-type").value = currentOverviewEvent.event_type;
    document.getElementById("event-date").value = currentOverviewEvent.event_date;
    document.getElementById("event-attendees").value = currentOverviewEvent.expected_attendees;
    const formView = document.getElementById("event-form-view");
    if (formView) {
        formView.classList.add("is-modal-overlay");
        formView.classList.remove("hidden");
    }
    _syncModalBackdrop();
}

async function loadEvents() {
    const organizerId = getActiveOrganizerEmail();
    const sharedPromise = loadSharedEventsIntoDashboard(organizerId);
    const { data } = await apiRequest(`/api/events?organizer_id=${encodeURIComponent(organizerId)}`, "GET");
    const grid = document.getElementById("events-grid");

    cachedOrganizerEvents = data.ok && data.events ? data.events : [];

    const spotlightEl = document.getElementById("spotlight-banner-container");
    const addCardHtml = `
        <button type="button" class="ev-card-add" onclick="openCreateEventForm()">
            <span class="plus">+</span>
            <span>יצירת אירוע חדש</span>
        </button>`;

    if (cachedOrganizerEvents.length === 0) {
        if (spotlightEl) spotlightEl.innerHTML = "";
        grid.innerHTML = addCardHtml;
        await sharedPromise;
        return;
    }

    // Build curved cobalt spotlight banner for the nearest upcoming event (or most recent past event)
    if (spotlightEl) {
        const todayIso = new Date().toISOString().slice(0, 10);
        const upcoming = cachedOrganizerEvents
            .filter((ev) => (ev.event_date || "") >= todayIso)
            .sort((a, b) => (a.event_date || "").localeCompare(b.event_date || ""));
        const past = cachedOrganizerEvents
            .filter((ev) => (ev.event_date || "") < todayIso)
            .sort((a, b) => (b.event_date || "").localeCompare(a.event_date || ""));
        const feat = upcoming[0] || past[0];
        let countdownHtml = "";
        let tagPrefix = "האירוע הקרוב שלך";
        if (feat && feat.event_date) {
            const diff = Math.ceil((new Date(feat.event_date + "T00:00:00") - new Date()) / 86400000);
            if (diff > 0) {
                countdownHtml = `
                <div class="countdown-bubble">
                    <span class="num">${diff}</span>
                    <span class="lbl">ימים נותרו</span>
                </div>`;
            } else if (diff === 0) {
                countdownHtml = `
                <div class="countdown-bubble">
                    <span class="num">היום</span>
                    <span class="lbl">בהצלחה!</span>
                </div>`;
            } else {
                tagPrefix = "אירוע אחרון שהתקיים";
                countdownHtml = `
                <div class="countdown-bubble">
                    <span class="num">✓</span>
                    <span class="lbl">האירוע התקיים</span>
                </div>`;
            }
        }
        const featTheme = feat ? getEventTheme(feat.event_type, feat.event_id) : null;
        spotlightEl.innerHTML = feat ? `
            <div class="spotlight-event spotlight-themed" style="background-image:${featTheme.spotlightGradient}, url('${featTheme.image}');" onclick="openOverview('${escapeHtml(feat.event_id)}')">
                <div>
                    <span class="spotlight-tag">${tagPrefix} · ${escapeHtml(feat.event_type)}</span>
                    <h3>${escapeHtml(feat.name)}</h3>
                    <div class="spotlight-meta">${escapeHtml(feat.event_date)} · ${Number(feat.expected_attendees) || 0} משתתפים מתוכננים</div>
                </div>
                ${countdownHtml}
                <svg class="spotlight-wave" viewBox="0 0 1200 60" preserveAspectRatio="none" aria-hidden="true">
                    <path d="M0,30 C300,60 600,0 900,32 C1050,48 1140,26 1200,18 L1200,60 L0,60 Z" fill="#ffffff"></path>
                </svg>
            </div>
        ` : "";
    }

    const heMonths = ["ינו", "פבר", "מרץ", "אפר", "מאי", "יונ", "יול", "אוג", "ספט", "אוק", "נוב", "דצמ"];

    grid.innerHTML = cachedOrganizerEvents
        .map((ev) => {
            const evTheme = getEventTheme(ev.event_type, ev.event_id);
            let dayStr = "—";
            let monStr = "";
            if (ev.event_date && /^\d{4}-\d{2}-\d{2}/.test(ev.event_date)) {
                const parts = ev.event_date.slice(0, 10).split("-");
                dayStr = String(parseInt(parts[2], 10));
                monStr = heMonths[Math.max(0, Math.min(11, parseInt(parts[1], 10) - 1))];
            }
            const safeEvId = escapeHtml(ev.event_id);
            return `
            <div class="event-card ev-card" role="button" tabindex="0" onclick="openOverview('${safeEvId}')" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();openOverview('${safeEvId}');}">
                <div class="ev-cover ev-cover-themed" style="background-image:${evTheme.gradient}, url('${evTheme.image}');">
                    <span class="ev-type-pill">${escapeHtml(ev.event_type)}</span>
                    <div class="ev-date-badge"><b>${dayStr}</b><span>${monStr}</span></div>
                    <svg class="wave-cut" viewBox="0 0 400 48" preserveAspectRatio="none" aria-hidden="true">
                        <path d="M0,18 C110,32 240,4 400,20 L400,48 L0,48 Z" fill="#fffdf9"></path>
                    </svg>
                </div>
                <div class="ev-body">
                    <h3>${escapeHtml(ev.name)}</h3>
                    <div class="ev-meta-line">
                        תאריך: <strong>${escapeHtml(ev.event_date)}</strong> · משתתפים: <strong>${Number(ev.expected_attendees) || 0}</strong>
                    </div>
                    <div class="card-actions">
                        <button type="button" class="btn btn-outline" onclick="event.stopPropagation(); openCollabForEventId('${safeEvId}')">שתף</button>
                        <button type="button" class="btn btn-danger" onclick="event.stopPropagation(); deleteEventById('${safeEvId}')">מחק</button>
                    </div>
                </div>
            </div>`;
        })
        .join("") + addCardHtml;

    // Wait for shared events that were fetched in parallel
    await sharedPromise;
}

async function loadSharedEventsIntoDashboard(organizerId) {
    const sectionEl = document.getElementById("shared-events-dashboard-section");
    const sharedGrid = document.getElementById("shared-events-grid");
    if (!sectionEl || !sharedGrid) return;

    const { data } = await apiRequest(
        `/api/collaboration/shared-with-me?email=${encodeURIComponent(organizerId)}`,
        "GET"
    );

    const sharedItems = data.ok && data.shared_events ? data.shared_events.filter((s) => s.event) : [];
    if (sharedItems.length === 0) {
        sectionEl.classList.add("hidden");
        sharedGrid.innerHTML = "";
        return;
    }

    sectionEl.classList.remove("hidden");
    sharedGrid.innerHTML = sharedItems
        .map((s) => {
            const ev = s.event;
            const safeEvId = escapeHtml(ev.event_id);
            const roleLabel = s.role === "co_organizer" ? "מארגן שותף" : "צופה";
            return `
            <div class="event-card shared-event-card" role="button" tabindex="0" onclick="openOverview('${safeEvId}')" onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();openOverview('${safeEvId}');}">
                <div>
                    <span class="type-badge">${escapeHtml(ev.event_type)}</span>
                    <span class="role-pill">${roleLabel}</span>
                    <h3>${escapeHtml(ev.name)}</h3>
                    <div class="event-meta">
                        <span class="meta-icon-row">${UI_ICONS.calendar} תאריך: <strong>${escapeHtml(ev.event_date)}</strong></span>
                        <span class="meta-icon-row">${UI_ICONS.users} משתתפים מתוכננים: <strong>${Number(ev.expected_attendees) || 0}</strong></span>
                        <span class="meta-icon-row">${UI_ICONS.user} בעל האירוע: <strong>${escapeHtml(ev.organizer_id)}</strong></span>
                    </div>
                </div>
            </div>
        `;
        })
        .join("");
}

function isReadOnlyViewer() {
    return currentOverviewAccessLevel === "viewer";
}

function applyOverviewPermissions(accessLevel) {
    currentOverviewAccessLevel = accessLevel || "owner";
    const canEdit = currentOverviewAccessLevel === "owner" || currentOverviewAccessLevel === "co_organizer";
    const isOwner = currentOverviewAccessLevel === "owner";
    const toggle = (id, visible) => {
        const el = document.getElementById(id);
        if (el) el.classList.toggle("hidden", !visible);
    };
    toggle("overview-edit-btn", canEdit);
    toggle("overview-delete-btn", isOwner);
    toggle("vendor-add-btn", canEdit);
    toggle("guest-add-btn", canEdit);
    toggle("guest-import-btn", canEdit);
    toggle("task-add-btn", canEdit);
    toggle("ai-clear-btn", canEdit);
}

async function openOverview(eventId, initialTab = "vendors") {
    hideAlert();
    const organizerId = getActiveOrganizerEmail();
    const { data } = await apiRequest(
        `/api/events/detail?event_id=${encodeURIComponent(eventId)}&organizer_id=${encodeURIComponent(organizerId)}`,
        "GET"
    );
    if (!data.ok) {
        showAlert(data.error, "error");
        return false;
    }

    currentOverviewEvent = data.event;
    applyOverviewPermissions(data.access_level || "owner");
    document.getElementById("overview-badge").textContent = currentOverviewEvent.event_type;
    document.getElementById("overview-name").textContent = currentOverviewEvent.name;
    document.getElementById("overview-date").textContent = currentOverviewEvent.event_date;
    document.getElementById("overview-attendees").textContent = currentOverviewEvent.expected_attendees;
    const isMe = currentUser && currentUser.email && currentOverviewEvent.organizer_id === currentUser.email;
    const orgDisplay = isMe
        ? `${currentUser.first_name || ""} ${currentUser.last_name || ""}`.trim() || currentOverviewEvent.organizer_id
        : currentOverviewEvent.organizer_id;
    document.getElementById("overview-organizer").textContent = orgDisplay;
    const cdEl = document.getElementById("overview-countdown");
    if (cdEl && currentOverviewEvent.event_date) {
        const diff = Math.ceil((new Date(currentOverviewEvent.event_date + "T00:00:00") - new Date()) / 86400000);
        cdEl.textContent = diff > 0 ? `בעוד ${diff} ימים` : (diff === 0 ? "היום!" : `עבר לפני ${Math.abs(diff)} ימים`);
    }
    const typeTextEl = document.getElementById("overview-type-text");
    if (typeTextEl) {
        typeTextEl.textContent = currentOverviewEvent.event_type;
    }
    syncPublicRsvpBar();

    showOnlyView("event-overview-view");
    applyActiveEventTheme(currentOverviewEvent);
    const collabEventIdEl = document.getElementById("collab-event-id");
    if (collabEventIdEl) collabEventIdEl.value = currentOverviewEvent.event_id;
    const addCollabForm = document.getElementById("add-collab-form");
    if (addCollabForm) addCollabForm.classList.toggle("hidden", currentOverviewAccessLevel !== "owner");
    loadedEventTabs.clear();
    expandedVendorIds.clear();
    expandedGuestIds.clear();
    closeVendorForm();
    closeGuestForm();
    closeTaskForm();
    document.getElementById("vendor-filter").value = "";
    const guestFilter = document.getElementById("guest-filter");
    if (guestFilter) guestFilter.value = "";
    const guestSearch = document.getElementById("guest-search");
    if (guestSearch) guestSearch.value = "";
    const taskFilter = document.getElementById("task-filter");
    if (taskFilter) taskFilter.value = "";
    switchEventTab(initialTab);
    return true;
}

/* ==========================================================
   VENDOR MANAGEMENT (MODULE 4)
   ========================================================== */

const VENDOR_CATEGORY_LABELS = {
    Venue: "אולם / מקום",
    Catering: "קייטרינג",
    Photography: "צילום",
    Music: "מוזיקה / DJ",
    Decoration: "עיצוב",
    Other: "אחר",
};
const PAYMENT_STATUS_LABELS = {
    not_paid: "לא שולם",
    deposit_paid: "שולמה מקדמה",
    fully_paid: "שולם במלואו",
};
let cachedVendors = [];
const expandedVendorIds = new Set();
const expandedGuestIds = new Set();

function toggleVendorDetails(vendorId, event) {
    if (event && event.target && event.target.closest("button, input, select, label, a")) {
        return;
    }
    const row = document.querySelector(`#vendors-list .vendor-row[data-vendor-id="${vendorId}"]`);
    if (!row) return;
    const willExpand = !row.classList.contains("is-expanded");
    row.classList.toggle("is-expanded", willExpand);
    if (willExpand) {
        expandedVendorIds.add(vendorId);
    } else {
        expandedVendorIds.delete(vendorId);
    }
}

function toggleGuestDetails(guestId, event) {
    if (event && event.target && event.target.closest("button, input, select, label, a")) {
        return;
    }
    const row = document.querySelector(`#guests-list .vendor-row[data-guest-id="${guestId}"]`);
    if (!row) return;
    const willExpand = !row.classList.contains("is-expanded");
    row.classList.toggle("is-expanded", willExpand);
    if (willExpand) {
        expandedGuestIds.add(guestId);
    } else {
        expandedGuestIds.delete(guestId);
    }
}

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
}

function formatShekels(amount) {
    return "₪" + Number(amount || 0).toLocaleString("he-IL", { maximumFractionDigits: 2 });
}

function daysUntilCurrentEvent() {
    if (!currentOverviewEvent) return null;
    const eventDay = new Date(currentOverviewEvent.event_date + "T00:00:00");
    return Math.ceil((eventDay - new Date()) / 86400000);
}

async function loadVendors() {
    if (!currentOverviewEvent) return;
    const container = document.getElementById("vendors-list");
    if (container && !container.children.length) renderListSkeleton(container, 3);
    const category = document.getElementById("vendor-filter").value;
    let url = `/api/vendors?event_id=${encodeURIComponent(currentOverviewEvent.event_id)}`;
    if (category) url += `&category=${encodeURIComponent(category)}`;

    const { data } = await apiRequest(url, "GET");
    if (!data.ok) {
        container.innerHTML = `<p class="muted-text">${escapeHtml(data.error)}</p>`;
        return;
    }
    cachedVendors = data.vendors;
    const s = data.summary;
    document.getElementById("vs-count").textContent = s.vendor_count;
    document.getElementById("vs-total").textContent = formatShekels(s.total_quoted);
    document.getElementById("vs-paid").textContent = formatShekels(s.total_paid);
    document.getElementById("vs-balance").textContent = formatShekels(s.balance_due);

    if (cachedVendors.length === 0) {
        container.innerHTML = `
            <div class="empty-state empty-state-rich">
                <div class="empty-state-icon">${UI_ICONS.store}</div>
                <p>${category ? "אין ספקים בקטגוריה זו." : "עדיין לא נוספו ספקים או הצעות מחיר לאירוע."}</p>
                ${!category && !isReadOnlyViewer() ? `<button type="button" class="btn btn-primary btn-sm" onclick="openVendorForm()">+ הוסף ספק ראשון</button>` : ""}
            </div>`;
        return;
    }

    const days = daysUntilCurrentEvent();
    const urgent = days !== null && days >= 0 && days <= 7;
    container.innerHTML = cachedVendors.map((v) => {
        const isSelected = Boolean(v.is_selected);
        const owes = v.balance_due > 0;
        const warn = urgent && isSelected && owes;
        const readOnly = isReadOnlyViewer();
        const isExpanded = expandedVendorIds.has(v.vendor_id);
        const detailLines = [];
        if (v.phone) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">פלאפון:</span> <span dir="ltr">${escapeHtml(v.phone)}</span></div>`);
        if (v.email) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">אימייל:</span> <span dir="ltr">${escapeHtml(v.email)}</span></div>`);
        if (v.notes) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">הערות:</span> <span>${escapeHtml(v.notes)}</span></div>`);
        const detailsHtml = detailLines.length > 0
            ? detailLines.join("")
            : `<div class="vendor-detail-line muted-text">לא הוזנו פרטי קשר או הערות.</div>`;
        return `
        <div class="vendor-row vendor-expandable ${warn ? "vendor-urgent" : ""} ${isSelected ? "vendor-is-selected" : "vendor-candidate"} ${isExpanded ? "is-expanded" : ""}" data-vendor-id="${v.vendor_id}" onclick="toggleVendorDetails('${v.vendor_id}', event)">
            <div class="vendor-main">
                <label class="vendor-select-pill ${isSelected ? "is-selected" : ""}">
                    <input type="checkbox" class="vendor-select-checkbox" ${isSelected ? "checked" : ""} ${readOnly ? "disabled" : ""} onchange="toggleVendorSelected('${v.vendor_id}', this.checked, this)">
                    <span>${isSelected ? "✓ נבחר" : "בחר לתקציב"}</span>
                </label>
                <span class="role-pill">${escapeHtml(VENDOR_CATEGORY_LABELS[v.category] || v.category)}</span>
                <strong>${escapeHtml(v.name)}</strong>
                ${warn ? `<span class="vendor-warning">⚠️ נותרו ${days} ימים לאירוע ויש יתרה פתוחה</span>` : ""}
            </div>
            <div class="vendor-money">
                <span>הצעה: <strong>${formatShekels(v.quoted_price)}</strong></span>
                ${isSelected ? `
                <span>יתרה: <strong class="${owes ? "balance" : "paid"}">${formatShekels(v.balance_due)}</strong></span>
                <select class="status-select status-${v.payment_status}" onchange="updateVendorStatus('${v.vendor_id}', this.value)" aria-label="סטטוס תשלום" ${readOnly ? "disabled" : ""}>
                    ${Object.entries(PAYMENT_STATUS_LABELS).map(([k, label]) => `<option value="${k}" ${k === v.payment_status ? "selected" : ""}>${label}</option>`).join("")}
                </select>` : `<span class="vendor-quote-badge">הצעה בלבד · לא בתקציב</span>`}
            </div>
            ${readOnly ? "" : `
            <div class="vendor-actions">
                <button type="button" class="btn btn-outline btn-sm" onclick="openVendorForm('${v.vendor_id}')">ערוך</button>
                <button type="button" class="btn btn-danger btn-sm" onclick="deleteVendor('${v.vendor_id}')">מחק</button>
            </div>`}
            <div class="vendor-details-panel">
                ${detailsHtml}
            </div>
        </div>`;
    }).join("");
}

function openVendorForm(vendorId = "") {
    const v = cachedVendors.find((x) => x.vendor_id === vendorId);
    document.getElementById("vendor-id").value = v ? v.vendor_id : "";
    document.getElementById("vendor-name").value = v ? v.name : "";
    document.getElementById("vendor-category").value = v ? v.category : (document.getElementById("vendor-filter").value || "Venue");
    document.getElementById("vendor-phone").value = v ? v.phone : "";
    document.getElementById("vendor-email").value = v ? v.email : "";
    document.getElementById("vendor-price").value = v && v.quoted_price ? v.quoted_price : "";
    document.getElementById("vendor-deposit").value = v && v.deposit ? v.deposit : "";
    document.getElementById("vendor-status").value = v ? v.payment_status : "not_paid";
    document.getElementById("vendor-notes").value = v ? v.notes : "";
    const selectedCb = document.getElementById("vendor-selected");
    if (selectedCb) selectedCb.checked = v ? Boolean(v.is_selected) : false;
    document.getElementById("vendor-save-btn").textContent = v ? "עדכן ספק" : "שמור ספק";
    document.getElementById("vendor-form").classList.remove("hidden");
    document.getElementById("vendor-name").focus();
}

function closeVendorForm() {
    document.getElementById("vendor-form").classList.add("hidden");
    document.getElementById("vendor-form").reset();
    document.getElementById("vendor-id").value = "";
}

async function handleSaveVendor(event) {
    event.preventDefault();
    hideAlert();
    const vendorId = document.getElementById("vendor-id").value;
    const payload = {
        name: document.getElementById("vendor-name").value,
        category: document.getElementById("vendor-category").value,
        phone: document.getElementById("vendor-phone").value,
        email: document.getElementById("vendor-email").value,
        quoted_price: document.getElementById("vendor-price").value || 0,
        deposit: document.getElementById("vendor-deposit").value || 0,
        payment_status: document.getElementById("vendor-status").value,
        notes: document.getElementById("vendor-notes").value,
        is_selected: Boolean(document.getElementById("vendor-selected")?.checked),
    };
    let endpoint = "/api/vendors/create";
    if (vendorId) {
        endpoint = "/api/vendors/update";
        payload.vendor_id = vendorId;
    } else {
        payload.event_id = currentOverviewEvent.event_id;
    }
    const { data } = await apiRequest(endpoint, "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    closeVendorForm();
    await loadVendors();
}

async function updateVendorStatus(vendorId, status) {
    const { data } = await apiRequest("/api/vendors/update", "POST", { vendor_id: vendorId, payment_status: status });
    if (!data.ok) showAlert(data.error, "error");
    await loadVendors();
}

async function toggleVendorSelected(vendorId, isSelected, checkboxEl = null) {
    if (checkboxEl) checkboxEl.disabled = true;
    const { data } = await apiRequest("/api/vendors/update", "POST", {
        vendor_id: vendorId,
        is_selected: Boolean(isSelected),
    });
    if (!data.ok) {
        showAlert(data.error || "שגיאה בעדכון בחירת הספק.", "error");
    } else if (data.vendor && Boolean(data.vendor.is_selected) !== Boolean(isSelected)) {
        showAlert("השרת לא שמר את בחירת הספק — יש להפעיל מחדש את השרת.", "error");
    }
    await loadVendors();
}

async function deleteVendor(vendorId) {
    const v = cachedVendors.find((x) => x.vendor_id === vendorId);
    const ok = await openConfirmModal({
        title: "מחיקת ספק",
        message: `אתה בטוח שאתה רוצה למחוק את הספק "${v ? v.name : ""}"?`,
        confirmText: "מחק",
        isDanger: true,
    });
    if (!ok) return;
    const { data } = await apiRequest("/api/vendors/delete", "POST", { vendor_id: vendorId });
    showAlert(data.ok ? data.message : data.error, data.ok ? "success" : "error");
    await loadVendors();
}

/* ==========================================================
   AI PLANNING ASSISTANT (MODULE 5 - EPICS #31 & #116, US #438)
   ========================================================== */

let cachedAiMessages = [];

/* ==========================================================
   GUEST MANAGEMENT & PUBLIC RSVP (MODULE 6 - EPICS #1 & #21)
   ========================================================== */

const RSVP_LABELS = {
    pending: "ממתין",
    attending: "מגיע",
    maybe: "לא יודע / אולי",
    declined: "לא מגיע",
};
let cachedGuests = [];
let currentPublicRsvpMaxGuests = null;
let _guestSearchTimer = null;

function debouncedLoadGuests() {
    if (_guestSearchTimer) clearTimeout(_guestSearchTimer);
    _guestSearchTimer = setTimeout(() => {
        _guestSearchTimer = null;
        loadGuests();
    }, 200);
}

async function loadGuests() {
    if (!currentOverviewEvent) return;
    const container = document.getElementById("guests-list");
    if (!container) return;
    if (!container.children.length) renderListSkeleton(container, 3);
    const status = document.getElementById("guest-filter").value;
    const search = document.getElementById("guest-search").value.trim();
    let url = `/api/guests?event_id=${encodeURIComponent(currentOverviewEvent.event_id)}`;
    if (status) url += `&status=${encodeURIComponent(status)}`;
    if (search) url += `&q=${encodeURIComponent(search)}`;

    const { data } = await apiRequest(url, "GET");
    if (!data.ok) {
        container.innerHTML = `<p class="muted-text">${escapeHtml(data.error)}</p>`;
        return;
    }
    cachedGuests = data.guests || [];
    const s = data.summary;
    document.getElementById("gs-total").textContent = s.total_guests;
    document.getElementById("gs-pending").textContent = s.pending;
    document.getElementById("gs-headcount").textContent = s.confirmed_headcount;

    const capWarn = document.getElementById("guest-capacity-warning");
    if (capWarn && currentOverviewEvent) {
        const expected = Number(currentOverviewEvent.expected_attendees || 0);
        if (expected > 0 && s.confirmed_headcount > expected) {
            capWarn.textContent = `⚠️ חריגת קיבולת: ${s.confirmed_headcount} משתתפים מאושרים לעומת ${expected} מתוכננים (+${s.confirmed_headcount - expected}).`;
            capWarn.classList.remove("hidden");
        } else {
            capWarn.textContent = "";
            capWarn.classList.add("hidden");
        }
    }

    if (cachedGuests.length === 0) {
        container.innerHTML = `
            <div class="empty-state empty-state-rich">
                <div class="empty-state-icon">${UI_ICONS.guestsEmpty}</div>
                <p>אין עדיין מוזמנים להצגה.</p>
                ${!isReadOnlyViewer() ? `<button type="button" class="btn btn-primary btn-sm" onclick="openGuestForm()">+ הוסף מוזמן ראשון</button>` : ""}
            </div>`;
        return;
    }
    container.innerHTML = cachedGuests.map((g) => {
        const maxLabel = g.max_guests !== null && g.max_guests !== undefined ? `עד ${g.max_guests}` : "ללא הגבלה";
        const maxAttr = g.max_guests !== null && g.max_guests !== undefined ? `max="${g.max_guests}"` : "";
        const attVal = g.attending_count ?? g.headcount ?? 0;
        const mayVal = g.maybe_count ?? 0;
        const decVal = g.declined_count ?? 0;
        const readOnly = isReadOnlyViewer();
        const disabledAttr = readOnly ? "disabled" : "";
        const safeName = escapeHtml(g.name);
        const isExpanded = expandedGuestIds.has(g.guest_id);
        const detailLines = [];
        if (g.phone) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">פלאפון:</span> <span dir="ltr">${escapeHtml(g.phone)}</span></div>`);
        if (g.email) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">אימייל:</span> <span dir="ltr">${escapeHtml(g.email)}</span></div>`);
        if (g.dietary_notes) detailLines.push(`<div class="vendor-detail-line"><span class="vendor-detail-label">הערות:</span> <span>${escapeHtml(g.dietary_notes)}</span></div>`);
        const detailsHtml = detailLines.length > 0
            ? detailLines.join("")
            : `<div class="vendor-detail-line muted-text">לא הוזנו פרטי קשר או הערות.</div>`;
        return `
        <div class="vendor-row vendor-expandable ${isExpanded ? "is-expanded" : ""}" data-guest-id="${g.guest_id}" onclick="toggleGuestDetails('${g.guest_id}', event)">
            <div class="vendor-main">
                <span class="role-pill">${escapeHtml(RSVP_LABELS[g.rsvp_status] || g.rsvp_status)}</span>
                <strong>${safeName}</strong>
            </div>
            <div class="vendor-money guest-split-controls">
                <span class="guest-quota-badge">מכסה: <strong>${maxLabel}</strong></span>
                <div class="guest-split-inline" data-guest-id="${g.guest_id}" data-max-guests="${g.max_guests ?? ""}" data-orig-att="${attVal}" data-orig-may="${mayVal}" data-orig-dec="${decVal}">
                    <label class="split-chip split-attending">
                        <span class="chip-icon">${UI_ICONS.check}</span>
                        <input type="number" class="guest-split-input" data-field="attending_count" min="0" ${maxAttr} value="${attVal}" aria-label="מגיעים עבור ${safeName}" ${disabledAttr} oninput="onInlineSplitInput(this)" onkeydown="onInlineSplitKeydown(event, '${g.guest_id}')">
                    </label>
                    <label class="split-chip split-maybe">
                        <span class="chip-icon">${UI_ICONS.maybe}</span>
                        <input type="number" class="guest-split-input" data-field="maybe_count" min="0" ${maxAttr} value="${mayVal}" aria-label="לא יודעים עבור ${safeName}" ${disabledAttr} oninput="onInlineSplitInput(this)" onkeydown="onInlineSplitKeydown(event, '${g.guest_id}')">
                    </label>
                    <label class="split-chip split-declined">
                        <span class="chip-icon">${UI_ICONS.cross}</span>
                        <input type="number" class="guest-split-input" data-field="declined_count" min="0" ${maxAttr} value="${decVal}" aria-label="לא מגיעים עבור ${safeName}" ${disabledAttr} oninput="onInlineSplitInput(this)" onkeydown="onInlineSplitKeydown(event, '${g.guest_id}')">
                    </label>
                    ${readOnly ? "" : `<button type="button" class="btn btn-primary btn-sm guest-split-save" onclick="saveInlineGuestSplit('${g.guest_id}')" disabled>שמור</button>`}
                </div>
            </div>
            <div class="vendor-actions guest-actions">
                <div class="guest-action-group guest-share-group">
                    <button type="button" class="btn btn-outline btn-icon-only" data-action="copy-rsvp" onclick="copyRsvpLink('${g.rsvp_token}')" aria-label="העתק קישור RSVP אישי">
                        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"></circle><circle cx="6" cy="12" r="3"></circle><circle cx="18" cy="19" r="3"></circle><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"></line><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"></line></svg>
                    </button>
                    <button type="button" class="btn btn-whatsapp btn-icon-only" onclick="shareRsvpWhatsApp('${g.guest_id}')" aria-label="שלח בווטסאפ">
                        <svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true"><path d="M20.52 3.48A11.86 11.86 0 0 0 12.06 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.15 1.59 5.95L0 24l6.33-1.66a11.86 11.86 0 0 0 5.73 1.46h.01c6.55 0 11.89-5.34 11.9-11.9a11.82 11.82 0 0 0-3.45-8.42Zm-8.46 18.3h-.01a9.87 9.87 0 0 1-5.04-1.38l-.36-.22-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.52-5.23c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.13 1.03 7 2.9a9.82 9.82 0 0 1 2.89 7c0 5.45-4.44 9.87-9.86 9.87Zm5.42-7.41c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.65.07-.3-.15-1.26-.46-2.4-1.48-.89-.79-1.49-1.77-1.66-2.07-.17-.3-.02-.46.13-.61.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.21-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.22 3.08.15.2 2.1 3.21 5.09 4.5.71.31 1.26.49 1.69.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2.01-1.41.25-.7.25-1.29.17-1.41-.07-.12-.27-.2-.57-.35Z"/></svg>
                    </button>
                    <button type="button" class="btn btn-outline btn-icon-only" onclick="shareRsvpEmail('${g.guest_id}')" aria-label="שלח במייל">
                        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="20" height="16" rx="2"></rect><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"></path></svg>
                    </button>
                </div>
                ${readOnly ? "" : `
                <span class="guest-actions-divider" aria-hidden="true"></span>
                <div class="guest-action-group guest-manage-group">
                    <button type="button" class="btn btn-outline btn-sm" onclick="openGuestForm('${g.guest_id}')">ערוך</button>
                    <button type="button" class="btn btn-danger btn-sm" onclick="deleteGuest('${g.guest_id}')">מחק</button>
                </div>`}
            </div>
            <div class="vendor-details-panel">
                ${detailsHtml}
            </div>
        </div>`;
    }).join("");
}

function triggerGuestImport() {
    const input = document.getElementById("guest-import-file");
    if (input) {
        input.value = "";
        input.click();
    }
}

async function handleImportGuestsFile(event) {
    const file = event.target.files && event.target.files[0];
    if (!file || !currentOverviewEvent) return;
    hideAlert();

    const reader = new FileReader();
    reader.onload = async () => {
        const dataUrl = String(reader.result || "");
        const commaIdx = dataUrl.indexOf(",");
        const base64 = commaIdx >= 0 ? dataUrl.slice(commaIdx + 1) : dataUrl;
        const { data } = await apiRequest("/api/guests/import", "POST", {
            event_id: currentOverviewEvent.event_id,
            filename: file.name,
            content_base64: base64,
        });
        if (!data.ok) {
            showAlert(data.error || "שגיאה בייבוא הקובץ.", "error");
            return;
        }
        let msg = data.message || `יובאו ${data.imported_count || 0} מוזמנים.`;
        if (Array.isArray(data.errors) && data.errors.length > 0) {
            msg += " · " + data.errors.slice(0, 3).join(" | ");
        }
        showAlert(msg, data.imported_count > 0 ? "success" : "error");
        await loadGuests();
    };
    reader.onerror = () => {
        showAlert("שגיאה בקריאת הקובץ מהמחשב.", "error");
    };
    reader.readAsDataURL(file);
}

function exportGuestsCsv() {
    if (!cachedGuests || cachedGuests.length === 0) {
        showAlert("אין מוזמנים לייצוא.", "error");
        return;
    }
    const csvCell = (val) => {
        let s = String(val ?? "");
        if (/^[=+\-@\t\r]/.test(s)) {
            s = `'${s}`;
        }
        return `"${s.replace(/"/g, '""')}"`;
    };
    const header = ["שם", "אימייל", "טלפון", "סטטוס RSVP", "מקס׳ נפשות", "מגיעים", "לא יודעים", "לא מגיעים", "הערות תזונה"].map(csvCell).join(",");
    const rows = cachedGuests.map((g) => [
        g.name,
        g.email,
        g.phone,
        RSVP_LABELS[g.rsvp_status] || g.rsvp_status,
        g.max_guests !== null && g.max_guests !== undefined ? g.max_guests : "ללא הגבלה",
        g.attending_count ?? g.headcount ?? 0,
        g.maybe_count ?? 0,
        g.declined_count ?? 0,
        g.dietary_notes,
    ].map(csvCell).join(","));
    const csvContent = "\uFEFF" + [header, ...rows].join("\r\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const safeName = (currentOverviewEvent && currentOverviewEvent.name ? currentOverviewEvent.name : "guests")
        .replace(/[^\w\u0590-\u05FF-]+/g, "_");
    a.href = url;
    a.download = `evento_guests_${safeName}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showAlert(`יוצאו ${cachedGuests.length} מוזמנים לקובץ CSV.`, "success");
}

function openGuestForm(guestId = "") {
    const form = document.getElementById("guest-form");
    if (!form) return;
    const g = cachedGuests.find((x) => x.guest_id === guestId);
    document.getElementById("guest-id").value = g ? g.guest_id : "";
    document.getElementById("guest-name").value = g ? g.name : "";
    document.getElementById("guest-email").value = g ? g.email : "";
    document.getElementById("guest-phone").value = g ? g.phone : "";
    const maxInput = document.getElementById("guest-max-guests");
    if (maxInput) maxInput.value = g && g.max_guests !== null && g.max_guests !== undefined ? g.max_guests : "";
    const attInput = document.getElementById("guest-attending-count");
    const mayInput = document.getElementById("guest-maybe-count");
    const decInput = document.getElementById("guest-declined-count");
    if (attInput) attInput.value = g ? (g.attending_count ?? g.headcount ?? 0) : 0;
    if (mayInput) mayInput.value = g ? (g.maybe_count ?? 0) : 0;
    if (decInput) decInput.value = g ? (g.declined_count ?? 0) : 0;
    document.getElementById("guest-dietary").value = g ? g.dietary_notes : "";
    document.getElementById("guest-save-btn").textContent = g ? "עדכן מוזמן" : "שמור מוזמן";
    form.classList.remove("hidden");
    document.getElementById("guest-name").focus();
}

function closeGuestForm() {
    const form = document.getElementById("guest-form");
    if (!form) return;
    form.classList.add("hidden");
    form.reset();
    document.getElementById("guest-id").value = "";
}

async function handleSaveGuest(event) {
    event.preventDefault();
    hideAlert();
    const guestId = document.getElementById("guest-id").value;
    const maxRaw = (document.getElementById("guest-max-guests")?.value || "").trim();
    const payload = {
        name: document.getElementById("guest-name").value,
        email: document.getElementById("guest-email").value,
        phone: document.getElementById("guest-phone").value,
        max_guests: maxRaw === "" ? null : parseInt(maxRaw, 10),
        attending_count: parseInt(document.getElementById("guest-attending-count")?.value || "0", 10),
        maybe_count: parseInt(document.getElementById("guest-maybe-count")?.value || "0", 10),
        declined_count: parseInt(document.getElementById("guest-declined-count")?.value || "0", 10),
        dietary_notes: document.getElementById("guest-dietary").value,
    };
    let endpoint = "/api/guests/create";
    if (guestId) {
        endpoint = "/api/guests/update";
        payload.guest_id = guestId;
    } else {
        payload.event_id = currentOverviewEvent.event_id;
    }
    const { data } = await apiRequest(endpoint, "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    closeGuestForm();
    await loadGuests();
}

function _readInlineSplitValues(groupEl) {
    const getVal = (field) => {
        const raw = (groupEl.querySelector(`input[data-field="${field}"]`)?.value ?? "").trim();
        return raw === "" ? 0 : parseInt(raw, 10);
    };
    return {
        attending_count: getVal("attending_count"),
        maybe_count: getVal("maybe_count"),
        declined_count: getVal("declined_count"),
    };
}

function onInlineSplitInput(inputEl) {
    const groupEl = inputEl && inputEl.closest(".guest-split-inline");
    if (!groupEl) return;
    const { attending_count: att, maybe_count: may, declined_count: dec } = _readInlineSplitValues(groupEl);
    const origAtt = parseInt(groupEl.dataset.origAtt || "0", 10);
    const origMay = parseInt(groupEl.dataset.origMay || "0", 10);
    const origDec = parseInt(groupEl.dataset.origDec || "0", 10);
    const maxRaw = (groupEl.dataset.maxGuests || "").trim();
    const maxGuests = maxRaw === "" ? null : parseInt(maxRaw, 10);

    const invalidNum = Number.isNaN(att) || Number.isNaN(may) || Number.isNaN(dec) || att < 0 || may < 0 || dec < 0;
    const overQuota = maxGuests !== null && !invalidNum && (att + may + dec > maxGuests);
    groupEl.classList.toggle("is-over-quota", invalidNum || overQuota);

    const saveBtn = groupEl.querySelector(".guest-split-save");
    if (saveBtn) {
        const isDirty = att !== origAtt || may !== origMay || dec !== origDec;
        saveBtn.disabled = !isDirty;
    }
}

function onInlineSplitKeydown(event, guestId) {
    if (event.key === "Enter") {
        event.preventDefault();
        saveInlineGuestSplit(guestId);
    }
}

async function saveInlineGuestSplit(guestId) {
    const groupEl = Array.from(document.querySelectorAll(".guest-split-inline"))
        .find((el) => el.dataset.guestId === guestId);
    if (!groupEl) return;
    hideAlert();

    const { attending_count, maybe_count, declined_count } = _readInlineSplitValues(groupEl);
    if (
        Number.isNaN(attending_count) || Number.isNaN(maybe_count) || Number.isNaN(declined_count)
        || attending_count < 0 || maybe_count < 0 || declined_count < 0
    ) {
        showAlert("כמות המשתתפים חייבת להיות מספר שלם אי-שלילי.", "error");
        return;
    }

    const { data } = await apiRequest("/api/guests/update", "POST", {
        guest_id: guestId,
        attending_count,
        maybe_count,
        declined_count,
    });
    if (!data.ok) {
        showAlert(data.error || "שגיאה בעדכון כמות המשתתפים.", "error");
        return;
    }
    showAlert(data.message || "פרטי המוזמן עודכנו.", "success");
    await loadGuests();
}

async function deleteGuest(guestId) {
    const g = cachedGuests.find((x) => x.guest_id === guestId);
    const ok = await openConfirmModal({
        title: "הסרת מוזמן",
        message: `אתה בטוח שאתה רוצה להסיר את המוזמן "${g ? g.name : ""}"?`,
        confirmText: "הסר",
        isDanger: true,
    });
    if (!ok) return;
    const { data } = await apiRequest("/api/guests/delete", "POST", { guest_id: guestId });
    showAlert(data.ok ? data.message : data.error, data.ok ? "success" : "error");
    await loadGuests();
}

function copyRsvpLink(token) {
    const url = `${window.location.origin}/?rsvp=${encodeURIComponent(token)}`;
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).catch(() => { });
    }
    showAlert(`קישור RSVP אישי הועתק: ${url}`, "success");
}

function _buildRsvpInviteMessage(guest) {
    const url = `${window.location.origin}/?rsvp=${encodeURIComponent(guest.rsvp_token)}`;
    const eventName = currentOverviewEvent?.name || "האירוע";
    const eventDate = currentOverviewEvent?.event_date ? ` (${currentOverviewEvent.event_date})` : "";
    const quotaLine = guest.max_guests !== null && guest.max_guests !== undefined
        ? `\nההזמנה תקפה לעד ${guest.max_guests} נפשות.`
        : "";
    const subject = `הזמנה לאירוע: ${eventName}`;
    const body = `שלום ${guest.name}!\nהוזמנת לאירוע "${eventName}"${eventDate}.${quotaLine}\nנשמח לאישור הגעה בקישור האישי שלך:\n${url}`;
    return { url, subject, body };
}

function _normalizeWhatsAppPhone(phone) {
    let digits = String(phone || "").replace(/\D+/g, "");
    if (!digits) return "";
    if (digits.startsWith("00")) digits = digits.slice(2);
    if (digits.startsWith("0") && digits.length >= 9 && digits.length <= 10) {
        digits = "972" + digits.slice(1);
    }
    return digits;
}

function shareRsvpWhatsApp(guestId) {
    const g = cachedGuests.find((x) => x.guest_id === guestId);
    if (!g) return;
    const { body } = _buildRsvpInviteMessage(g);
    const phone = _normalizeWhatsAppPhone(g.phone);
    const waUrl = phone
        ? `https://wa.me/${phone}?text=${encodeURIComponent(body)}`
        : `https://wa.me/?text=${encodeURIComponent(body)}`;
    window.open(waUrl, "_blank", "noopener,noreferrer");
}

function shareRsvpEmail(guestId) {
    const g = cachedGuests.find((x) => x.guest_id === guestId);
    if (!g) return;
    const { subject, body } = _buildRsvpInviteMessage(g);
    const params = new URLSearchParams({ view: "cm", fs: "1", su: subject, body });
    if (g.email && g.email.trim()) params.set("to", g.email.trim());
    window.open(`https://mail.google.com/mail/?${params.toString()}`, "_blank", "noopener,noreferrer");
}

function syncPublicRsvpBar() {
    const input = document.getElementById("public-rsvp-max-guests");
    const saveBtn = document.getElementById("public-rsvp-save-btn");
    if (!currentOverviewEvent) return;
    if (input) {
        input.value = currentOverviewEvent.public_rsvp_max_guests !== null && currentOverviewEvent.public_rsvp_max_guests !== undefined
            ? currentOverviewEvent.public_rsvp_max_guests
            : "";
        input.disabled = isReadOnlyViewer();
    }
    if (saveBtn) {
        saveBtn.classList.toggle("hidden", isReadOnlyViewer());
    }
}

function _getOpenJoinUrl() {
    if (!currentOverviewEvent || !currentOverviewEvent.public_rsvp_token) return "";
    return `${window.location.origin}/?join=${encodeURIComponent(currentOverviewEvent.public_rsvp_token)}`;
}

function _buildOpenJoinInviteMessage() {
    const url = _getOpenJoinUrl();
    const eventName = currentOverviewEvent?.name || "האירוע";
    const eventDate = currentOverviewEvent?.event_date ? ` (${currentOverviewEvent.event_date})` : "";
    const maxG = currentOverviewEvent?.public_rsvp_max_guests;
    const quotaLine = maxG !== null && maxG !== undefined
        ? `\nניתן לרשום עד ${maxG} נפשות בהרשמה זו.`
        : "";
    const subject = `הזמנה להרשמה לאירוע: ${eventName}`;
    const body = `שלום!\nהוזמנתם לאירוע "${eventName}"${eventDate}.${quotaLine}\nלהרשמה ואישור הגעה לחצו על הקישור:\n${url}`;
    return { url, subject, body };
}

async function savePublicRsvpSettings() {
    if (!currentOverviewEvent) return;
    hideAlert();
    const raw = (document.getElementById("public-rsvp-max-guests")?.value || "").trim();
    const maxVal = raw === "" ? null : parseInt(raw, 10);
    const { data } = await apiRequest("/api/events/public-rsvp", "POST", {
        event_id: currentOverviewEvent.event_id,
        public_rsvp_max_guests: maxVal,
    });
    if (!data.ok) {
        showAlert(data.error || "שגיאה בשמירת הגדרות קישור ההרשמה.", "error");
        return;
    }
    currentOverviewEvent = data.event;
    syncPublicRsvpBar();
    showAlert(data.message || "הגדרות קישור ההרשמה עודכנו.", "success");
}

function copyOpenJoinLink() {
    const url = _getOpenJoinUrl();
    if (!url) {
        showAlert("קישור ההרשמה אינו זמין כרגע.", "error");
        return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).catch(() => { });
    }
    showAlert(`קישור ההרשמה הכללי הועתק: ${url}`, "success");
}

function shareOpenJoinWhatsApp() {
    const { url, body } = _buildOpenJoinInviteMessage();
    if (!url) return;
    window.open(`https://wa.me/?text=${encodeURIComponent(body)}`, "_blank", "noopener,noreferrer");
}

function shareOpenJoinEmail() {
    const { url, subject, body } = _buildOpenJoinInviteMessage();
    if (!url) return;
    const params = new URLSearchParams({ view: "cm", fs: "1", su: subject, body });
    window.open(`https://mail.google.com/mail/?${params.toString()}`, "_blank", "noopener,noreferrer");
}

let currentPublicJoinMaxGuests = null;

function updatePublicJoinQuotaHint() {
    const liveEl = document.getElementById("join-quota-live");
    if (!liveEl) return;
    const att = Math.max(0, parseInt(document.getElementById("join-attending-count")?.value || "0", 10) || 0);
    const may = Math.max(0, parseInt(document.getElementById("join-maybe-count")?.value || "0", 10) || 0);
    const dec = Math.max(0, parseInt(document.getElementById("join-declined-count")?.value || "0", 10) || 0);
    const total = att + may + dec;
    if (currentPublicJoinMaxGuests === null) {
        liveEl.textContent = `סה״כ נפשות שהוזנו: ${total} (ללא הגבלת מקסימום).`;
        liveEl.style.color = "";
    } else if (total > currentPublicJoinMaxGuests) {
        liveEl.textContent = `חריגה מהמכסה: ${total} מתוך מקסימום ${currentPublicJoinMaxGuests} נפשות.`;
        liveEl.style.color = "#b91c1c";
    } else {
        const remaining = currentPublicJoinMaxGuests - total;
        liveEl.textContent = `סה״כ ${total} מתוך ${currentPublicJoinMaxGuests} נפשות (נותרו ${remaining}).`;
        liveEl.style.color = "";
    }
}

async function openPublicJoinPortal(token) {
    setNavbarVisible(false);
    showOnlyView("public-join-view");
    hideAlert();
    const form = document.getElementById("public-join-form");
    const successBox = document.getElementById("join-success-box");
    if (form) form.classList.remove("hidden");
    if (successBox) successBox.classList.add("hidden");

    const { data } = await apiRequest(`/api/rsvp/open?token=${encodeURIComponent(token)}`, "GET");
    if (!data.ok) {
        document.getElementById("join-event-info").textContent = data.error || "קישור ההרשמה אינו תקף.";
        if (form) form.classList.add("hidden");
        return;
    }
    const ev = data.event;
    document.getElementById("join-token-input").value = token;
    document.getElementById("join-event-info").textContent = `אירוע: ${ev.name} (${ev.event_date})`;
    currentPublicJoinMaxGuests = ev.public_rsvp_max_guests !== null && ev.public_rsvp_max_guests !== undefined
        ? Number(ev.public_rsvp_max_guests)
        : null;
    const badgeEl = document.getElementById("join-quota-badge");
    if (badgeEl) {
        badgeEl.textContent = currentPublicJoinMaxGuests !== null
            ? `ניתן לרשום עד ${currentPublicJoinMaxGuests} נפשות (כולל אותך).`
            : "ניתן לרשום כל כמות משתתפים (ללא הגבלה).";
    }
    ["join-attending-count", "join-maybe-count", "join-declined-count"].forEach((id) => {
        const el = document.getElementById(id);
        if (!el) return;
        if (currentPublicJoinMaxGuests !== null) el.setAttribute("max", String(currentPublicJoinMaxGuests));
        else el.removeAttribute("max");
    });
    document.getElementById("join-attending-count").value = 1;
    document.getElementById("join-maybe-count").value = 0;
    document.getElementById("join-declined-count").value = 0;
    updatePublicJoinQuotaHint();
}

async function handleSubmitPublicJoin(event) {
    event.preventDefault();
    hideAlert();
    const payload = {
        token: document.getElementById("join-token-input").value,
        name: document.getElementById("join-guest-name").value,
        phone: document.getElementById("join-guest-phone").value,
        email: document.getElementById("join-guest-email").value,
        attending_count: parseInt(document.getElementById("join-attending-count").value || "0", 10),
        maybe_count: parseInt(document.getElementById("join-maybe-count").value || "0", 10),
        declined_count: parseInt(document.getElementById("join-declined-count").value || "0", 10),
        dietary_notes: document.getElementById("join-dietary").value,
    };
    const { data } = await apiRequest("/api/rsvp/open", "POST", payload);
    if (!data.ok) {
        showAlert(data.error || "שגיאה בהרשמה לאירוע.", "error");
        return;
    }
    showAlert(data.message || "נרשמת לאירוע בהצלחה!", "success");
    const form = document.getElementById("public-join-form");
    const successBox = document.getElementById("join-success-box");
    const successText = document.getElementById("join-success-text");
    const personalLink = document.getElementById("join-personal-link");
    if (form) form.classList.add("hidden");
    if (successBox) successBox.classList.remove("hidden");
    if (successText && data.guest) {
        successText.textContent = `תודה ${data.guest.name}! הרשמתך נקלטה (✅ ${data.guest.attending_count} · ❓ ${data.guest.maybe_count} · ❌ ${data.guest.declined_count}).`;
    }
    if (personalLink && data.guest && data.guest.rsvp_token) {
        personalLink.href = `/?rsvp=${encodeURIComponent(data.guest.rsvp_token)}`;
    }
}

function updateRsvpQuotaHint() {
    const liveEl = document.getElementById("rsvp-quota-live");
    if (!liveEl) return;
    const att = Math.max(0, parseInt(document.getElementById("rsvp-attending-count").value || "0", 10) || 0);
    const may = Math.max(0, parseInt(document.getElementById("rsvp-maybe-count").value || "0", 10) || 0);
    const dec = Math.max(0, parseInt(document.getElementById("rsvp-declined-count").value || "0", 10) || 0);
    const total = att + may + dec;
    if (currentPublicRsvpMaxGuests === null) {
        liveEl.textContent = `סה״כ נפשות שהוגדרו: ${total} (ללא הגבלת מקסימום — אין חובה למלא את כל השדות).`;
        liveEl.style.color = "";
    } else if (total > currentPublicRsvpMaxGuests) {
        liveEl.textContent = `⚠️ חריגה מהמכסה: הוזנו ${total} נפשות מתוך מקסימום ${currentPublicRsvpMaxGuests}.`;
        liveEl.style.color = "#b91c1c";
    } else {
        const remaining = currentPublicRsvpMaxGuests - total;
        liveEl.textContent = `סה״כ הוגדרו: ${total} מתוך ${currentPublicRsvpMaxGuests} (נותרו ${remaining} ללא תשובה — אין חובה למלא את כולם).`;
        liveEl.style.color = "";
    }
}

async function openPublicRsvpPortal(token) {
    setNavbarVisible(false);
    showOnlyView("rsvp-view");
    const { data } = await apiRequest(`/api/rsvp?token=${encodeURIComponent(token)}`, "GET");
    if (!data.ok || !data.guest) {
        document.getElementById("rsvp-event-info").textContent = data.error || "קישור ההזמנה אינו תקין.";
        document.getElementById("rsvp-public-form").classList.add("hidden");
        return;
    }
    const ev = data.event || {};
    const g = data.guest;
    currentPublicRsvpMaxGuests = g.max_guests !== null && g.max_guests !== undefined ? Number(g.max_guests) : null;
    document.getElementById("rsvp-event-info").textContent = ev.name
        ? `הוזמנת לאירוע "${ev.name}" בתאריך ${ev.event_date || ""}.`
        : "אנא עדכן/י את אישור ההגעה שלך לאירוע.";
    document.getElementById("rsvp-guest-name").textContent = g.name;
    document.getElementById("rsvp-token-input").value = token;

    const badgeEl = document.getElementById("rsvp-quota-badge");
    if (badgeEl) {
        badgeEl.textContent = currentPublicRsvpMaxGuests !== null
            ? `מכסת נפשות להזמנה זו: עד ${currentPublicRsvpMaxGuests} נפשות.`
            : "מכסת נפשות להזמנה זו: ללא הגבלה.";
    }

    const attEl = document.getElementById("rsvp-attending-count");
    const mayEl = document.getElementById("rsvp-maybe-count");
    const decEl = document.getElementById("rsvp-declined-count");
    attEl.value = g.attending_count ?? 0;
    mayEl.value = g.maybe_count ?? 0;
    decEl.value = g.declined_count ?? 0;
    if (currentPublicRsvpMaxGuests !== null) {
        attEl.max = String(currentPublicRsvpMaxGuests);
        mayEl.max = String(currentPublicRsvpMaxGuests);
        decEl.max = String(currentPublicRsvpMaxGuests);
    } else {
        attEl.removeAttribute("max");
        mayEl.removeAttribute("max");
        decEl.removeAttribute("max");
    }
    document.getElementById("rsvp-public-dietary").value = g.dietary_notes || "";
    updateRsvpQuotaHint();
    document.getElementById("rsvp-public-form").classList.remove("hidden");
}

async function handleSubmitPublicRsvp(event) {
    event.preventDefault();
    hideAlert();
    const payload = {
        token: document.getElementById("rsvp-token-input").value,
        attending_count: parseInt(document.getElementById("rsvp-attending-count").value || "0", 10),
        maybe_count: parseInt(document.getElementById("rsvp-maybe-count").value || "0", 10),
        declined_count: parseInt(document.getElementById("rsvp-declined-count").value || "0", 10),
        dietary_notes: document.getElementById("rsvp-public-dietary").value,
    };
    const { data } = await apiRequest("/api/rsvp/respond", "POST", payload);
    showAlert(data.ok ? data.message : data.error, data.ok ? "success" : "error");
    if (data.ok) {
        updateRsvpQuotaHint();
    }
}

/* ==========================================================
   EVENT TASK MANAGEMENT (MODULE 7 - EPIC #11)
   ========================================================== */

const TASK_STATUS_LABELS = { todo: "לביצוע", in_progress: "בתהליך", done: "הושלם" };
const TASK_PRIORITY_LABELS = { low: "נמוכה", medium: "בינונית", high: "גבוהה" };
let cachedTasks = [];

async function loadTasks() {
    if (!currentOverviewEvent) return;
    const container = document.getElementById("tasks-list");
    if (!container) return;
    if (!container.children.length) renderListSkeleton(container, 3);
    const status = document.getElementById("task-filter").value;
    let url = `/api/tasks?event_id=${encodeURIComponent(currentOverviewEvent.event_id)}`;
    if (status) url += `&status=${encodeURIComponent(status)}`;

    const { data } = await apiRequest(url, "GET");
    if (!data.ok) {
        container.innerHTML = `<p class="muted-text">${escapeHtml(data.error)}</p>`;
        return;
    }
    cachedTasks = data.tasks || [];
    const s = data.summary;
    document.getElementById("ts-total").textContent = s.total_tasks;
    document.getElementById("ts-todo").textContent = s.todo + s.in_progress;
    document.getElementById("ts-todo").textContent = s.todo;
    const inProgEl = document.getElementById("ts-in-progress");
    if (inProgEl) inProgEl.textContent = s.in_progress;
    document.getElementById("ts-done").textContent = s.done;
    document.getElementById("ts-pct").textContent = `${s.completion_pct}%`;

    if (cachedTasks.length === 0) {
        container.innerHTML = `
            <div class="empty-state empty-state-rich">
                <div class="empty-state-icon">${UI_ICONS.checklist}</div>
                <p>אין עדיין משימות להצגה.</p>
                ${!status && !isReadOnlyViewer() ? `<button type="button" class="btn btn-primary btn-sm" onclick="openTaskForm()">+ הוסף משימה ראשונה</button>` : ""}
            </div>`;
        return;
    }
    container.innerHTML = cachedTasks.map((t) => `
        <div class="vendor-row">
            <div class="vendor-main">
                <span class="role-pill">${escapeHtml(TASK_PRIORITY_LABELS[t.priority] || t.priority)}</span>
                <strong>${escapeHtml(t.title)}</strong>
                ${t.due_date ? `<span class="muted-text">יעד: ${escapeHtml(t.due_date)}</span>` : ""}
                ${t.notes ? `<span class="muted-text vendor-notes">${escapeHtml(t.notes)}</span>` : ""}
            </div>
            <div class="vendor-money">
                <select class="status-select" onchange="updateTaskStatus('${t.task_id}', this.value)" aria-label="סטטוס משימה" ${isReadOnlyViewer() ? "disabled" : ""}>
                    ${Object.entries(TASK_STATUS_LABELS).map(([k, label]) => `<option value="${k}" ${k === t.status ? "selected" : ""}>${label}</option>`).join("")}
                </select>
            </div>
            ${isReadOnlyViewer() ? "" : `
            <div class="vendor-actions">
                <button type="button" class="btn btn-outline btn-sm" onclick="openTaskForm('${t.task_id}')">ערוך</button>
                <button type="button" class="btn btn-danger btn-sm" onclick="deleteTask('${t.task_id}')">מחק</button>
            </div>`}
        </div>`).join("");
}

function openTaskForm(taskId = "") {
    const form = document.getElementById("task-form");
    if (!form) return;
    const t = cachedTasks.find((x) => x.task_id === taskId);
    document.getElementById("task-id").value = t ? t.task_id : "";
    document.getElementById("task-title").value = t ? t.title : "";
    document.getElementById("task-due-date").value = t ? t.due_date : "";
    document.getElementById("task-priority").value = t ? t.priority : "medium";
    document.getElementById("task-status").value = t ? t.status : "todo";
    document.getElementById("task-notes").value = t ? t.notes : "";
    document.getElementById("task-save-btn").textContent = t ? "עדכן משימה" : "שמור משימה";
    form.classList.remove("hidden");
    document.getElementById("task-title").focus();
}

function closeTaskForm() {
    const form = document.getElementById("task-form");
    if (!form) return;
    form.classList.add("hidden");
    form.reset();
    document.getElementById("task-id").value = "";
}

async function handleSaveTask(event) {
    event.preventDefault();
    hideAlert();
    const taskId = document.getElementById("task-id").value;
    const payload = {
        title: document.getElementById("task-title").value,
        due_date: document.getElementById("task-due-date").value,
        priority: document.getElementById("task-priority").value,
        status: document.getElementById("task-status").value,
        notes: document.getElementById("task-notes").value,
    };
    let endpoint = "/api/tasks/create";
    if (taskId) {
        endpoint = "/api/tasks/update";
        payload.task_id = taskId;
    } else {
        payload.event_id = currentOverviewEvent.event_id;
    }
    const { data } = await apiRequest(endpoint, "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    closeTaskForm();
    await loadTasks();
}

async function updateTaskStatus(taskId, status) {
    const { data } = await apiRequest("/api/tasks/update", "POST", { task_id: taskId, status });
    if (!data.ok) showAlert(data.error, "error");
    await loadTasks();
}

async function deleteTask(taskId) {
    const t = cachedTasks.find((x) => x.task_id === taskId);
    const ok = await openConfirmModal({
        title: "מחיקת משימה",
        message: `אתה בטוח שאתה רוצה למחוק את המשימה "${t ? t.title : ""}"?`,
        confirmText: "מחק",
        isDanger: true,
    });
    if (!ok) return;
    const { data } = await apiRequest("/api/tasks/delete", "POST", { task_id: taskId });
    showAlert(data.ok ? data.message : data.error, data.ok ? "success" : "error");
    await loadTasks();
}

function renderAiMessages(messages, options = {}) {
    const { thinking = false, preserveScroll = true } = options;
    cachedAiMessages = Array.isArray(messages) ? messages : [];
    const box = document.getElementById("ai-chat-messages");
    if (!box) return;
    const prevScrollTop = box.scrollTop;

    if (cachedAiMessages.length === 0 && !thinking) {
        box.innerHTML = `<div class="empty-state">עדיין אין הודעות בצ'אט. לחץ על אחד מכפתורי ההמלצות המהירות למעלה או כתוב שאלה על האירוע.</div>`;
        return;
    }

    const msgsHtml = cachedAiMessages.map((m) => {
        const isUser = m.role === "user";
        const sourceBadge = isUser
            ? "אתה"
            : (m.source === "gemini"
                ? "Evento AI · Gemini"
                : (m.source === "guardrail" ? "Evento AI · Guardrail" : "Evento AI · Context Engine"));
        return `
        <div class="ai-msg ${isUser ? "ai-msg-user" : "ai-msg-assistant"}">
            <div class="ai-msg-meta">${escapeHtml(sourceBadge)}</div>
            <div class="ai-msg-body">${escapeHtml(m.content)}</div>
        </div>`;
    }).join("");

    const thinkingHtml = thinking ? `
        <div class="ai-msg ai-msg-assistant ai-msg-thinking" aria-live="polite">
            <div class="ai-msg-meta">Evento AI</div>
            <div class="ai-msg-body ai-thinking-indicator">
                <span>חושב</span><span class="ai-dots" aria-hidden="true"><span>.</span><span>.</span><span>.</span></span>
            </div>
        </div>` : "";

    box.innerHTML = msgsHtml + thinkingHtml;
    if (preserveScroll) {
        box.scrollTop = prevScrollTop;
    } else {
        box.scrollTop = box.scrollHeight;
    }
    updateAiScrollBottomBtn();
}

function scrollAiChatToBottom(smooth = true) {
    const box = document.getElementById("ai-chat-messages");
    if (!box) return;
    if (smooth && typeof box.scrollTo === "function") {
        box.scrollTo({ top: box.scrollHeight, behavior: "smooth" });
    } else {
        box.scrollTop = box.scrollHeight;
    }
    updateAiScrollBottomBtn();
}

function updateAiScrollBottomBtn() {
    const box = document.getElementById("ai-chat-messages");
    const btn = document.getElementById("ai-scroll-bottom-btn");
    if (!box || !btn) return;
    const distanceFromBottom = box.scrollHeight - box.scrollTop - box.clientHeight;
    btn.classList.toggle("hidden", distanceFromBottom <= 36);
}

async function loadAiHistory() {
    if (!currentOverviewEvent) return;
    const { data } = await apiRequest(
        `/api/ai/history?event_id=${encodeURIComponent(currentOverviewEvent.event_id)}`,
        "GET"
    );
    if (!data.ok) {
        cachedAiMessages = [];
        const box = document.getElementById("ai-chat-messages");
        if (box) box.innerHTML = `<p class="muted-text">${escapeHtml(data.error)}</p>`;
        updateAiScrollBottomBtn();
        return;
    }
    renderAiMessages(data.messages, { preserveScroll: true });
    renderAiMessages(data.messages, { preserveScroll: false });
}

async function handleSendAiMessage(event) {
    event.preventDefault();
    if (!currentOverviewEvent) return;
    const input = document.getElementById("ai-chat-input");
    const btn = document.getElementById("ai-send-btn");
    const message = input.value.trim();
    if (!message) return;

    const previousMessages = [...cachedAiMessages];
    input.value = "";
    btn.disabled = true;

    // Immediately show the user's prompt in the chat + thinking indicator
    renderAiMessages([...previousMessages, { role: "user", content: message }], {
        thinking: true,
        preserveScroll: true,
    });

    try {
        const { data } = await apiRequest("/api/ai/chat", "POST", {
            event_id: currentOverviewEvent.event_id,
            message,
        });
        if (!data.ok) {
            renderAiMessages(previousMessages, { preserveScroll: true });
            input.value = message;
            showAlert(data.error, "error");
            return;
        }
        renderAiMessages([...previousMessages, data.user_message, data.assistant_message], {
            preserveScroll: true,
        });
    } finally {
        btn.disabled = false;
    }
}

async function requestAiRecommendations(focus = "all") {
    if (!currentOverviewEvent) return;
    hideAlert();
    const previousMessages = [...cachedAiMessages];
    renderAiMessages(previousMessages, { thinking: true, preserveScroll: true });
    const { data } = await apiRequest("/api/ai/recommendations", "POST", {
        event_id: currentOverviewEvent.event_id,
        focus,
    });
    if (!data.ok) {
        renderAiMessages(previousMessages, { preserveScroll: true });
        showAlert(data.error, "error");
        return;
    }
    renderAiMessages([...previousMessages, data.assistant_message], { preserveScroll: true });
}

async function handleClearAiHistory() {
    if (!currentOverviewEvent) return;
    const ok = await openConfirmModal({
        title: "ניקוי היסטוריית צ'אט",
        message: "אתה בטוח שאתה רוצה לנקות את היסטוריית הצ'אט של עוזר ה-AI עבור אירוע זה?",
        confirmText: "נקה היסטוריה",
        isDanger: true,
    });
    if (!ok) return;
    const { data } = await apiRequest("/api/ai/clear", "POST", {
        event_id: currentOverviewEvent.event_id,
    });
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    renderAiMessages([]);
}

async function handleSaveEvent(event) {
    event.preventDefault();
    hideAlert();

    const editId = document.getElementById("edit-event-id").value.trim();
    const payload = {
        organizer_id: getActiveOrganizerEmail(),
        name: document.getElementById("event-name").value,
        event_type: document.getElementById("event-type").value,
        event_date: document.getElementById("event-date").value,
        expected_attendees: parseInt(document.getElementById("event-attendees").value, 10),
    };

    let endpoint = "/api/events/create";
    if (editId) {
        const confirmed = await openConfirmModal({
            title: "אישור עדכון אירוע",
            message: "אתה בטוח שאתה רוצה לעדכן את פרטי האירוע?",
            confirmText: "כן, עדכן",
            isDanger: false,
        });
        if (!confirmed) return;
        endpoint = "/api/events/update";
        payload.event_id = editId;
    }

    const { data } = await apiRequest(endpoint, "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    const wasModal = Boolean(document.getElementById("event-form-view")?.classList.contains("is-modal-overlay"));
    if (wasModal) {
        closeEventFormModal();
        showAlert(data.message, "success");
        await openOverview(editId, currentEventTab);
        return;
    }
    showAlert(data.message, "success");
    showEventsDashboard();
}

async function deleteEventById(eventId) {
    hideAlert();
    const ev = cachedOrganizerEvents.find((x) => x.event_id === eventId)
        || (currentOverviewEvent && currentOverviewEvent.event_id === eventId ? currentOverviewEvent : null);
    const evLabel = ev && ev.name ? ` "${ev.name}"` : "";
    const confirmed = await openConfirmModal({
        title: "אישור מחיקת אירוע",
        message: `אתה בטוח שאתה רוצה למחוק את האירוע${evLabel}?`,
        confirmText: "כן, מחק",
        isDanger: true,
    });
    if (!confirmed) return;

    const { data } = await apiRequest("/api/events/delete", "POST", {
        event_id: eventId,
        organizer_id: getActiveOrganizerEmail(),
    });
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    showEventsDashboard();
}

async function deleteFromOverview() {
    if (!currentOverviewEvent) return;
    await deleteEventById(currentOverviewEvent.event_id);
}

/* ==========================================================
   EVENT COLLABORATION HANDLERS (MODULE 3 - EPIC 10, ארגון משותף)
   ========================================================== */

function openCollabForEventId(eventId) {
    hideAlert();
    openOverview(eventId, "collab");
}

async function handleAddCollaborator(event) {
    event.preventDefault();
    hideAlert();

    const eventId = currentOverviewEvent ? currentOverviewEvent.event_id : (document.getElementById("collab-event-id")?.value || "").trim();
    const payload = {
        event_id: eventId,
        owner_organizer_id: getActiveOrganizerEmail(),
        collaborator_email: document.getElementById("collab-target-email").value.trim(),
        role: document.getElementById("collab-role").value,
    };

    const { data } = await apiRequest("/api/collaboration/add", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    document.getElementById("collab-target-email").value = "";
    showAlert(data.message, "success");
    await refreshCollaborators();
}

async function removeCollaborator(collaboratorEmail) {
    hideAlert();
    const eventId = currentOverviewEvent ? currentOverviewEvent.event_id : (document.getElementById("collab-event-id")?.value || "").trim();
    const payload = {
        event_id: eventId,
        owner_organizer_id: getActiveOrganizerEmail(),
        collaborator_email: collaboratorEmail,
    };

    const { data } = await apiRequest("/api/collaboration/remove", "POST", payload);
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    showAlert(data.message, "success");
    await refreshCollaborators();
}

async function refreshCollaborators() {
    const eventId = currentOverviewEvent ? currentOverviewEvent.event_id : (document.getElementById("collab-event-id")?.value || "").trim();
    const container = document.getElementById("collaborators-list");
    if (!container) return;
    if (!eventId) {
        container.innerHTML = `<p class="muted-text">לא נבחר אירוע.</p>`;
        return;
    }

    const eventDisplayName = currentOverviewEvent ? `"${escapeHtml(currentOverviewEvent.name)}"` : "האירוע";
    const canManage = currentOverviewAccessLevel === "owner";

    const { data } = await apiRequest(
        `/api/collaboration/list?event_id=${encodeURIComponent(eventId)}`,
        "GET"
    );

    if (!data.ok || !data.collaborators || data.collaborators.length === 0) {
        container.innerHTML = `<p class="muted-text">עדיין לא צורפו מארגנים שותפים עבור ${eventDisplayName}.</p>`;
        return;
    }

    container.innerHTML = data.collaborators
        .map(
            (c) => {
                const safeEmail = escapeHtml(c.collaborator_email);
                return `
            <div class="collab-row">
                <div>
                    <strong>${safeEmail}</strong>
                    <span class="role-pill">${c.role === "co_organizer" ? "מארגן שותף" : "צופה"}</span>
                </div>
                ${canManage ? `<button type="button" class="btn btn-danger btn-sm" data-email="${safeEmail}" onclick="removeCollaborator(this.dataset.email)">הסר שותף</button>` : ""}
            </div>
        `;
            }
        )
        .join("");
}

/* ==========================================================
   DEV EMAIL OUTBOX & SESSION RESTORE
   ========================================================== */

async function refreshDevEmails() {
    try {
        const res = await fetch("/api/auth/dev-emails");
        const data = await res.json();
        const container = document.getElementById("dev-emails-list");
        if (!data.emails || data.emails.length === 0) {
            container.innerHTML = '<p class="muted-text small">עדיין לא נשלחו הודעות מייל בסשן זה.</p>';
            return;
        }
        container.innerHTML = data.emails
            .map(
                (m) =>
                    `<div class="dev-email-item"><strong>אל:</strong> ${escapeHtml(m.to)}\n<strong>נושא:</strong> ${escapeHtml(m.subject)}\n${escapeHtml(m.body)}</div>`
            )
            .join("");
    } catch (e) {
        // Ignore fetch errors
    }
}

async function restoreSessionOnLoad() {
    const params = new URLSearchParams(window.location.search);
    const joinToken = params.get("join");
    if (joinToken) {
        await openPublicJoinPortal(joinToken);
        return;
    }
    const rsvpToken = params.get("rsvp");
    if (rsvpToken) {
        await openPublicRsvpPortal(rsvpToken);
        return;
    }
    await refreshDevEmails();
    if (!sessionToken) { showAuthView(); return; }
    const { data } = await apiRequest("/api/auth/me", "GET");
    if (data.ok && data.user) {
        enterLoggedInWorkspace(data.user);
    } else {
        sessionToken = "";
        localStorage.removeItem("evento_session_token");
        showAuthView();
    }
}

window.addEventListener("DOMContentLoaded", restoreSessionOnLoad);


/* ==========================================================
   EVENTO LIQUID AUTH ENGINE (DUAL SVG CLIP-PATH)
   ========================================================== */
function toggleAuthMailbox() {
    const panel = document.getElementById("dev-mailbox-panel");
    if (panel) {
        panel.classList.toggle("drawer-open");
        if (panel.classList.contains("drawer-open")) {
            refreshDevEmails();
        }
    }
}

(function initLiquidAuth() {
    const pathBlue = document.getElementById("path-blue");
    const pathWhite = document.getElementById("path-white");
    if (!pathBlue || !pathWhite) return;

    let W = window.innerWidth;
    let H = window.innerHeight;
    window.addEventListener("resize", () => {
        W = window.innerWidth;
        H = window.innerHeight;
    });

    const REST_LEFT = 0.50;
    const REST_RIGHT = 0.50;
    const EDGE_OVERSHOOT = 0.14;

    let isRegisterMode = false;
    let left = REST_LEFT;
    let right = 1.0 + EDGE_OVERSHOOT;
    let vL = 0;
    let vR = 0;
    let time = 0;
    let trans = null;

    window.setLiquidAuthMode = function (toRegister) {
        if (toRegister === isRegisterMode) return;
        isRegisterMode = toRegister;
        trans = { dir: toRegister ? -1 : 1, elapsed: 0 };
    };

    function stepSpring(val, vel, target, k, damp, dt) {
        vel += (target - val) * k * dt;
        vel *= Math.pow(damp, dt * 60);
        val += vel * dt;
        return [val, vel];
    }

    function buildWavePath() {
        const steps = 36;
        const xL0 = left * W;
        const xR0 = right * W;
        const speedL = Math.abs(vL);
        const speedR = Math.abs(vR);
        const idleAmp = 11;
        const ampL = (left > 0.0 ? idleAmp : 0) + Math.min(speedL * 60, 120);
        const ampR = (right < 1.0 ? idleAmp : 0) + Math.min(speedR * 60, 120);

        let d = "";
        for (let i = 0; i <= steps; i++) {
            const t = i / steps;
            const y = t * H;
            const bell = Math.sin(t * Math.PI);
            const wave = Math.sin(t * Math.PI * 2.0 - time * 1.9) * 0.68
                + Math.cos(t * Math.PI * 3.4 + time * 1.3) * 0.32;
            const bulge = (trans && trans.dir === 1 && trans.elapsed < 0.7)
                ? Math.sin((trans.elapsed / 0.7) * Math.PI) * bell * 56 : 0;
            const x = xR0 + wave * ampR + bulge;
            d += (i === 0 ? `M ${x.toFixed(1)} ${y.toFixed(1)}` : ` L ${x.toFixed(1)} ${y.toFixed(1)}`);
        }
        for (let i = steps; i >= 0; i--) {
            const t = i / steps;
            const y = t * H;
            const bell = Math.sin(t * Math.PI);
            const wave = Math.sin(t * Math.PI * 2.1 + time * 1.8) * 0.68
                + Math.cos(t * Math.PI * 3.2 - time * 1.4) * 0.32;
            const bulge = (trans && trans.dir === -1 && trans.elapsed < 0.7)
                ? Math.sin((trans.elapsed / 0.7) * Math.PI) * bell * 56 : 0;
            const x = xL0 + wave * ampL - bulge;
            d += ` L ${x.toFixed(1)} ${y.toFixed(1)}`;
        }
        return d + " Z";
    }

    let lastTs = performance.now();
    let rafId = null;
    const authEl = document.getElementById("auth-view");

    function tick(now) {
        if (!authEl || authEl.classList.contains("hidden")) {
            rafId = null;
            return;
        }
        const dt = Math.min((now - lastTs) / 1000, 0.04);
        lastTs = now;
        time += dt;

        let targetL = isRegisterMode ? -EDGE_OVERSHOOT : REST_LEFT;
        let targetR = isRegisterMode ? REST_RIGHT : 1.0 + EDGE_OVERSHOOT;
        let kL = 26, dL = 0.81, kR = 26, dR = 0.81;

        if (trans) {
            trans.elapsed += dt;
            const e = trans.elapsed;
            const TAIL_DELAY = 0.27;
            if (trans.dir === -1) {
                targetL = -EDGE_OVERSHOOT;
                kL = 46; dL = 0.80;
                if (e < TAIL_DELAY) { targetR = 1.0 + EDGE_OVERSHOOT; kR = 2.5; dR = 0.88; }
                else { targetR = REST_RIGHT; kR = 44; dR = 0.79; }
            } else {
                targetR = 1.0 + EDGE_OVERSHOOT;
                kR = 46; dR = 0.80;
                if (e < TAIL_DELAY) { targetL = -EDGE_OVERSHOOT; kL = 2.5; dL = 0.88; }
                else { targetL = REST_LEFT; kL = 44; dL = 0.79; }
            }
            if (e > 2.4) trans = null;
        }

        [left, vL] = stepSpring(left, vL, targetL, kL, dL, dt);
        [right, vR] = stepSpring(right, vR, targetR, kR, dR, dt);

        if (W > 860) {
            const waveD = buildWavePath();
            pathBlue.setAttribute("d", waveD);
            pathWhite.setAttribute("d", `M -600 -600 H ${W + 600} V ${H + 600} H -600 Z ` + waveD);
        }

        rafId = requestAnimationFrame(tick);
    }

    window.setLiquidAuthRunning = function (running) {
        if (running) {
            if (!rafId) {
                lastTs = performance.now();
                rafId = requestAnimationFrame(tick);
            }
        } else if (rafId) {
            cancelAnimationFrame(rafId);
            rafId = null;
        }
    };

    if (authEl && !authEl.classList.contains("hidden")) {
        rafId = requestAnimationFrame(tick);
    }

    // Self-drawing monochrome SVG borders for frameless inputs
    const syncers = [];
    document.querySelectorAll(".draw-field").forEach((wrap) => {
        const input = wrap.querySelector("input");
        const field = wrap.closest(".liquid-field");
        if (!input) return;

        const svgNS = "http://www.w3.org/2000/svg";
        const svg = document.createElementNS(svgNS, "svg");
        svg.setAttribute("class", "draw-border-svg");
        svg.setAttribute("aria-hidden", "true");

        const rect = document.createElementNS(svgNS, "rect");
        rect.setAttribute("class", "draw-rect");
        rect.setAttribute("pathLength", "100");
        svg.appendChild(rect);
        wrap.appendChild(svg);

        function sync() {
            const w = wrap.clientWidth;
            const h = wrap.clientHeight;
            if (!w || !h) return;
            svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
            rect.setAttribute("x", "0.75");
            rect.setAttribute("y", "0.75");
            rect.setAttribute("width", String(Math.max(1, w - 1.5)));
            rect.setAttribute("height", String(Math.max(1, h - 1.5)));
            rect.setAttribute("rx", "9");
            rect.setAttribute("ry", "9");
        }
        syncers.push(sync);
        sync();
        if (window.ResizeObserver) new ResizeObserver(sync).observe(wrap);
        else window.addEventListener("resize", sync);

        function update() {
            const hasVal = input.value.trim().length > 0;
            const foc = document.activeElement === input;
            wrap.classList.toggle("has-value", hasVal);
            wrap.classList.toggle("is-focused", foc);
            wrap.classList.toggle("is-active", foc || hasVal);
            if (field) field.classList.toggle("is-active", foc || hasVal);
        }
        input.addEventListener("focus", () => { sync(); update(); });
        input.addEventListener("blur", update);
        input.addEventListener("input", update);
        update();
    });
    window.syncLiquidBorderSizes = () => syncers.forEach((fn) => fn());

    // Eye toggles
    document.querySelectorAll(".liquid-eye-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const input = document.getElementById(btn.dataset.togglePw);
            if (!input) return;
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            btn.style.color = show ? "#fff" : "";
        });
    });

    // Subtle parallax on giant EVENTO text
    const parallaxEls = document.querySelectorAll("#auth-view [data-parallax]");
    document.addEventListener("pointermove", (e) => {
        if (!document.body.classList.contains("auth-active")) return;
        const nx = (e.clientX / window.innerWidth - 0.5) * 2;
        const ny = (e.clientY / window.innerHeight - 0.5) * 2;
        parallaxEls.forEach((el) => {
            const dir = Number(el.dataset.parallax) || 1;
            el.style.transform = `translate(${nx * 18 * dir}px, ${ny * 8 * dir}px)`;
        });
    });
})();


function focusAiAssistant() {
    switchEventTab("ai");
    const el = document.getElementById("ai-assistant-section");
    if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "start" });
        el.classList.remove("section-pulse");
        void el.offsetWidth;
        el.classList.add("section-pulse");
    }
    setTimeout(() => {
        const input = document.getElementById("ai-chat-input");
        if (input) input.focus();
    }, 220);
}


// Close dev mailbox drawer automatically on click-outside or Escape
document.addEventListener("click", (e) => {
    const panel = document.getElementById("dev-mailbox-panel");
    const fab = document.querySelector(".auth-mailbox-fab");
    if (!panel || !panel.classList.contains("drawer-open")) return;
    if (!panel.contains(e.target) && (!fab || !fab.contains(e.target))) {
        panel.classList.remove("drawer-open");
    }
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        const photoModal = document.getElementById("profile-photo-modal");
        if (photoModal && !photoModal.classList.contains("hidden")) {
            closeProfilePhotoModal();
            return;
        }
        const confirmModal = document.getElementById("confirm-modal");
        if (confirmModal && !confirmModal.classList.contains("hidden")) {
            closeConfirmModal(false);
            return;
        }
        const themePicker = document.getElementById("event-theme-picker");
        if (themePicker && !themePicker.classList.contains("hidden")) {
            toggleEventThemePicker(false);
            return;
        }
        const formView = document.getElementById("event-form-view");
        if (formView && formView.classList.contains("is-modal-overlay") && !formView.classList.contains("hidden")) {
            closeEventFormModal();
            return;
        }
        const panel = document.getElementById("dev-mailbox-panel");
        if (panel) panel.classList.remove("drawer-open");
    }
});
