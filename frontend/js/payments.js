"use strict";

const token = sessionStorage.getItem("smartlab_token");
const $ = (id) => document.getElementById(id);

let payments = [];

if (!token) {
    window.location.href = "/login.html";
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function money(value) {
    const amount = Number(value || 0);
    return new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2
    }).format(amount);
}

function formatDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString("en-IN");
}

function methodLabel(value) {
    const labels = {
        cash: "Cash",
        upi: "UPI",
        card: "Card",
        bank_transfer: "Bank Transfer",
        cheque: "Cheque",
        other: "Other"
    };
    return labels[value] || value || "—";
}

function statusLabel(value) {
    const labels = {
        pending: "Pending",
        accepted: "Accepted",
        rejected: "Rejected"
    };
    return labels[value] || value || "Unknown";
}

function showMessage(message, type = "success") {
    const box = $("messageBox");
    box.textContent = message;
    box.className = `payment-message ${type}`;
    box.hidden = false;
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function hideMessage() {
    $("messageBox").hidden = true;
}

async function apiRequest(path, options = {}) {
    const headers = {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
        ...(options.headers || {})
    };

    if (options.body) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, {
        ...options,
        headers
    });

    if (response.status === 401) {
        sessionStorage.removeItem("smartlab_token");
        window.location.href = "/login.html";
        throw new Error("Session expired. Please login again.");
    }

    const raw = await response.text();
    let data = {};

    if (raw) {
        try {
            data = JSON.parse(raw);
        } catch {
            data = { detail: raw };
        }
    }

    if (!response.ok) {
        const detail = data.detail || data.message || `Request failed (${response.status})`;
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }

    return data;
}

function renderStats() {
    const total = payments.length;
    const pending = payments.filter(p => p.status === "pending").length;
    const rejected = payments.filter(p => p.status === "rejected").length;

    const acceptedAmount = payments
        .filter(p => p.status === "accepted")
        .reduce((sum, p) => sum + Number(p.amount || 0), 0);

    $("totalPayments").textContent = total;
    $("pendingPayments").textContent = pending;
    $("acceptedPayments").textContent = money(acceptedAmount);
    $("rejectedPayments").textContent = rejected;
}

function renderPayments() {
    const search = $("paymentSearch").value.trim().toLowerCase();
    const status = $("paymentStatusFilter").value;

    const filtered = payments.filter(payment => {
        const matchesStatus = !status || payment.status === status;

        const searchable = [
            payment.id,
            payment.booking_id,
            payment.reference_number,
            payment.payment_method,
            payment.status
        ].join(" ").toLowerCase();

        return matchesStatus && searchable.includes(search);
    });

    const tbody = $("paymentsTableBody");

    if (!filtered.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" class="empty-state">No payment records found.</td>
            </tr>`;
        return;
    }

    tbody.innerHTML = filtered.map(payment => {
        const pending = payment.status === "pending";

        return `
            <tr>
                <td>#${escapeHTML(payment.id)}</td>
                <td>${escapeHTML(payment.booking_id)}</td>
                <td><strong>${money(payment.amount)}</strong></td>
                <td>${escapeHTML(methodLabel(payment.payment_method))}</td>
                <td>${escapeHTML(payment.reference_number || "—")}</td>
                <td>${escapeHTML(formatDate(payment.received_at))}</td>
                <td>
                    <span class="payment-status ${escapeHTML(payment.status)}">
                        ${escapeHTML(statusLabel(payment.status))}
                    </span>
                </td>
                <td>
                    <div class="payment-row-actions">
                        <button type="button"
                            class="text-action view-booking-btn"
                            data-booking-id="${escapeHTML(payment.booking_id)}">
                            View
                        </button>
                        ${pending ? `
                            <button type="button"
                                class="accept-btn"
                                data-payment-id="${escapeHTML(payment.id)}">
                                Accept
                            </button>
                            <button type="button"
                                class="reject-btn"
                                data-payment-id="${escapeHTML(payment.id)}">
                                Reject
                            </button>
                        ` : "—"}
                    </div>
                </td>
            </tr>`;
    }).join("");
}

async function loadPayments() {
    try {
        const data = await apiRequest("/api/payments/?limit=100");
        payments = Array.isArray(data) ? data : [];
        renderStats();
        renderPayments();
    } catch (error) {
        showMessage(error.message, "error");
    }
}

async function loadBookingSummary(bookingId, showNotice = true) {
    if (!bookingId || Number(bookingId) < 1) {
        if (showNotice) showMessage("Please enter a valid Booking ID.", "error");
        return;
    }

    try {
        const data = await apiRequest(
            `/api/payments/bookings/${encodeURIComponent(bookingId)}`
        );

        $("summaryBookingCode").textContent = data.booking_code || "—";
        $("summaryBookingTotal").textContent = money(data.booking_total);
        $("summaryAcceptedAmount").textContent = money(data.accepted_amount);
        $("summaryPendingAmount").textContent = money(data.pending_amount);
        $("summaryBalanceDue").textContent = money(data.balance_due);
        $("summaryPaymentStatus").textContent =
            statusLabel(data.payment_status);

        $("bookingSummary").hidden = false;
        $("bookingPaymentsWrap").hidden = false;

        const rows = Array.isArray(data.payments) ? data.payments : [];

        $("bookingPaymentsBody").innerHTML = rows.length
            ? rows.map(payment => `
                <tr>
                    <td>#${escapeHTML(payment.id)}</td>
                    <td>${money(payment.amount)}</td>
                    <td>${escapeHTML(methodLabel(payment.payment_method))}</td>
                    <td>${escapeHTML(payment.reference_number || "—")}</td>
                    <td>${escapeHTML(formatDate(payment.received_at))}</td>
                    <td>
                        <span class="payment-status ${escapeHTML(payment.status)}">
                            ${escapeHTML(statusLabel(payment.status))}
                        </span>
                    </td>
                </tr>
            `).join("")
            : `<tr><td colspan="6" class="empty-state">No payments recorded for this booking.</td></tr>`;

        $("summaryBookingId").value = bookingId;
        $("paymentBookingId").value = bookingId;

        if (showNotice) showMessage("Booking payment summary loaded.");
    } catch (error) {
        $("bookingSummary").hidden = true;
        $("bookingPaymentsWrap").hidden = true;
        showMessage(error.message, "error");
    }
}

async function recordPayment(event) {
    event.preventDefault();
    hideMessage();

    const bookingId = $("paymentBookingId").value.trim();
    const amount = Number($("paymentAmount").value);
    const method = $("paymentMethod").value;

    if (!bookingId || Number(bookingId) < 1) {
        showMessage("Enter a valid Booking ID.", "error");
        return;
    }

    if (!Number.isFinite(amount) || amount <= 0) {
        showMessage("Payment amount must be greater than zero.", "error");
        return;
    }

    if (!method) {
        showMessage("Please select a payment method.", "error");
        return;
    }

    const payload = {
        amount: amount.toFixed(2),
        payment_method: method,
        reference_number: $("paymentReference").value.trim() || null,
        notes: $("paymentNotes").value.trim() || null
    };

    const receivedAt = $("paymentReceivedAt").value;
    if (receivedAt) {
        const parsedDate = new Date(receivedAt);
        if (Number.isNaN(parsedDate.getTime())) {
            showMessage("Please enter a valid received date and time.", "error");
            return;
        }
        payload.received_at = parsedDate.toISOString();
    }

    const button = $("recordPaymentBtn");
    button.disabled = true;

    try {
        const created = await apiRequest(
            `/api/payments/bookings/${encodeURIComponent(bookingId)}`,
            {
                method: "POST",
                body: JSON.stringify(payload)
            }
        );

        $("paymentForm").reset();

        await loadPayments();
        await loadBookingSummary(bookingId, false);

        showMessage(
            `Payment entry #${created.id} recorded as Pending. It is not counted as received until accepted.`
        );
    } catch (error) {
        showMessage(error.message, "error");
    } finally {
        button.disabled = false;
    }
}

