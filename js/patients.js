
const API_URL = "/api/patients/";
const token = sessionStorage.getItem("smartlab_token");

if (!token) {
    window.location.replace("/login.html");
}

let editingPatientId = null;

const translations = {
    en: {
        title: "Patient Management",
        subtitle: "Register and manage laboratory patients",
        dashboard: "Dashboard", logout: "Logout",
        formTitle: "Register New Patient", editTitle: "Edit Patient",
        name: "Full Name *", mobile: "Mobile Number *",
        age: "Age", gender: "Gender", address: "Address",
        selectGender: "Select Gender",
        male: "Male", female: "Female", other: "Other",
        save: "Save Patient", update: "Update Patient",
        cancel: "Cancel Edit", list: "Patient Records",
        searchPlaceholder: "Search by patient ID, name or mobile",
        search: "Search", refresh: "Refresh",
        code: "Patient ID", actions: "Actions",
        edit: "Edit", deactivate: "Deactivate",
        loading: "Loading patients...",
        noPatients: "No patient records found.",
        saved: "Patient registered successfully.",
        updated: "Patient updated successfully.",
        deactivated: "Patient deactivated successfully.",
        confirmDeactivate: "Are you sure you want to deactivate this patient?",
        error: "Something went wrong. Please try again.",
        session: "Session expired. Please login again.",
        mobileError: "Enter a valid mobile number (10–15 digits).",
        required: "Please enter the patient's name and mobile number."
    },
    hi: {
        title: "मरीज प्रबंधन",
        subtitle: "लैब के मरीजों का रजिस्ट्रेशन और प्रबंधन",
        dashboard: "डैशबोर्ड", logout: "लॉगआउट",
        formTitle: "नया मरीज रजिस्टर करें", editTitle: "मरीज की जानकारी बदलें",
        name: "पूरा नाम *", mobile: "मोबाइल नंबर *",
        age: "उम्र", gender: "लिंग", address: "पता",
        selectGender: "लिंग चुनें",
        male: "पुरुष", female: "महिला", other: "अन्य",
        save: "मरीज सेव करें", update: "जानकारी अपडेट करें",
        cancel: "एडिट रद्द करें", list: "मरीजों का रिकॉर्ड",
        searchPlaceholder: "Patient ID, नाम या मोबाइल से खोजें",
        search: "खोजें", refresh: "रिफ्रेश",
        code: "Patient ID", actions: "कार्य",
        edit: "एडिट", deactivate: "निष्क्रिय करें",
        loading: "मरीजों का रिकॉर्ड लोड हो रहा है...",
        noPatients: "कोई मरीज रिकॉर्ड नहीं मिला।",
        saved: "मरीज का रजिस्ट्रेशन सफल हुआ।",
        updated: "मरीज की जानकारी अपडेट हो गई।",
        deactivated: "मरीज निष्क्रिय कर दिया गया।",
        confirmDeactivate: "क्या आप इस मरीज को निष्क्रिय करना चाहते हैं?",
        error: "कुछ समस्या हुई। दोबारा कोशिश करें।",
        session: "सेशन समाप्त हो गया। दोबारा लॉगिन करें।",
        mobileError: "सही मोबाइल नंबर डालें (10–15 अंक)।",
        required: "मरीज का नाम और मोबाइल नंबर भरना जरूरी है।"
    }
};

const $ = id => document.getElementById(id);

function currentLanguage() {
    return $("languageSelect").value;
}

function tr(key) {
    return translations[currentLanguage()][key] || key;
}

function authHeaders(json = false) {
    const headers = { "Authorization": `Bearer ${token}` };
    if (json) headers["Content-Type"] = "application/json";
    return headers;
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            ...authHeaders(Boolean(options.body)),
            ...(options.headers || {})
        }
    });

    if (response.status === 401) {
        sessionStorage.removeItem("smartlab_token");
        window.location.replace("/login.html");
        throw new Error(tr("session"));
    }

    let result = {};
    try {
        result = await response.json();
    } catch (_) {}

    if (!response.ok) {
        throw new Error(result.detail || tr("error"));
    }

    return result;
}

function setMessage(id, message, isError = false) {
    const element = $(id);
    element.textContent = message;
    element.style.color = isError ? "#c0392b" : "#16845d";
}

function applyLanguage() {
    const t = translations[currentLanguage()];

    $("pageTitle").textContent = t.title;
    $("pageSubtitle").textContent = t.subtitle;
    $("backButton").textContent = t.dashboard;
    $("logoutButton").textContent = t.logout;
    $("formTitle").textContent = editingPatientId ? t.editTitle : t.formTitle;
    $("nameLabel").textContent = t.name;
    $("mobileLabel").textContent = t.mobile;
    $("ageLabel").textContent = t.age;
    $("genderLabel").textContent = t.gender;
    $("addressLabel").textContent = t.address;
    $("saveButton").textContent = editingPatientId ? t.update : t.save;
    $("cancelEditButton").textContent = t.cancel;
    $("listTitle").textContent = t.list;
    $("searchInput").placeholder = t.searchPlaceholder;
    $("searchButton").textContent = t.search;
    $("refreshButton").textContent = t.refresh;
    $("thCode").textContent = t.code;
    $("thName").textContent = t.name.replace(" *", "");
    $("thMobile").textContent = t.mobile.replace(" *", "");
    $("thAge").textContent = t.age;
    $("thGender").textContent = t.gender;
    $("thActions").textContent = t.actions;

    const gender = $("gender");
    gender.options[0].textContent = t.selectGender;
    gender.options[1].textContent = t.male;
    gender.options[2].textContent = t.female;
    gender.options[3].textContent = t.other;

    loadPatients();
}

