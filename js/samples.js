const API = "";
const token = sessionStorage.getItem("smartlab_token");

if (!token) {
    window.location.href = "/login.html";
}

const $ = id => document.getElementById(id);
let samples = [];

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, ch => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    })[ch]);
}

function showMessage(message, type = "success") {
    const box = $("messageBox");
    box.textContent = message;
    box.className = "sample-message " + type;
    box.hidden = false;
    box.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function apiRequest(path, options = {}) {
    let response;
    try {
        response = await fetch(API + path, {
            ...options,
            headers: {
                "Authorization": `Bearer ${token}`,
                ...(options.body ? { "Content-Type": "application/json" } : {}),
                ...(options.headers || {})
            }
        });
    } catch {
        throw new Error("Unable to connect to Smart Lab server.");
    }

    if (response.status === 401) {
        sessionStorage.removeItem("smartlab_token");
        window.location.href = "/login.html";
        throw new Error("Session expired. Please login again.");
    }

    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch { data = {}; }

    if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
            ? detail.map(x => x.msg).join(", ")
            : detail || "Request failed.";
        throw new Error(message);
    }
    return data;
}

function statusLabel(status) {
    return String(status || "").replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
}

function dateLabel(value) {
    if (!value) return "-";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "-" : date.toLocaleString("en-IN");
}

function renderStats() {
    $("totalCount").textContent = samples.length;
    $("pendingCount").textContent = samples.filter(x => x.status === "pending_collection").length;
    $("collectedCount").textContent = samples.filter(x => x.status === "collected").length;
    $("receivedCount").textContent = samples.filter(x => x.status === "received").length;
    $("rejectedCount").textContent = samples.filter(x => x.status === "rejected").length;
}

function renderSamples() {
    const query = $("searchInput").value.trim().toLowerCase();
    const status = $("statusFilter").value;

    const filtered = samples.filter(sample => {
        const text = [
            sample.sample_code, sample.barcode, sample.booking_id, sample.sample_type
        ].join(" ").toLowerCase();

        return text.includes(query) && (!status || sample.status === status);
    });

    const body = $("samplesTableBody");
    if (!filtered.length) {
        body.innerHTML = '<tr><td colspan="6" class="empty-state">No samples found.</td></tr>';
        return;
    }

    body.innerHTML = filtered.map(sample => {
        let actions = `<button class="action-btn" data-action="details" data-id="${Number(sample.id)}">Details</button>`;

        if (sample.status === "pending_collection") {
            actions += `<button class="action-btn green" data-action="collect" data-id="${Number(sample.id)}">Collect</button>`;
        } else if (sample.status === "collected") {
            actions += `<button class="action-btn green" data-action="receive" data-id="${Number(sample.id)}">Receive</button>`;
        } else if (sample.status === "rejected") {
            actions += `<button class="action-btn" data-action="recollect" data-id="${Number(sample.id)}">Recollect</button>`;
        }

        if (["pending_collection", "collected", "received"].includes(sample.status)) {
            actions += `<button class="action-btn red" data-action="reject" data-id="${Number(sample.id)}">Reject</button>`;
        }

        return `
            <tr>
                <td><strong>${escapeHTML(sample.sample_code)}</strong><br><small>${escapeHTML(sample.barcode || "")}</small></td>
                <td>${Number(sample.booking_id)}</td>
                <td>${escapeHTML(sample.sample_type)}</td>
                <td><span class="sample-status ${escapeHTML(sample.status)}">${escapeHTML(statusLabel(sample.status))}</span></td>
                <td>${escapeHTML(dateLabel(sample.created_at))}</td>
                <td>${actions}</td>
            </tr>`;
    }).join("");
}

async function loadSamples() {
    $("samplesTableBody").innerHTML =
        '<tr><td colspan="6" class="empty-state">Loading samples...</td></tr>';

    try {
        const data = await apiRequest("/api/samples/?limit=100");
        samples = Array.isArray(data) ? data : (data.items || data.samples || []);
        renderStats();
        renderSamples();
    } catch (error) {
        $("samplesTableBody").innerHTML =
            `<tr><td colspan="6" class="empty-state">${escapeHTML(error.message)}</td></tr>`;
        showMessage(error.message, "error");
    }
}

