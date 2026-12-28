
const API = "/api/tests/";
const token = sessionStorage.getItem("smartlab_token");

const $ = (id) => document.getElementById(id);

let allTests = [];
let currentLanguage = "en";

if (!token) {
    window.location.href = "/login.html";
}

function authHeaders(json = false) {
    const headers = { Authorization: `Bearer ${token}` };
    if (json) headers["Content-Type"] = "application/json";
    return headers;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;",
        '"': "&quot;", "'": "&#039;"
    })[char]);
}

function showMessage(message, isError = false) {
    const box = $("messageBox");
    box.textContent = message;
    box.className = isError ? "tm-message error" : "tm-message";
    box.hidden = false;
    window.scrollTo({ top: 0, behavior: "smooth" });
    setTimeout(() => box.hidden = true, 4500);
}

function text(en, hi) {
    return currentLanguage === "hi" ? hi : en;
}

function applyLanguage() {
    currentLanguage = $("languageSelect").value;

    document.querySelectorAll("[data-en]").forEach(element => {
        element.textContent = element.dataset[currentLanguage];
    });

    document.querySelectorAll("[data-placeholder-en]").forEach(element => {
        element.placeholder = element.dataset[`placeholder${currentLanguage === "hi" ? "Hi" : "En"}`];
    });

    $("addParameterBtn").textContent = currentLanguage === "hi"
        ? "+ पैरामीटर जोड़ें" : "+ Add Parameter";

    $("cancelModalBtn").textContent = text("Cancel", "रद्द करें");
    $("saveTestBtn").textContent = text("Save Test", "टेस्ट सेव करें");

    renderTests();
}

async function loadTests() {
    $("testsTableBody").innerHTML =
        `<tr><td colspan="8" class="tm-empty">${text("Loading...", "लोड हो रहा है...")}</td></tr>`;

    try {
        const response = await fetch(API, {
            headers: authHeaders()
        });

        if (response.status === 401) {
            sessionStorage.removeItem("smartlab_token");
            window.location.href = "/login.html";
            return;
        }

        if (!response.ok) throw new Error(`Server error: ${response.status}`);

        allTests = await response.json();
        renderTests();
    } catch (error) {
        $("testsTableBody").innerHTML =
            `<tr><td colspan="8" class="tm-empty">${text("Could not load tests.", "टेस्ट लोड नहीं हो पाए।")}</td></tr>`;
        showMessage(error.message, true);
    }
}

function renderTests() {
    const query = $("searchInput").value.trim().toLowerCase();
    const type = $("typeFilter").value;

    const filtered = allTests.filter(test => {
        const matchesSearch =
            (test.test_name || "").toLowerCase().includes(query) ||
            (test.test_code || "").toLowerCase().includes(query) ||
            (test.category || "").toLowerCase().includes(query);

        return matchesSearch && (!type || test.test_type === type);
    });

    $("totalTests").textContent = allTests.length;
    $("individualTests").textContent =
        allTests.filter(t => t.test_type === "individual").length;
    $("profileTests").textContent =
        allTests.filter(t => t.test_type === "profile").length;

    if (!filtered.length) {
        $("testsTableBody").innerHTML =
            `<tr><td colspan="8" class="tm-empty">${text("No tests found.", "कोई टेस्ट नहीं मिला।")}</td></tr>`;
        return;
    }

    $("testsTableBody").innerHTML = filtered.map(test => `
        <tr>
            <td><strong>${escapeHTML(test.test_code)}</strong></td>
            <td>${escapeHTML(test.test_name)}</td>
            <td><span class="tm-type">${test.test_type === "profile" ? "Profile" : "Individual"}</span></td>
            <td>${escapeHTML(test.category)}</td>
            <td>${escapeHTML(test.sample_type)}</td>
            <td>₹${Number(test.price).toFixed(2)}</td>
            <td>${(test.parameters || []).length}</td>
            <td>
                <button class="tm-action-btn" data-action="edit" data-id="${test.id}">
                    ${text("Edit", "एडिट")}
                </button>
                <button class="tm-action-btn delete" data-action="delete" data-id="${test.id}">
                    ${text("Deactivate", "बंद करें")}
                </button>
            </td>
        </tr>
    `).join("");
}

function addParameterRow(parameter = {}) {
    const tbody = $("parametersBody");
    const row = document.createElement("tr");

    row.innerHTML = `
        <td><input class="p-code" maxlength="30" placeholder="HB" value="${escapeHTML(parameter.parameter_code || "")}" required></td>
        <td><input class="p-name" maxlength="120" placeholder="Hemoglobin" value="${escapeHTML(parameter.parameter_name || "")}" required></td>
        <td><input class="p-unit" maxlength="40" placeholder="g/dL" value="${escapeHTML(parameter.unit || "")}"></td>
        <td><input class="p-range" maxlength="150" placeholder="Validated range" value="${escapeHTML(parameter.reference_range || "")}"></td>
        <td><input class="p-order" type="number" min="0" value="${parameter.sort_order ?? tbody.children.length + 1}"></td>
        <td><button type="button" class="remove-param">×</button></td>
    `;

    row.querySelector(".remove-param").addEventListener("click", () => row.remove());
    tbody.appendChild(row);
}

