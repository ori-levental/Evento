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