async function generateSamples() {
    const bookingId = Number($("bookingIdInput").value);
    if (!Number.isInteger(bookingId) || bookingId < 1) {
        showMessage("Please enter a valid Booking ID.", "error");
        return;
    }

    $("generateBtn").disabled = true;
    try {
        const result = await apiRequest(`/api/samples/from-booking/${bookingId}`, {
            method: "POST"
        });
        $("bookingIdInput").value = "";
        showMessage("Sample generation request completed successfully.");
        await loadSamples();
    } catch (error) {
        showMessage(error.message, "error");
    } finally {
        $("generateBtn").disabled = false;
    }
}

async function showDetails(id) {
    try {
        const sample = await apiRequest(`/api/samples/${id}`);
        const items = sample.items || [];
        const history = sample.status_history || sample.history || [];

        $("detailSubtitle").textContent = sample.sample_code || `Sample #${id}`;

        $("detailContent").innerHTML = `
            <div class="detail-grid">
                <div class="detail-item"><small>Sample Code</small><strong>${escapeHTML(sample.sample_code)}</strong></div>
                <div class="detail-item"><small>Barcode</small><strong>${escapeHTML(sample.barcode || "-")}</strong></div>
                <div class="detail-item"><small>Booking ID</small><strong>${Number(sample.booking_id)}</strong></div>
                <div class="detail-item"><small>Sample Type</small><strong>${escapeHTML(sample.sample_type)}</strong></div>
                <div class="detail-item"><small>Status</small><strong>${escapeHTML(statusLabel(sample.status))}</strong></div>
                <div class="detail-item"><small>Created</small><strong>${escapeHTML(dateLabel(sample.created_at))}</strong></div>
                <div class="detail-item"><small>Collected At</small><strong>${escapeHTML(dateLabel(sample.collected_at))}</strong></div>
                <div class="detail-item"><small>Received At</small><strong>${escapeHTML(dateLabel(sample.received_at))}</strong></div>
            </div>
            <div class="detail-section">
                <h4>Sample Items</h4>
                ${items.length ? `<ul>${items.map(item =>
                    `<li>Booking Item #${Number(item.booking_item_id)} — ${escapeHTML(item.status || "-")}</li>`
                ).join("")}</ul>` : "<p>No sample items available.</p>"}
            </div>
            <div class="detail-section">
                <h4>Status History</h4>
                ${history.length ? `<ul>${history.map(entry =>
                    `<li><strong>${escapeHTML(statusLabel(entry.new_status))}</strong> — ${escapeHTML(dateLabel(entry.changed_at))}${entry.reason ? ` — ${escapeHTML(entry.reason)}` : ""}</li>`
                ).join("")}</ul>` : "<p>No history entries returned.</p>"}
            </div>`;

        $("detailPanel").hidden = false;
        $("detailPanel").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (error) {
        showMessage(error.message, "error");
    }
}

async function updateSample(id, action) {
    let path = "";
    let body = null;

    if (action === "collect" || action === "receive") {
        const reason = action === "collect"
            ? "Sample collected"
            : "Sample received in laboratory";
        path = `/api/samples/${id}/${action}`;
        body = { reason };
    } else if (action === "reject") {
        const reason = prompt("Enter the reason for sample rejection:");
        if (!reason || !reason.trim()) return;
        path = `/api/samples/${id}/reject`;
        body = { reason: reason.trim() };
    } else if (action === "recollect") {
        const reason = prompt("Enter the reason for recollection:", "Replacement sample required");
        if (reason === null) return;
        path = `/api/samples/${id}/recollect`;
        body = { reason: reason.trim() };
    } else {
        return;
    }

    if (!confirm(`Confirm ${action} for sample #${id}?`)) return;

    try {
        await apiRequest(path, {
            method: "POST",
            ...(body ? { body: JSON.stringify(body) } : {})
        });
        showMessage(`Sample ${action} action completed.`);
        await loadSamples();
        if (!$("detailPanel").hidden) await showDetails(id);
    } catch (error) {
        showMessage(error.message, "error");
    }
}

$("generateBtn").addEventListener("click", generateSamples);
$("refreshBtn").addEventListener("click", loadSamples);
$("searchInput").addEventListener("input", renderSamples);
$("statusFilter").addEventListener("change", renderSamples);
$("closeDetailBtn").addEventListener("click", () => {
    $("detailPanel").hidden = true;
});

$("samplesTableBody").addEventListener("click", event => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const id = Number(button.dataset.id);
    const action = button.dataset.action;
    if (action === "details") showDetails(id);
    else updateSample(id, action);
});

$("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.href = "/login.html";
});

loadSamples();
