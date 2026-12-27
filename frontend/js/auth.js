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

