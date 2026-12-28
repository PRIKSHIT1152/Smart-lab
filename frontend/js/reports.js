const token = sessionStorage.getItem("smartlab_token");
const $ = id => document.getElementById(id);

let reports = [];
let activeReportId = null;
let activeReportStatus = null;
let activeReport = null;

if (!token) {
    window.location.href = "/login.html";
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, ch => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[ch]);
}

function showError(message) {
    const box = $("messageBox");
    box.textContent = message;
    box.className = "report-message error";
    box.hidden = false;
}

function showEntryMessage(message, type = "info") {
    const box = $("resultEntryMessage");
    box.textContent = message;
    box.className = `report-message ${type}`;
    box.hidden = false;
}

function statusLabel(status) {
    return String(status || "draft")
        .replaceAll("_", " ")
        .replace(/\b\w/g, c => c.toUpperCase());
}

async function apiRequest(path, options = {}) {
    let response;

    const headers = {
        "Authorization": `Bearer ${token}`,
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(options.headers || {})
    };

    try {
        response = await fetch(path, {
            ...options,
            headers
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

    try {
        data = raw ? JSON.parse(raw) : {};
    } catch {}

    if (!response.ok) {
        throw new Error(
            data.detail || `API returned ${response.status}.`
        );
    }

    return data;
}

function renderStats() {
    $("totalReports").textContent = reports.length;

    $("pendingReports").textContent = reports.filter(x =>
        ["draft", "entered"].includes(x.status)
    ).length;

    $("reviewReports").textContent = reports.filter(x =>
        x.status === "under_review"
    ).length;

    $("approvedReports").textContent = reports.filter(x =>
        x.status === "approved"
    ).length;

    $("releasedReports").textContent = reports.filter(x =>
        x.status === "released"
    ).length;
}

function renderReports() {
    const query = $("searchInput").value.trim().toLowerCase();
    const status = $("statusFilter").value;

    const filtered = reports.filter(report => {
        const searchable = [
            report.report_code,
            report.id,
            report.booking_id,
            report.patient_name,
            report.test_name,
            report.sample_code
        ].join(" ").toLowerCase();

        return searchable.includes(query) &&
            (!status || report.status === status);
    });

    const body = $("reportsTableBody");

    if (!filtered.length) {
        body.innerHTML =
            '<tr><td colspan="7" class="empty-state">No reports found.</td></tr>';
        return;
    }

    body.innerHTML = filtered.map(report => {
        const editable = ["draft", "entered"].includes(report.status);

        const action = `<button type="button"
                class="secondary-btn open-report-btn"
                data-report-id="${Number(report.id)}">
                ${editable ? "Enter Results" : "View Report"}
           </button>`;

        return `
            <tr>
                <td><strong>${escapeHTML(report.report_code || ("#" + report.id))}</strong></td>
                <td>${escapeHTML(report.booking_code || report.booking_id || "-")}</td>
                <td>${escapeHTML(report.patient_name || "-")}</td>
                <td>${escapeHTML(report.test_name || "-")}</td>
                <td>${escapeHTML(report.sample_code || "-")}</td>
                <td>
                    <span class="report-status ${escapeHTML(report.status || "draft")}">
                        ${escapeHTML(statusLabel(report.status))}
                    </span>
                </td>
                <td>${action}</td>
            </tr>
        `;
    }).join("");
}

async function loadReports() {
    $("reportsTableBody").innerHTML =
        '<tr><td colspan="7" class="empty-state">Loading reports...</td></tr>';

    try {
        const data = await apiRequest("/api/reports/?limit=100");

        reports = Array.isArray(data)
            ? data
            : (data.items || data.reports || []);

        $("messageBox").hidden = true;
        renderStats();
        renderReports();

    } catch (error) {
        reports = [];
        renderStats();

        $("reportsTableBody").innerHTML =
            '<tr><td colspan="7" class="empty-state">Unable to load reports.</td></tr>';

        showError(error.message);
    }
}

function renderParameterRows(results, editable) {
    const body = $("resultParametersBody");

    if (!results || !results.length) {
        body.innerHTML =
            '<tr><td colspan="6" class="empty-state">No parameter rows. Use Result Text below.</td></tr>';

        $("parameterResultsSection").hidden = true;
        return;
    }

    $("parameterResultsSection").hidden = false;

    body.innerHTML = results.map(item => `
        <tr>
            <td>
                <strong>${escapeHTML(item.parameter_name)}</strong>
                <small class="parameter-code">${escapeHTML(item.parameter_code)}</small>
            </td>

            <td>
                <input
                    type="text"
                    class="parameter-result-input"
                    data-result-id="${Number(item.id)}"
                    value="${escapeHTML(item.result_value)}"
                    placeholder="Enter actual result"
                    ${editable ? "" : "disabled"}
                >
            </td>

            <td>${escapeHTML(item.unit || "-")}</td>
            <td>${escapeHTML(item.reference_range || "-")}</td>

            <td>
                <input
                    type="text"
                    class="parameter-flag-input"
                    data-result-id="${Number(item.id)}"
                    value="${escapeHTML(item.flag || "")}"
                    placeholder="Flag"
                    ${editable ? "" : "disabled"}
                >
            </td>

            <td>
                <input
                    type="text"
                    class="parameter-remarks-input"
                    data-result-id="${Number(item.id)}"
                    value="${escapeHTML(item.remarks || "")}"
                    placeholder="Remarks"
                    ${editable ? "" : "disabled"}
                >
            </td>
        </tr>
    `).join("");
}

async function openResultEntry(reportId) {
    const report = reports.find(item => Number(item.id) === reportId);

    if (!report) {
        showError("Report not found in the current list.");
        return;
    }

    activeReportId = reportId;
    activeReportStatus = report.status;
    activeReport = report;

    const panel = $("resultEntryPanel");
    panel.hidden = false;

    $("resultEntrySubtitle").textContent =
        `${report.patient_name || "Patient"} — ${report.test_name || "Test"}`;

    $("entryReportCode").textContent = report.report_code || "-";
    $("entryReportStatus").textContent = statusLabel(report.status);

    $("resultEntryMessage").hidden = true;
    $("resultParametersBody").innerHTML =
        '<tr><td colspan="6" class="empty-state">Loading parameters...</td></tr>';

    $("resultTextInput").value = "";
    $("interpretationInput").value = "";

    $("saveResultsBtn").disabled = true;

    panel.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

    try {
        const data = await apiRequest(
            `/api/reports/${reportId}/results`
        );

        const editable = ["draft", "entered"].includes(data.status);

        activeReportStatus = data.status;
        updateWorkflowActions(report, data.status);

        $("entryReportCode").textContent = data.report_code || "-";
        $("entryReportStatus").textContent = statusLabel(data.status);

        $("resultTextInput").value = data.result_text || "";
        $("interpretationInput").value = data.interpretation || "";

        renderParameterRows(data.results || [], editable);

        $("resultTextInput").disabled = !editable;
        $("interpretationInput").disabled = !editable;
        $("saveResultsBtn").disabled = !editable;

        $("resultEntryStatusNote").textContent = editable
            ? "Enter only actual verified laboratory values."
            : "This report is read-only in its current status.";

        if (!editable) {
            showEntryMessage(
                "Results cannot be edited in this report status.",
                "info"
            );
        }

    } catch (error) {
        $("resultParametersBody").innerHTML =
            '<tr><td colspan="6" class="empty-state">Unable to load parameters.</td></tr>';

        showEntryMessage(error.message, "error");
    }
}

async function saveResults() {
    if (!activeReportId) {
        showEntryMessage("Please select a report first.", "error");
        return;
    }

    if (!["draft", "entered"].includes(activeReportStatus)) {
        showEntryMessage(
            "This report is not editable.",
            "error"
        );
        return;
    }

    const resultInputs = document.querySelectorAll(
        ".parameter-result-input"
    );

    const results = Array.from(resultInputs).map(input => {
        const id = input.dataset.resultId;

        const flagInput = document.querySelector(
            `.parameter-flag-input[data-result-id="${id}"]`
        );

        const remarksInput = document.querySelector(
            `.parameter-remarks-input[data-result-id="${id}"]`
        );

        return {
            result_id: Number(id),
            result_value: input.value.trim(),
            flag: flagInput && flagInput.value.trim()
                ? flagInput.value.trim()
                : null,
            remarks: remarksInput && remarksInput.value.trim()
                ? remarksInput.value.trim()
                : null
        };
    });

    const payload = {
        results,
        result_text: $("resultTextInput").value.trim(),
        interpretation: $("interpretationInput").value.trim()
    };

    const button = $("saveResultsBtn");
    button.disabled = true;
    button.textContent = "Saving...";

    try {
        const data = await apiRequest(
            `/api/reports/${activeReportId}/results`,
            {
                method: "PUT",
                body: JSON.stringify(payload)
            }
        );

        activeReportStatus = data.status;
        $("entryReportStatus").textContent = statusLabel(data.status);

        showEntryMessage(
            `Results saved successfully. Current status: ${statusLabel(data.status)}.`,
            "info"
        );

        await loadReports();

        activeReport = reports.find(
            item => Number(item.id) === Number(activeReportId)
        ) || activeReport;

        updateWorkflowActions(activeReport, activeReportStatus);

    } catch (error) {
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = !["draft", "entered"].includes(activeReportStatus);
        button.textContent = "Save Results";
    }
}


function updateWorkflowActions(report, status) {
    const container = $("reportWorkflowActions");
    if (!container || !report) return;

    container.hidden = ![
        "entered", "under_review", "approved", "released"
    ].includes(status);

    $("reviewActionGroup").hidden = status !== "entered";
    $("approvalActionGroup").hidden = status !== "under_review";
    $("releaseActionGroup").hidden = status !== "approved";
    $("pdfActionGroup").hidden = status !== "released";

    if (status === "approved") {
        const paymentStatus = String(report.payment_status || "unknown").toLowerCase();
        const paid = paymentStatus === "paid";

        $("releaseEligibilityNote").textContent = paid
            ? "Booking payment is marked paid. The server will verify accepted ledger payments before release."
            : `Payment status: ${statusLabel(paymentStatus)}. Release is unavailable until the booking is fully paid.`;

        $("releaseReportBtn").disabled = !paid;
    }

    if (status === "under_review") {
        loadApprovers();
    }
}

async function loadApprovers() {
    const select = $("approverSelect");
    if (!select) return;

    select.innerHTML = '<option value="">Loading approvers...</option>';

    try {
        const data = await apiRequest("/api/reports/approvers");
        const approvers = Array.isArray(data) ? data : [];

        if (!approvers.length) {
            select.innerHTML = '<option value="">No active approvers registered</option>';
            return;
        }

        select.innerHTML = '<option value="">Select authorised approver</option>' +
            approvers.map(item => `
                <option value="${Number(item.id)}">
                    ${escapeHTML(item.full_name)} — ${escapeHTML(item.qualification)}
                    (${escapeHTML(item.registration_number)})
                </option>
            `).join("");

    } catch (error) {
        select.innerHTML = '<option value="">Unable to load approvers</option>';
        showEntryMessage(error.message, "error");
    }
}

async function submitReportForReview() {
    if (!activeReportId || activeReportStatus !== "entered") return;

    const button = $("submitReviewBtn");
    button.disabled = true;
    button.textContent = "Submitting...";

    try {
        const data = await apiRequest(
            `/api/reports/${activeReportId}/submit-review`,
            { method: "POST" }
        );

        await loadReports();
        await openResultEntry(activeReportId);
        showEntryMessage(data.message || "Report submitted for clinical review.", "info");

    } catch (error) {
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = false;
        button.textContent = "Submit for Review";
    }
}

async function approveReport() {
    if (!activeReportId || activeReportStatus !== "under_review") return;

    const approverId = Number($("approverSelect").value);
    const pin = $("approvalPin").value.trim();

    if (!approverId) {
        showEntryMessage("Please select an authorised approver.", "error");
        return;
    }

    if (!/^\d{6}$/.test(pin)) {
        showEntryMessage("Enter the approver's valid 6-digit PIN.", "error");
        return;
    }

    const button = $("approveReportBtn");
    button.disabled = true;
    button.textContent = "Verifying...";

    try {
        const data = await apiRequest(
            `/api/reports/${activeReportId}/approve`,
            {
                method: "POST",
                body: JSON.stringify({
                    approver_id: approverId,
                    pin,
                    approval_note: $("approvalNote").value.trim() || null
                })
            }
        );

        $("approvalPin").value = "";
        $("approvalNote").value = "";

        await loadReports();
        await openResultEntry(activeReportId);
        showEntryMessage(data.message || "Clinical approval completed.", "info");

    } catch (error) {
        $("approvalPin").value = "";
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = false;
        button.textContent = "Verify PIN & Approve";
    }
}

async function registerApprover() {
    const fullName = $("newApproverName").value.trim();
    const qualification = $("newApproverQualification").value.trim();
    const registration = $("newApproverRegistration").value.trim();
    const pin = $("newApproverPin").value.trim();

    if (!fullName || !qualification || !registration) {
        showEntryMessage("Complete all approver identity and qualification fields.", "error");
        return;
    }

    if (!/^\d{6}$/.test(pin)) {
        showEntryMessage("Set a private 6-digit PIN.", "error");
        return;
    }

    const button = $("createApproverBtn");
    button.disabled = true;
    button.textContent = "Registering...";

    try {
        const data = await apiRequest("/api/reports/approvers", {
            method: "POST",
            body: JSON.stringify({
                full_name: fullName,
                qualification,
                registration_number: registration,
                pin
            })
        });

        $("newApproverName").value = "";
        $("newApproverQualification").value = "";
        $("newApproverRegistration").value = "";
        $("newApproverPin").value = "";

        await loadApprovers();

        if (data.id) {
            $("approverSelect").value = String(data.id);
        }

        showEntryMessage(
            "Approver registered. The PIN is stored securely as a hash and cannot be viewed later.",
            "info"
        );

    } catch (error) {
        $("newApproverPin").value = "";
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = false;
        button.textContent = "Register Approver";
    }
}

async function releaseReport() {
    if (!activeReportId || activeReportStatus !== "approved") return;

    if (!activeReport || String(activeReport.payment_status).toLowerCase() !== "paid") {
        showEntryMessage(
            "Booking must be fully paid before report release.",
            "error"
        );
        return;
    }

    if (!window.confirm(
        "Release this clinically approved report? The server will verify accepted payments."
    )) return;

    const button = $("releaseReportBtn");
    button.disabled = true;
    button.textContent = "Releasing...";

    try {
        const data = await apiRequest(
            `/api/reports/${activeReportId}/release`,
            { method: "POST" }
        );

        await loadReports();
        await openResultEntry(activeReportId);
        showEntryMessage(data.message || "Report released successfully.", "info");

    } catch (error) {
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = false;
        button.textContent = "Release Report";
    }
}

async function downloadReportPdf() {
    if (!activeReportId || activeReportStatus !== "released") return;

    const button = $("downloadReportPdfBtn");
    button.disabled = true;
    button.textContent = "Preparing PDF...";

    try {
        const response = await fetch(
            `/api/reports/${activeReportId}/pdf`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Accept": "application/pdf"
                }
            }
        );

        if (response.status === 401) {
            sessionStorage.removeItem("smartlab_token");
            window.location.href = "/login.html";
            throw new Error("Session expired. Please login again.");
        }

        if (!response.ok) {
            let detail = `PDF download failed (${response.status}).`;
            try {
                const errorData = await response.json();
                detail = errorData.detail || detail;
            } catch {}
            throw new Error(detail);
        }

        const blob = await response.blob();

        if (!blob.size || blob.type !== "application/pdf") {
            throw new Error("Server did not return a valid PDF file.");
        }

        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${activeReport.report_code || "SmartLab-Report"}.pdf`;
        document.body.appendChild(link);
        link.click();
        link.remove();

        window.setTimeout(() => URL.revokeObjectURL(url), 1500);

        showEntryMessage("PDF download started.", "info");

    } catch (error) {
        showEntryMessage(error.message, "error");

    } finally {
        button.disabled = false;
        button.textContent = "Download PDF";
    }
}


$("reportsTableBody").addEventListener("click", event => {
    const button = event.target.closest(".open-report-btn");

    if (!button) return;

    const reportId = Number(button.dataset.reportId);

    if (Number.isInteger(reportId) && reportId > 0) {
        openResultEntry(reportId);
    }
});

$("refreshBtn").addEventListener("click", loadReports);

$("searchInput").addEventListener("input", renderReports);

$("statusFilter").addEventListener("change", renderReports);

$("saveResultsBtn").addEventListener("click", saveResults);
$("submitReviewBtn").addEventListener("click", submitReportForReview);
$("approveReportBtn").addEventListener("click", approveReport);
$("createApproverBtn").addEventListener("click", registerApprover);
$("releaseReportBtn").addEventListener("click", releaseReport);
$("downloadReportPdfBtn").addEventListener("click", downloadReportPdf);

$("closeResultEntryBtn").addEventListener("click", () => {
    $("resultEntryPanel").hidden = true;
    activeReportId = null;
    activeReportStatus = null;
    activeReport = null;
    $("reportWorkflowActions").hidden = true;
});

$("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.href = "/login.html";
});

loadReports();
