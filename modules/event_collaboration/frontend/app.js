function showAlert(message, type = "success") {
    const box = document.getElementById("alert-box");
    box.textContent = message;
    box.className = `alert ${type}`;
}

function hideAlert() {
    document.getElementById("alert-box").className = "alert hidden";
}

function getEventId() {
    return document.getElementById("collab-event-id").value.trim();
}

function getOwnerEmail() {
    return document.getElementById("collab-owner-email").value.trim();
}

async function handleAddCollaborator(event) {
    event.preventDefault();
    hideAlert();

    const payload = {
        event_id: getEventId(),
        owner_organizer_id: getOwnerEmail(),
        collaborator_email: document.getElementById("collab-target-email").value.trim(),
        role: document.getElementById("collab-role").value,
    };

    const res = await fetch("/api/collaboration/add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    const data = await res.json();
    await refreshDevEmails();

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
    const res = await fetch("/api/collaboration/remove", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            event_id: getEventId(),
            owner_organizer_id: getOwnerEmail(),
            collaborator_email: collaboratorEmail,
        }),
    });
    const data = await res.json();
    if (!data.ok) {
        showAlert(data.error, "error");
        return;
    }
    showAlert(data.message, "success");
    await refreshCollaborators();
}

async function refreshCollaborators() {
    const eventId = getEventId();
    const container = document.getElementById("collaborators-list");
    if (!eventId) {
        container.innerHTML = "<p class='muted-text'>הזן מזהה אירוע.</p>";
        return;
    }

    const res = await fetch(`/api/collaboration/list?event_id=${encodeURIComponent(eventId)}`);
    const data = await res.json();

    if (!data.ok || !data.collaborators || data.collaborators.length === 0) {
        container.innerHTML = `<p class="muted-text">אין שותפים נוספים באירוע <strong>${eventId}</strong> כרגע.</p>`;
        return;
    }

    container.innerHTML = data.collaborators
        .map(
            (c) => `
            <div class="collab-row">
                <div>
                    <strong>${c.collaborator_email}</strong>
                    <span class="role-pill">${c.role}</span>
                </div>
                <button type="button" class="btn btn-danger" onclick="removeCollaborator('${c.collaborator_email}')">הסר שותף</button>
            </div>
        `
        )
        .join("");
}

async function refreshDevEmails() {
    const res = await fetch("/api/collaboration/dev-emails");
    const data = await res.json();
    const container = document.getElementById("dev-emails-list");
    if (!data.emails || data.emails.length === 0) {
        container.innerHTML = '<p style="color:#94a3b8;font-size:12.5px;">עדיין לא נשלחו הודעות מייל בסשן זה.</p>';
        return;
    }
    container.innerHTML = data.emails
        .map(
            (m) =>
                `<div class="dev-email-item"><strong>אל:</strong> ${m.to}\n<strong>נושא:</strong> ${m.subject}\n${m.body}</div>`
        )
        .join("");
}

window.addEventListener("DOMContentLoaded", () => {
    refreshCollaborators();
    refreshDevEmails();
});

