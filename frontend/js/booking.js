
const API = "";

const token = sessionStorage.getItem("smartlab_token");

if (!token) {
    window.location.href = "/login.html";
}

const state = {
    language: "en",
    patients: [],
    tests: [],
    selectedPatient: null,
    selectedTestIds: new Set(),
    bookings: [],
    latestBooking: null
};

const translations = {
    en: {
        pageTitle: "Booking & Registration",
        pageSubtitle: "Register patients and book laboratory tests",
        patientHeading: "1. Select Patient",
        patientSubheading: "Search an existing patient",
        patientSearchLabel: "Search Patient",
        patientPlaceholder: "Search by name, mobile or patient code...",
        typePatient: "Type at least 2 characters to search patients.",
        noPatients: "No matching patients found.",
        bookingHeading: "2. Booking Details",
        bookingSubheading: "Add notes and discount",
        notesLabel: "Booking Notes",
        notesPlaceholder: "Enter optional booking notes...",
        discountLabel: "Discount (₹)",
        discountHint: "Discount cannot exceed subtotal.",
        testHeading: "3. Select Laboratory Tests",
        testSubheading: "Choose one or more active tests",
        testPlaceholder: "Search test by name, code or category...",
        select: "Select",
        code: "Code",
        name: "Test Name",
        category: "Category",
        sample: "Sample Type",
        price: "Price",
        loading: "Loading...",
        noTests: "No active tests found.",
        selected: "tests selected",
        billHeading: "4. Bill Summary",
        billSubheading: "Review before creating booking",
        noSelection: "No tests selected.",
        subtotal: "Subtotal",
        discount: "Discount",
        total: "Grand Total",
        create: "Create Booking",
        creating: "Creating booking...",
        historyHeading: "5. Recent Bookings",
        historySubheading: "Previously registered bookings",
        refresh: "↻ Refresh",
        historyCode: "Booking Code",
        historyPatient: "Patient ID",
        historyDate: "Date",
        historyTests: "Tests",
        historyAmount: "Amount",
        historyStatus: "Status",
        noBookings: "No bookings found.",
        selectPatient: "Please select a patient first.",
        selectTest: "Please select at least one test.",
        invalidDiscount: "Discount must be a valid amount between zero and subtotal.",
        bookingSuccess: "Booking created successfully.",
        bookingFailed: "Booking could not be created.",
        receiptTitle: "Booking Created Successfully",
        receiptSubtitle: "Booking details",
        booked: "BOOKED",
        print: "Print Receipt",
        newBooking: "New Booking",
        patient: "Patient",
        patientCode: "Patient Code",
        mobile: "Mobile",
        bookingCode: "Booking Code",
        bookingDate: "Booking Date",
        amount: "Total Amount",
        change: "Change",
        searchHistory: "Search booking code or patient name...",
        networkError: "Unable to connect to the server.",
        loginAgain: "Your session has expired. Please login again.",
        discountTooHigh: "Discount cannot exceed subtotal.",
        loadingError: "Unable to load data."
    },
    hi: {
        pageTitle: "बुकिंग और रजिस्ट्रेशन",
        pageSubtitle: "मरीज रजिस्टर करें और लैब टेस्ट बुक करें",
        patientHeading: "1. मरीज चुनें",
        patientSubheading: "पहले से रजिस्टर्ड मरीज खोजें",
        patientSearchLabel: "मरीज खोजें",
        patientPlaceholder: "नाम, मोबाइल या मरीज कोड से खोजें...",
        typePatient: "मरीज खोजने के लिए कम से कम 2 अक्षर लिखें।",
        noPatients: "कोई मरीज नहीं मिला।",
        bookingHeading: "2. बुकिंग विवरण",
        bookingSubheading: "नोट्स और छूट जोड़ें",
        notesLabel: "बुकिंग नोट्स",
        notesPlaceholder: "वैकल्पिक नोट्स लिखें...",
        discountLabel: "छूट (₹)",
        discountHint: "छूट कुल राशि से अधिक नहीं हो सकती।",
        testHeading: "3. लैब टेस्ट चुनें",
        testSubheading: "एक या अधिक सक्रिय टेस्ट चुनें",
        testPlaceholder: "टेस्ट नाम, कोड या श्रेणी से खोजें...",
        select: "चुनें",
        code: "कोड",
        name: "टेस्ट का नाम",
        category: "श्रेणी",
        sample: "सैंपल",
        price: "कीमत",
        loading: "लोड हो रहा है...",
        noTests: "कोई सक्रिय टेस्ट नहीं मिला।",
        selected: "टेस्ट चुने गए",
        billHeading: "4. बिल का विवरण",
        billSubheading: "बुकिंग से पहले जाँच करें",
        noSelection: "अभी कोई टेस्ट नहीं चुना गया।",
        subtotal: "कुल राशि",
        discount: "छूट",
        total: "देय राशि",
        create: "बुकिंग बनाएँ",
        creating: "बुकिंग सेव हो रही है...",
        historyHeading: "5. हाल की बुकिंग",
        historySubheading: "पहले की गई बुकिंग",
        refresh: "↻ रिफ्रेश",
        historyCode: "बुकिंग कोड",
        historyPatient: "मरीज ID",
        historyDate: "तारीख",
        historyTests: "टेस्ट",
        historyAmount: "राशि",
        historyStatus: "स्थिति",
        noBookings: "कोई बुकिंग नहीं मिली।",
        selectPatient: "पहले मरीज चुनें।",
        selectTest: "कम से कम एक टेस्ट चुनें।",
        invalidDiscount: "छूट सही राशि होनी चाहिए और कुल राशि से अधिक नहीं हो सकती।",
        bookingSuccess: "बुकिंग सफलतापूर्वक बन गई।",
        bookingFailed: "बुकिंग नहीं बन सकी।",
        receiptTitle: "बुकिंग सफलतापूर्वक बन गई",
        receiptSubtitle: "बुकिंग का विवरण",
        booked: "बुक हो गई",
        print: "रसीद प्रिंट करें",
        newBooking: "नई बुकिंग",
        patient: "मरीज",
        patientCode: "मरीज कोड",
        mobile: "मोबाइल",
        bookingCode: "बुकिंग कोड",
        bookingDate: "बुकिंग तारीख",
        amount: "कुल राशि",
        change: "बदलें",
        searchHistory: "बुकिंग कोड या मरीज के नाम से खोजें...",
        networkError: "सर्वर से कनेक्शन नहीं हो पा रहा है।",
        loginAgain: "आपका सेशन समाप्त हो गया है। दोबारा लॉगिन करें।",
        discountTooHigh: "छूट कुल राशि से अधिक नहीं हो सकती।",
        loadingError: "डेटा लोड नहीं हो सका।"
    }
};

