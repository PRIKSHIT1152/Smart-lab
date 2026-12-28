const TOKEN_KEY = "smartlab_super_admin_token";
const token = sessionStorage.getItem(TOKEN_KEY);

if (!token) {
    window.location.replace("/super-admin-login.html");
}

const registerForm = document.getElementById("registerLabForm");
const registerButton = document.getElementById("registerButton");
const registrationMessage = document.getElementById("registrationMessage");

function showMessage(element, message, type = "info") {
    element.textContent = message;
    element.className = `form-message ${type}`;
}

async function apiRequest(url, options = {}) {
    const headers = {
        Accept: "application/json",
        Authorization: `Bearer ${token}`,
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers
    };

    const response = await fetch(url, { ...options, headers });
    const result = await response.json().catch(() => ({}));

    if (response.status === 401 || response.status === 403) {
        sessionStorage.removeItem(TOKEN_KEY);
        window.location.replace("/super-admin-login.html");
        throw new Error("Your Super Admin session has expired.");
    }

    if (!response.ok) {
        let message = result.detail || "Request failed.";

        if (Array.isArray(message)) {
            message = message.map(item => item.msg).join("; ");
        } else if (typeof message === "object") {
            message = JSON.stringify(message);
        }

        throw new Error(String(message));
    }

    return result;
}

async function loadProfile() {
    const user = await apiRequest("/api/auth/me");

    if (user.role !== "super_admin" || user.lab_id !== null) {
        sessionStorage.removeItem(TOKEN_KEY);
        window.location.replace("/super-admin-login.html");
        throw new Error("Super Admin access required.");
    }

    document.getElementById("adminName").textContent = user.full_name;
    document.getElementById("welcomeTitle").textContent =
        `Welcome, ${user.full_name}`;

    document.getElementById("adminInitials").textContent =
        user.full_name.trim().split(/\s+/).slice(0, 2)
            .map(part => part[0].toUpperCase()).join("");
}

async function loadDashboardStats() {
    const stats = await apiRequest("/api/super-admin/dashboard");

    document.getElementById("totalLabs").textContent = stats.total_labs;
    document.getElementById("activeLabs").textContent = stats.active_labs;
    document.getElementById("pendingLabs").textContent = stats.pending_activation;
}

function createCell(value) {
    const cell = document.createElement("td");
    cell.textContent = value ?? "?";
    return cell;
}

function createActionButton(label, action, labId, style = "secondary") {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `lab-action-button ${style}`;
    button.textContent = label;
    button.dataset.labAction = action;
    button.dataset.labId = String(labId);
    return button;
}

function renderLabs(labs) {
    const tbody = document.getElementById("labsTableBody");
    const message = document.getElementById("labsMessage");

    tbody.replaceChildren();

    if (!labs.length) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");
        cell.colSpan = 6;
        cell.textContent = "No laboratories registered yet.";
        row.appendChild(cell);
        tbody.appendChild(row);
        message.textContent = "";
        return;
    }

    labs.forEach(lab => {
        const row = document.createElement("tr");

        row.appendChild(createCell(lab.lab_code));
        row.appendChild(createCell(lab.name));
        row.appendChild(createCell(lab.owner_name));
        row.appendChild(createCell(lab.phone));

        const statusCell = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = lab.is_active
            ? "status-badge active"
            : "status-badge inactive";

        badge.textContent = lab.is_active ? "Active" : "Inactive";
        statusCell.appendChild(badge);
        row.appendChild(statusCell);

        const actionCell = document.createElement("td");
        actionCell.className = "lab-actions";

        actionCell.appendChild(
            createActionButton("Edit", "edit", lab.id)
        );

        actionCell.appendChild(
            createActionButton("Reset Password", "reset", lab.id)
        );

        if (lab.is_active) {
            actionCell.appendChild(
                createActionButton("Deactivate", "deactivate", lab.id, "warning")
            );
        } else {
            actionCell.appendChild(
                createActionButton("Activate / Approve", "activate", lab.id, "success")
            );
        }

        // Protect primary Smart Lab (ID 1) and demo lab (ID 3).
        if (Number(lab.id) !== 1 && Number(lab.id) !== 3) {
            actionCell.appendChild(
                createActionButton("Delete", "delete", lab.id, "danger")
            );
        }

        row.appendChild(actionCell);
        tbody.appendChild(row);
    });

    message.textContent = `${labs.length} laboratories displayed.`;
}

async function loadLabs() {
    const labs = await apiRequest("/api/super-admin/labs?skip=0&limit=100");
    renderLabs(labs);
}

async function refreshDashboard() {
    const button = document.getElementById("refreshLabs");
    button.disabled = true;
    button.textContent = "Loading...";

    try {
        await Promise.all([loadDashboardStats(), loadLabs()]);
    } catch (error) {
        document.getElementById("labsMessage").textContent = error.message;
    } finally {
        button.disabled = false;
        button.textContent = "? Refresh";
    }
}

async function editLab(labId) {
    const lab = await apiRequest(`/api/super-admin/labs/${encodeURIComponent(labId)}`);

    const labName = window.prompt("Laboratory Name:", lab.name ?? "");
    if (labName === null) return;

    const ownerName = window.prompt("Owner Name:", lab.owner_name ?? "");
    if (ownerName === null) return;

    const phone = window.prompt("Mobile Number:", lab.phone ?? "");
    if (phone === null) return;

    const email = window.prompt("Email (leave blank to clear):", lab.email ?? "");
    if (email === null) return;

    const address = window.prompt("Complete Address (leave blank to clear):", lab.address ?? "");
    if (address === null) return;

    await apiRequest(`/api/super-admin/labs/${encodeURIComponent(labId)}`, {
        method: "PUT",
        body: JSON.stringify({
            lab_name: labName,
            owner_name: ownerName,
            phone: phone,
            email: email,
            address: address
        })
    });

    await Promise.all([loadLabs(), loadDashboardStats()]);
    document.getElementById("labsMessage").textContent =
        `Laboratory ID ${labId} updated successfully.`;
}

