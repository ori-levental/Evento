let currentOverviewEvent = null;

function getActiveOrganizer() {
    return document.getElementById("active-organizer").value.trim() || "israel.israeli@example.com";
}

function showAlert(message, type = "success") {
    const box = document.getElementById("alert-box");
    box.textContent = message;
    box.className = `alert ${type}`;
}

function hideAlert() {
    document.getElementById("alert-box").className = "alert hidden";
}

function showDashboard() {
    document.getElementById("dashboard-view").classList.remove("hidden");
    document.getElementById("event-form-view").classList.add("hidden");
    document.getElementById("event-overview-view").classList.add("hidden");
    loadEvents();
}

function openCreateForm() {
    hideAlert();
    document.getElementById("form-title").textContent = "יצירת אירוע חדש";
    document.getElementById("edit-event-id").value = "";
    document.getElementById("event-form").reset();

    document.getElementById("dashboard-view").classList.add("hidden");
    document.getElementById("event-overview-view").classList.add("hidden");
    document.getElementById("event-form-view").classList.remove("hidden");
}

function openEditFromOverview() {
    if (!currentOverviewEvent) return;
    hideAlert();
    document.getElementById("form-title").textContent = "עריכת פרטי אירוע";
    document.getElementById("edit-event-id").value = currentOverviewEvent.event_id;
    document.getElementById("event-name").value = currentOverviewEvent.name;
    document.getElementById("event-type").value = currentOverviewEvent.event_type;
    document.getElementById("event-date").value = currentOverviewEvent.event_date;
    document.getElementById("event-attendees").value = currentOverviewEvent.expected_attendees;

    document.getElementById("dashboard-view").classList.add("hidden");
    document.getElementById("event-overview-view").classList.add("hidden");
    document.getElementById("event-form-view").classList.remove("hidden");
}

async function loadEvents() {
    const organizerId = getActiveOrganizer();
    const res = await fetch(`/api/events?organizer_id=${encodeURIComponent(organizerId)}`);
    const data = await res.json();
    const grid = document.getElementById("events-grid");

    if (!data.ok || !data.events || data.events.length === 0) {
        grid.innerHTML = `<div class="empty-state">עדיין אין אירועים עבור המארגן <strong>${organizerId}</strong>.<br>לחץ על "+ יצירת אירוע חדש" כדי להתחיל!</div>`;
        return;
    }

    grid.innerHTML = data.events
        .map(
            (ev) => `
            <div class="event-card">
                <div>
                    <span class="type-badge">${ev.event_type}</span>
                    <h3>${ev.name}</h3>
                    <div class="event-meta">
                        📅 תאריך: <strong>${ev.event_date}</strong><br>
                        👥 משתתפים מתוכננים: <strong>${ev.expected_attendees}</strong>
                    </div>
                </div>
                <div class="card-actions">
                    <button type="button" class="btn btn-secondary" onclick="openOverview('${ev.event_id}')">צפה בפרטים</button>
                    <button type="button" class="btn btn-danger" onclick="deleteEventById('${ev.event_id}')">מחק</button>
                </div>
            </div>
        `
        )
        .join("");
}

async function openOverview(eventId) {
    hideAlert();
    const organizerId = getActiveOrganizer();
    const res = await fetch(
        `/api/events/detail?event_id=${encodeURIComponent(eventId)}&organizer_id=${encodeURIComponent(organizerId)}`
    );
    const data = await res.json();
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    currentOverviewEvent = data.event;
    document.getElementById("overview-badge").textContent = currentOverviewEvent.event_type;
    document.getElementById("overview-name").textContent = currentOverviewEvent.name;
    document.getElementById("overview-date").textContent = currentOverviewEvent.event_date;
    document.getElementById("overview-attendees").textContent = currentOverviewEvent.expected_attendees;
    document.getElementById("overview-organizer").textContent = currentOverviewEvent.organizer_id;
    document.getElementById("overview-id").textContent = currentOverviewEvent.event_id;

    document.getElementById("dashboard-view").classList.add("hidden");
    document.getElementById("event-form-view").classList.add("hidden");
    document.getElementById("event-overview-view").classList.remove("hidden");
}

async function handleSaveEvent(event) {
    event.preventDefault();
    hideAlert();

    const editId = document.getElementById("edit-event-id").value.trim();
    const payload = {
        organizer_id: getActiveOrganizer(),
        name: document.getElementById("event-name").value,
        event_type: document.getElementById("event-type").value,
        event_date: document.getElementById("event-date").value,
        expected_attendees: parseInt(document.getElementById("event-attendees").value, 10),
    };

    let endpoint = "/api/events/create";
    if (editId) {
        endpoint = "/api/events/update";
        payload.event_id = editId;
    }

    const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }

    showAlert(data.message, "success");
    showDashboard();
}

async function deleteEventById(eventId) {
    hideAlert();
    const res = await fetch("/api/events/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            event_id: eventId,
            organizer_id: getActiveOrganizer(),
        }),
    });
    const data = await res.json();
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    showDashboard();
}

async function deleteFromOverview() {
    if (!currentOverviewEvent) return;
    await deleteEventById(currentOverviewEvent.event_id);
}

window.addEventListener("DOMContentLoaded", loadEvents);