const $ = id => document.getElementById(id);

function t(key) {
    return translations[state.language][key] || key;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

function money(value) {
    return "₹" + Number(value || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function showMessage(message, type = "success") {
    const box = $("messageBox");
    box.textContent = message;
    box.className = "message-box " + type;
    box.hidden = false;
    box.scrollIntoView({ behavior: "smooth", block: "center" });

    window.clearTimeout(showMessage.timer);
    showMessage.timer = window.setTimeout(() => {
        box.hidden = true;
    }, 5000);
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
    } catch (error) {
        throw new Error(t("networkError"));
    }

    if (response.status === 401) {
        sessionStorage.removeItem("smartlab_token");
        window.location.href = "/login.html";
        throw new Error(t("loginAgain"));
    }

    const text = await response.text();
    let data = {};

    try {
        data = text ? JSON.parse(text) : {};
    } catch {
        data = {};
    }

    if (!response.ok) {
        const detail = data.detail;
        const message = Array.isArray(detail)
            ? detail.map(item => item.msg).join(", ")
            : detail || t("loadingError");

        throw new Error(message);
    }

    return data;
}

// ---------------- LANGUAGE ----------------

function applyLanguage() {
    const keys = [
        "pageTitle", "pageSubtitle", "patientHeading", "patientSubheading",
        "patientSearchLabel", "bookingHeading", "bookingSubheading",
        "notesLabel", "discountLabel", "discountHint", "testHeading",
        "testSubheading", "billHeading", "billSubheading", "historyHeading",
        "historySubheading", "historyCode", "historyPatient", "historyDate",
        "historyTests", "historyAmount", "historyStatus", "receiptTitle",
        "receiptSubtitle"
    ];

    keys.forEach(key => {
        const element = $(key);
        if (element) element.textContent = t(key);
    });

    $("patientSearch").placeholder = t("patientPlaceholder");
    $("bookingNotes").placeholder = t("notesPlaceholder");
    $("testSearch").placeholder = t("testPlaceholder");
    $("bookingSearch").placeholder = t("searchHistory");
    $("refreshBookingsBtn").textContent = t("refresh");
    $("createBookingBtn").textContent = t("create");
    $("printReceiptBtn").textContent = t("print");
    $("newBookingBtn").textContent = t("newBooking");
    $("patientSearchLabel").textContent = t("patientSearchLabel");
    $("thSelect").textContent = t("select");
    $("thCode").textContent = t("code");
    $("thName").textContent = t("name");
    $("thCategory").textContent = t("category");
    $("thSample").textContent = t("sample");
    $("thPrice").textContent = t("price");
    $("subtotalLabel").textContent = t("subtotal");
    $("discountTotalLabel").textContent = t("discount");
    $("totalLabel").textContent = t("total");

    $("languageSelect").value = state.language;

    renderPatientResults(state.patients);
    renderTests();
    renderBill();
    renderBookings();
    updateSelectedPatient();
}

$("languageSelect").addEventListener("change", event => {
    state.language = event.target.value;
    applyLanguage();
});

// ---------------- PATIENT SEARCH ----------------

let patientSearchTimer;

$("patientSearch").addEventListener("input", () => {
    clearTimeout(patientSearchTimer);

    patientSearchTimer = setTimeout(async () => {
        const query = $("patientSearch").value.trim();

        if (query.length < 2) {
            $("patientResults").innerHTML =
                `<p class="muted">${escapeHTML(t("typePatient"))}</p>`;
            return;
        }

        try {
            const data = await apiRequest(
                `/api/patients/?q=${encodeURIComponent(query)}&skip=0&limit=50`
            );

            state.patients = data;
            renderPatientResults(data);
        } catch (error) {
            showMessage(error.message, "error");
        }
    }, 300);
});

function renderPatientResults(patients) {
    const container = $("patientResults");

    if (!patients.length) {
        container.innerHTML = `<p class="muted">${escapeHTML(t("noPatients"))}</p>`;
        return;
    }

    container.innerHTML = patients.map(patient => `
        <button type="button" class="patient-result"
            data-patient-id="${Number(patient.id)}">
            <span>
                <strong>${escapeHTML(patient.full_name)}</strong>
                <small>${escapeHTML(patient.mobile || "-")} · ${escapeHTML(patient.patient_code)}</small>
            </span>
            <span>›</span>
        </button>
    `).join("");

    container.querySelectorAll(".patient-result").forEach(button => {
        button.addEventListener("click", () => {
            const id = Number(button.dataset.patientId);
            const patient = patients.find(item => item.id === id);
            if (patient) selectPatient(patient);
        });
    });
}

function selectPatient(patient) {
    state.selectedPatient = patient;
    updateSelectedPatient();
    $("patientResults").innerHTML = "";
    $("patientSearch").value = patient.full_name;
    updateCreateButton();
}

function updateSelectedPatient() {
    const patient = state.selectedPatient;

    $("selectedPatient").hidden = !patient;

    if (!patient) return;

    $("selectedPatientName").textContent = patient.full_name;
    $("selectedPatientInfo").textContent =
        `${patient.mobile || "-"} · ${patient.age ?? "-"} · ${patient.gender || "-"}`;
    $("selectedPatientCode").textContent = patient.patient_code;
}

$("clearPatientBtn").addEventListener("click", () => {
    state.selectedPatient = null;
    $("patientSearch").value = "";
    $("patientResults").innerHTML =
        `<p class="muted">${escapeHTML(t("typePatient"))}</p>`;
    updateSelectedPatient();
    updateCreateButton();
});

// ---------------- LOAD TESTS ----------------

async function loadTests() {
    $("testTableBody").innerHTML =
        `<tr><td colspan="6" class="empty-state">${escapeHTML(t("loading"))}</td></tr>`;

    try {
        const data = await apiRequest("/api/tests/?skip=0&limit=100");
        state.tests = data.filter(test => test.is_active);
        renderTests();
    } catch (error) {
        $("testTableBody").innerHTML =
            `<tr><td colspan="6" class="empty-state">${escapeHTML(error.message)}</td></tr>`;
    }
}

$("testSearch").addEventListener("input", renderTests);

function renderTests() {
    const query = $("testSearch").value.trim().toLowerCase();

    const filtered = state.tests.filter(test => {
        const text = [
            test.test_name, test.test_code, test.category, test.sample_type
        ].join(" ").toLowerCase();

        return text.includes(query);
    });

    if (!filtered.length) {
        $("testTableBody").innerHTML =
            `<tr><td colspan="6" class="empty-state">${escapeHTML(t("noTests"))}</td></tr>`;
        return;
    }

    $("testTableBody").innerHTML = filtered.map(test => {
        const checked = state.selectedTestIds.has(test.id);

        return `
            <tr>
                <td>
                    <input class="test-checkbox" type="checkbox"
                        data-test-id="${Number(test.id)}"
                        ${checked ? "checked" : ""}>
                </td>
                <td>${escapeHTML(test.test_code)}</td>
                <td><strong>${escapeHTML(test.test_name)}</strong></td>
                <td>${escapeHTML(test.category || "-")}</td>
                <td>${escapeHTML(test.sample_type || "-")}</td>
                <td>${money(test.price)}</td>
            </tr>
        `;
    }).join("");

    $("testTableBody").querySelectorAll(".test-checkbox").forEach(checkbox => {
        checkbox.addEventListener("change", () => {
            const id = Number(checkbox.dataset.testId);

            if (checkbox.checked) {
                state.selectedTestIds.add(id);
            } else {
                state.selectedTestIds.delete(id);
            }

            renderBill();
            updateCreateButton();
        });
    });
}

// ---------------- BILL CALCULATION ----------------

function getSelectedTests() {
    return state.tests.filter(test => state.selectedTestIds.has(test.id));
}

function calculateBill() {
    const selected = getSelectedTests();

    const subtotal = selected.reduce(
        (sum, test) => sum + Number(test.price || 0), 0
    );

    const rawDiscount = Number($("discountInput").value || 0);
    const discount = Number.isFinite(rawDiscount) ? rawDiscount : 0;
    const total = subtotal - discount;

    return { selected, subtotal, discount, total };
}

function renderBill() {
    const bill = calculateBill();

    $("selectedCount").textContent =
        `${bill.selected.length} ${t("selected")}`;

    if (!bill.selected.length) {
        $("billItems").innerHTML =
            `<p class="muted">${escapeHTML(t("noSelection"))}</p>`;
    } else {
        $("billItems").innerHTML = bill.selected.map(test => `
            <div class="bill-item">
                <span>
                    <strong>${escapeHTML(test.test_name)}</strong>
                    <small>${escapeHTML(test.test_code)} · ${escapeHTML(test.sample_type || "-")}</small>
                </span>
                <strong>${money(test.price)}</strong>
            </div>
        `).join("");
    }

    $("subtotalValue").textContent = money(bill.subtotal);
    $("discountValue").textContent = money(bill.discount);
    $("totalValue").textContent = money(bill.total);

    updateCreateButton();
}

$("discountInput").addEventListener("input", renderBill);

function updateCreateButton() {
    const bill = calculateBill();

    const validDiscount =
        Number.isFinite(bill.discount) &&
        bill.discount >= 0 &&
        bill.discount <= bill.subtotal;

    $("createBookingBtn").disabled =
        !state.selectedPatient ||
        bill.selected.length === 0 ||
        !validDiscount;
}

// ---------------- CREATE BOOKING ----------------

$("createBookingBtn").addEventListener("click", createBooking);

async function createBooking() {
    const bill = calculateBill();

    if (!state.selectedPatient) {
        showMessage(t("selectPatient"), "error");
        return;
    }

    if (!bill.selected.length) {
        showMessage(t("selectTest"), "error");
        return;
    }

    if (
        !Number.isFinite(bill.discount) ||
        bill.discount < 0 ||
        bill.discount > bill.subtotal
    ) {
        showMessage(t("invalidDiscount"), "error");
        return;
    }

    const button = $("createBookingBtn");
    button.disabled = true;
    button.textContent = t("creating");

    const payload = {
        patient_id: state.selectedPatient.id,
        test_ids: bill.selected.map(test => test.id),
        discount: bill.discount.toFixed(2),
        notes: $("bookingNotes").value.trim() || null
    };

    try {
        const booking = await apiRequest("/api/bookings/", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        state.latestBooking = booking;

        showMessage(t("bookingSuccess"), "success");
        renderReceipt(booking);
        await loadBookings();

        $("receiptPanel").hidden = false;
        $("receiptPanel").scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    } catch (error) {
        showMessage(error.message || t("bookingFailed"), "error");
    } finally {
        button.textContent = t("create");
        updateCreateButton();
    }
}

// ---------------- RECEIPT ----------------

function renderReceipt(booking) {
    const patient = state.selectedPatient;

    const date = booking.booking_date
        ? new Date(booking.booking_date).toLocaleString("en-IN")
        : "-";

    const items = booking.items || [];

    $("receiptContent").innerHTML = `
        <div class="receipt-meta">
            <div>
                <small>${escapeHTML(t("bookingCode"))}</small>
                <strong>${escapeHTML(booking.booking_code)}</strong>
            </div>
            <div>
                <small>${escapeHTML(t("bookingDate"))}</small>
                <strong>${escapeHTML(date)}</strong>
            </div>
            <div>
                <small>${escapeHTML(t("patient"))}</small>
                <strong>${escapeHTML(patient?.full_name || `Patient #${booking.patient_id}`)}</strong>
            </div>
            <div>
                <small>${escapeHTML(t("patientCode"))}</small>
                <strong>${escapeHTML(patient?.patient_code || "-")}</strong>
            </div>
            <div>
                <small>${escapeHTML(t("mobile"))}</small>
                <strong>${escapeHTML(patient?.mobile || "-")}</strong>
            </div>
            <div>
                <small>${escapeHTML(t("amount"))}</small>
                <strong>${money(booking.total_amount)}</strong>
            </div>
        </div>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>${escapeHTML(t("code"))}</th>
                        <th>${escapeHTML(t("name"))}</th>
                        <th>${escapeHTML(t("sample"))}</th>
                        <th>${escapeHTML(t("price"))}</th>
                    </tr>
                </thead>
                <tbody>
                    ${items.map(item => `
                        <tr>
                            <td>${escapeHTML(item.test_code)}</td>
                            <td>${escapeHTML(item.test_name)}</td>
                            <td>${escapeHTML(item.sample_type)}</td>
                            <td>${money(item.line_total)}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>

        <div class="bill-totals">
            <div><span>${escapeHTML(t("subtotal"))}</span><strong>${money(booking.subtotal)}</strong></div>
            <div><span>${escapeHTML(t("discount"))}</span><strong>${money(booking.discount)}</strong></div>
            <div class="grand-total">
                <span>${escapeHTML(t("total"))}</span>
                <strong>${money(booking.total_amount)}</strong>
            </div>
        </div>
    `;
}

$("printReceiptBtn").addEventListener("click", () => window.print());

$("newBookingBtn").addEventListener("click", () => {
    state.selectedPatient = null;
    state.selectedTestIds.clear();
    state.latestBooking = null;

    $("patientSearch").value = "";
    $("patientResults").innerHTML =
        `<p class="muted">${escapeHTML(t("typePatient"))}</p>`;
    $("bookingNotes").value = "";
    $("discountInput").value = "0";
    $("testSearch").value = "";
    $("receiptPanel").hidden = true;

    updateSelectedPatient();
    renderTests();
    renderBill();
    updateCreateButton();

    window.scrollTo({ top: 0, behavior: "smooth" });
});

// ---------------- BOOKING HISTORY ----------------

async function loadBookings() {
    $("bookingTableBody").innerHTML =
        `<tr><td colspan="6" class="empty-state">${escapeHTML(t("loading"))}</td></tr>`;

    try {
        state.bookings = await apiRequest("/api/bookings/?skip=0&limit=100");
        renderBookings();
    } catch (error) {
        $("bookingTableBody").innerHTML =
            `<tr><td colspan="6" class="empty-state">${escapeHTML(error.message)}</td></tr>`;
    }
}

function renderBookings() {
    const query = $("bookingSearch").value.trim().toLowerCase();

    const filtered = state.bookings.filter(booking => {
        const patientName = booking.patient?.full_name || "";
        const searchText =
            `${booking.booking_code} ${booking.patient_id} ${patientName}`.toLowerCase();

        return searchText.includes(query);
    });

    if (!filtered.length) {
        $("bookingTableBody").innerHTML =
            `<tr><td colspan="6" class="empty-state">${escapeHTML(t("noBookings"))}</td></tr>`;
        return;
    }

    $("bookingTableBody").innerHTML = filtered.map(booking => {
        const date = booking.booking_date
            ? new Date(booking.booking_date).toLocaleDateString("en-IN")
            : "-";

        return `
            <tr>
                <td><strong>${escapeHTML(booking.booking_code)}</strong></td>
                <td>${Number(booking.patient_id)}</td>
                <td>${escapeHTML(date)}</td>
                <td>${(booking.items || []).length}</td>
                <td><strong>${money(booking.total_amount)}</strong></td>
                <td><span class="booking-status">${escapeHTML(booking.status)}</span></td>
            </tr>
        `;
    }).join("");
}

$("bookingSearch").addEventListener("input", renderBookings);
$("refreshBookingsBtn").addEventListener("click", loadBookings);

// ---------------- LOGOUT ----------------

$("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.href = "/login.html";
});

// ---------------- INITIALIZE ----------------

async function initializePage() {
    applyLanguage();

    await Promise.all([
        loadTests(),
        loadBookings()
    ]);

    renderBill();
    updateCreateButton();
}

initializePage();