function getParameters() {
    return [...$("parametersBody").querySelectorAll("tr")].map(row => ({
        parameter_code: row.querySelector(".p-code").value.trim().toUpperCase(),
        parameter_name: row.querySelector(".p-name").value.trim(),
        unit: row.querySelector(".p-unit").value.trim() || null,
        reference_range: row.querySelector(".p-range").value.trim() || null,
        sort_order: Number(row.querySelector(".p-order").value || 0)
    }));
}

function openModal(test = null) {
    $("testForm").reset();
    $("parametersBody").innerHTML = "";
    $("testId").value = test?.id || "";

    $("modalTitle").textContent = test
        ? text("Edit Test", "टेस्ट एडिट करें")
        : text("Add New Test", "नया टेस्ट जोड़ें");

    $("testCode").value = test?.test_code || "";
    $("testName").value = test?.test_name || "";
    $("testType").value = test?.test_type || "individual";
    $("testCategory").value = test?.category || "";
    $("sampleType").value = test?.sample_type || "";
    $("testPrice").value = test?.price ?? 0;
    $("testDescription").value = test?.description || "";

    if (test?.parameters?.length) {
        test.parameters.forEach(addParameterRow);
    } else {
        addParameterRow();
    }

    $("testModal").hidden = false;
}

function closeModal() {
    $("testModal").hidden = true;
}

async function saveTest(event) {
    event.preventDefault();

    const parameters = getParameters();
    const testType = $("testType").value;

    if (!parameters.length) {
        showMessage(text("Add at least one parameter.", "कम से कम एक पैरामीटर जोड़ें।"), true);
        return;
    }

    if (testType === "individual" && parameters.length !== 1) {
        showMessage(text(
            "An individual test must have exactly one parameter.",
            "Individual टेस्ट में केवल एक पैरामीटर होना चाहिए।"
        ), true);
        return;
    }

    const payload = {
        test_code: $("testCode").value.trim().toUpperCase(),
        test_name: $("testName").value.trim(),
        test_type: testType,
        category: $("testCategory").value.trim(),
        sample_type: $("sampleType").value.trim(),
        price: Number($("testPrice").value),
        description: $("testDescription").value.trim() || null,
        parameters
    };

    const id = $("testId").value;
    const url = id ? `${API}${id}` : API;
    const method = id ? "PUT" : "POST";

    $("saveTestBtn").disabled = true;
    $("saveTestBtn").textContent = text("Saving...", "सेव हो रहा है...");

    try {
        const response = await fetch(url, {
            method,
            headers: authHeaders(true),
            body: JSON.stringify(payload)
        });

        const result = await response.json().catch(() => ({}));

        if (response.status === 401) {
            sessionStorage.removeItem("smartlab_token");
            window.location.href = "/login.html";
            return;
        }

        if (!response.ok) {
            const detail = Array.isArray(result.detail)
                ? result.detail.map(item => item.msg).join(", ")
                : result.detail || "Unable to save test.";
            throw new Error(detail);
        }

        closeModal();
        showMessage(id
            ? text("Test updated successfully.", "टेस्ट अपडेट हो गया।")
            : text("Test created successfully.", "टेस्ट सफलतापूर्वक सेव हो गया।"));

        await loadTests();
    } catch (error) {
        showMessage(error.message, true);
    } finally {
        $("saveTestBtn").disabled = false;
        $("saveTestBtn").textContent = text("Save Test", "टेस्ट सेव करें");
    }
}

async function editTest(id) {
    try {
        const response = await fetch(`${API}${id}`, {
            headers: authHeaders()
        });

        if (!response.ok) throw new Error("Could not open test details.");

        const test = await response.json();
        openModal(test);
    } catch (error) {
        showMessage(error.message, true);
    }
}

async function deactivateTest(id) {
    const confirmed = confirm(text(
        "Are you sure you want to deactivate this test?",
        "क्या आप इस टेस्ट को बंद करना चाहते हैं?"
    ));

    if (!confirmed) return;

    try {
        const response = await fetch(`${API}${id}`, {
            method: "DELETE",
            headers: authHeaders()
        });

        if (!response.ok) {
            const result = await response.json().catch(() => ({}));
            throw new Error(result.detail || "Could not deactivate test.");
        }

        showMessage(text("Test deactivated.", "टेस्ट बंद कर दिया गया।"));
        await loadTests();
    } catch (error) {
        showMessage(error.message, true);
    }
}

// Event listeners
$("addTestBtn").addEventListener("click", () => openModal());
$("closeModalBtn").addEventListener("click", closeModal);
$("cancelModalBtn").addEventListener("click", closeModal);
$("addParameterBtn").addEventListener("click", () => addParameterRow());
$("testForm").addEventListener("submit", saveTest);
$("searchInput").addEventListener("input", renderTests);
$("typeFilter").addEventListener("change", renderTests);
$("languageSelect").addEventListener("change", applyLanguage);

$("testsTableBody").addEventListener("click", event => {
    const button = event.target.closest("button[data-action]");
    if (!button) return;

    const id = Number(button.dataset.id);
    if (button.dataset.action === "edit") editTest(id);
    if (button.dataset.action === "delete") deactivateTest(id);
});

$("logoutBtn").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.href = "/login.html";
});

applyLanguage();
loadTests();