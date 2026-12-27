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

