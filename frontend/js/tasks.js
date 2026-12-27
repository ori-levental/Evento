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