async function acceptPayment(paymentId) {
    const confirmed = window.confirm(
        `Accept payment #${paymentId}? Only accept after verifying the actual receipt.`
    );

    if (!confirmed) return;

    try {
        await apiRequest(`/api/payments/${paymentId}/accept`, {
            method: "POST",
            body: JSON.stringify({
                reason: "Payment verified and accepted by lab admin."
            })
        });

        await loadPayments();

        const bookingId = $("summaryBookingId").value;
        if (bookingId) {
            await loadBookingSummary(bookingId, false);
        }

        showMessage(`Payment #${paymentId} accepted successfully.`);
    } catch (error) {
        showMessage(error.message, "error");
    }
}

async function rejectPayment(paymentId) {
    const reason = window.prompt(
        `Enter the reason for rejecting payment #${paymentId}:`
    );

    if (reason === null) return;

    if (!reason.trim()) {
        showMessage("A rejection reason is required.", "error");
        return;
    }

    const confirmed = window.confirm(
        `Reject payment #${paymentId}? This action cannot be undone from this screen.`
    );

    if (!confirmed) return;

    try {
        await apiRequest(`/api/payments/${paymentId}/reject`, {
            method: "POST",
            body: JSON.stringify({ reason: reason.trim() })
        });

        await loadPayments();

        const bookingId = $("summaryBookingId").value;
        if (bookingId) {
            await loadBookingSummary(bookingId, false);
        }

        showMessage(`Payment #${paymentId} rejected. Reason recorded.`);
    } catch (error) {
        showMessage(error.message, "error");
    }
}

$("paymentForm").addEventListener("submit", recordPayment);

$("loadSummaryBtn").addEventListener("click", () => {
    hideMessage();
    loadBookingSummary($("summaryBookingId").value);
});

$("summaryBookingId").addEventListener("keydown", event => {
    if (event.key === "Enter") {
        event.preventDefault();
        loadBookingSummary($("summaryBookingId").value);
    }
});

$("refreshPaymentsBtn").addEventListener("click", () => {
    hideMessage();
    loadPayments();
});

$("paymentSearch").addEventListener("input", renderPayments);
$("paymentStatusFilter").addEventListener("change", renderPayments);

$("paymentsTableBody").addEventListener("click", event => {
    const acceptButton = event.target.closest(".accept-btn");
    const rejectButton = event.target.closest(".reject-btn");
    const viewButton = event.target.closest(".view-booking-btn");

    if (acceptButton) {
        acceptPayment(acceptButton.dataset.paymentId);
    } else if (rejectButton) {
        rejectPayment(rejectButton.dataset.paymentId);
    } else if (viewButton) {
        loadBookingSummary(viewButton.dataset.bookingId);
    }
});

$("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.href = "/login.html";
});

loadPayments();
