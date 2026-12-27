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
