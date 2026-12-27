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

