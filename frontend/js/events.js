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