async function resetAdminPassword(labId) {
    const admins = await apiRequest(
        `/api/super-admin/labs/${encodeURIComponent(labId)}/admins`
    );

    if (!admins.length) {
        throw new Error("No Lab Admin account found for this laboratory.");
    }

    let selectedAdmin = admins[0];

    if (admins.length > 1) {
        const choices = admins.map((admin, index) =>
            `${index + 1}. ${admin.full_name} (${admin.username})`
        ).join("\n");

        const choice = window.prompt(
            `Select Lab Admin by number:\n${choices}`
        );

        if (choice === null) return;

        const index = Number(choice) - 1;

        if (!Number.isInteger(index) || index < 0 || index >= admins.length) {
            throw new Error("Invalid Admin selection.");
        }

        selectedAdmin = admins[index];
    }

    const password = window.prompt(
        `Enter new password for ${selectedAdmin.username} (minimum 12 characters):`
    );

    if (password === null) return;

    if (password.length < 12 || password.length > 128) {
        throw new Error("Password must be 12 to 128 characters.");
    }

    const confirmPassword = window.prompt("Confirm the new password:");
    if (confirmPassword === null) return;

    if (password !== confirmPassword) {
        throw new Error("Passwords do not match.");
    }

    await apiRequest(
        `/api/super-admin/labs/${encodeURIComponent(labId)}/admins/${encodeURIComponent(selectedAdmin.id)}/reset-password`,
        {
            method: "POST",
            body: JSON.stringify({ new_password: password })
        }
    );

    document.getElementById("labsMessage").textContent =
        `Password reset successfully for ${selectedAdmin.username}.`;
}

async function changeLabStatus(labId, action) {
    const activating = action === "activate";

    const confirmed = window.confirm(
        activating
            ? `Activate laboratory ID ${labId}? Its Lab Admin account(s) will also be activated.`
            : `Deactivate laboratory ID ${labId}? Lab users will lose access.`
    );

    if (!confirmed) return;

    const endpoint = activating ? "approve" : "deactivate";

    await apiRequest(
        `/api/super-admin/labs/${encodeURIComponent(labId)}/${endpoint}`,
        { method: "POST" }
    );

    await Promise.all([loadDashboardStats(), loadLabs()]);

    document.getElementById("labsMessage").textContent =
        activating
            ? `Laboratory ID ${labId} activated successfully.`
            : `Laboratory ID ${labId} deactivated successfully.`;
}

async function deleteLab(labId) {
    if (Number(labId) === 1 || Number(labId) === 3) {
        throw new Error("This laboratory is protected from deletion.");
    }

    const confirmed = window.confirm(
        `Delete laboratory ID ${labId} permanently? Only empty laboratories can be deleted. This cannot be undone.`
    );

    if (!confirmed) return;

    await apiRequest(`/api/super-admin/labs/${encodeURIComponent(labId)}`, {
        method: "DELETE"
    });

    await Promise.all([loadDashboardStats(), loadLabs()]);

    document.getElementById("labsMessage").textContent =
        `Laboratory ID ${labId} deleted successfully.`;
}

registerForm.addEventListener("submit", async event => {
    event.preventDefault();
    showMessage(registrationMessage, "");

    if (!registerForm.reportValidity()) return;

    const body = Object.fromEntries(new FormData(registerForm).entries());
    const originalText = registerButton.textContent;

    registerButton.disabled = true;
    registerButton.textContent = "Registering...";

    try {
        const result = await apiRequest("/api/super-admin/labs", {
            method: "POST",
            body: JSON.stringify(body)
        });

        registerForm.reset();

        showMessage(
            registrationMessage,
            `Lab registered successfully. Lab Code: ${result.lab.lab_code}. Admin Username: ${result.admin.username}. Account is pending activation.`,
            "success"
        );

        await Promise.all([loadDashboardStats(), loadLabs()]);
    } catch (error) {
        showMessage(registrationMessage, error.message, "error");
    } finally {
        registerButton.disabled = false;
        registerButton.textContent = originalText;
    }
});

document.getElementById("labsTableBody").addEventListener("click", async event => {
    const button = event.target.closest("button[data-lab-action]");
    if (!button || button.disabled) return;

    const labId = button.dataset.labId;
    const action = button.dataset.labAction;
    const originalText = button.textContent;

    button.disabled = true;
    button.textContent = "Please wait...";

    try {
        if (action === "edit") await editLab(labId);
        if (action === "reset") await resetAdminPassword(labId);
        if (action === "activate" || action === "deactivate") {
            await changeLabStatus(labId, action);
        }
        if (action === "delete") await deleteLab(labId);
    } catch (error) {
        document.getElementById("labsMessage").textContent = error.message;
        button.disabled = false;
        button.textContent = originalText;
    }
});

document.getElementById("refreshLabs").addEventListener("click", refreshDashboard);

document.getElementById("logoutButton").addEventListener("click", () => {
    sessionStorage.removeItem(TOKEN_KEY);
    window.location.replace("/super-admin-login.html");
});

(async function initialiseDashboard() {
    try {
        await loadProfile();
        await Promise.all([loadDashboardStats(), loadLabs()]);
    } catch (error) {
        document.getElementById("labsMessage").textContent =
            error.message || "Unable to load dashboard.";
    }
})();