function clearForm() {
    $("patientForm").reset();
    editingPatientId = null;
    $("formTitle").textContent = tr("formTitle");
    $("saveButton").textContent = tr("save");
    $("cancelEditButton").hidden = true;
    setMessage("formMessage", "");
}

function startEdit(patient) {
    editingPatientId = patient.id;
    $("fullName").value = patient.full_name || "";
    $("mobile").value = patient.mobile || "";
    $("age").value = patient.age ?? "";
    $("gender").value = patient.gender || "";
    $("address").value = patient.address || "";

    $("formTitle").textContent = tr("editTitle");
    $("saveButton").textContent = tr("update");
    $("cancelEditButton").hidden = false;
    setMessage("formMessage", "");

    window.scrollTo({ top: 0, behavior: "smooth" });
}

function addCell(row, value) {
    const cell = document.createElement("td");
    cell.textContent = value ?? "—";
    row.appendChild(cell);
    return cell;
}

async function loadPatients() {
    $("listMessage").textContent = tr("loading");
    $("patientTableBody").replaceChildren();

    try {
        const search = $("searchInput").value.trim();
        const url = new URL(API_URL, window.location.origin);
        if (search) url.searchParams.set("q", search);

        const patients = await apiRequest(url.toString());

        if (!patients.length) {
            $("listMessage").textContent = tr("noPatients");
            return;
        }

        $("listMessage").textContent = "";

        patients.forEach(patient => {
            const row = document.createElement("tr");

            addCell(row, patient.patient_code);
            addCell(row, patient.full_name);
            addCell(row, patient.mobile);
            addCell(row, patient.age ?? "—");

            const genderText = patient.gender
                ? tr(patient.gender.toLowerCase())
                : "—";
            addCell(row, genderText);

            const actions = document.createElement("td");

            const editButton = document.createElement("button");
            editButton.type = "button";
            editButton.className = "patient-btn secondary-btn";
            editButton.textContent = tr("edit");
            editButton.addEventListener("click", () => startEdit(patient));

            const deactivateButton = document.createElement("button");
            deactivateButton.type = "button";
            deactivateButton.className = "patient-btn danger-btn";
            deactivateButton.textContent = tr("deactivate");
            deactivateButton.addEventListener("click", () => deactivatePatient(patient.id));

            actions.append(editButton, deactivateButton);
            row.appendChild(actions);
            $("patientTableBody").appendChild(row);
        });
    } catch (error) {
        setMessage("listMessage", error.message, true);
    }
}

$("patientForm").addEventListener("submit", async event => {
    event.preventDefault();

    const fullName = $("fullName").value.trim();
    const mobile = $("mobile").value.trim();
    const ageValue = $("age").value;

    if (!fullName || !mobile) {
        setMessage("formMessage", tr("required"), true);
        return;
    }

    if (!/^\d{10,15}$/.test(mobile)) {
        setMessage("formMessage", tr("mobileError"), true);
        return;
    }

    const payload = {
        full_name: fullName,
        mobile,
        age: ageValue === "" ? null : Number(ageValue),
        gender: $("gender").value || null,
        address: $("address").value.trim() || null
    };

    $("saveButton").disabled = true;

    try {
        if (editingPatientId) {
            await apiRequest(`${API_URL}${editingPatientId}`, {
                method: "PUT",
                body: JSON.stringify(payload)
            });
            setMessage("formMessage", tr("updated"));
        } else {
            await apiRequest(API_URL, {
                method: "POST",
                body: JSON.stringify(payload)
            });
            setMessage("formMessage", tr("saved"));
        }

        clearForm();
        await loadPatients();
    } catch (error) {
        setMessage("formMessage", error.message, true);
    } finally {
        $("saveButton").disabled = false;
    }
});

async function deactivatePatient(id) {
    if (!confirm(tr("confirmDeactivate"))) return;

    try {
        await apiRequest(`${API_URL}${id}`, { method: "DELETE" });
        setMessage("listMessage", tr("deactivated"));
        await loadPatients();
    } catch (error) {
        setMessage("listMessage", error.message, true);
    }
}

$("searchButton").addEventListener("click", loadPatients);
$("refreshButton").addEventListener("click", () => {
    $("searchInput").value = "";
    loadPatients();
});
$("searchInput").addEventListener("keydown", event => {
    if (event.key === "Enter") loadPatients();
});
$("cancelEditButton").addEventListener("click", clearForm);
$("languageSelect").addEventListener("change", applyLanguage);

$("backButton").addEventListener("click", () => {
    window.location.href = "/index.html";
});

$("logoutButton").addEventListener("click", () => {
    sessionStorage.removeItem("smartlab_token");
    window.location.replace("/login.html");
});

applyLanguage();
