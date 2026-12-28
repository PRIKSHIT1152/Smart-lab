
const switchToLabAdmin = document.getElementById("switchToLabAdmin");
if (switchToLabAdmin) {
    switchToLabAdmin.addEventListener("click", () => {
        sessionStorage.removeItem("smartlab_super_admin_token");
        sessionStorage.removeItem("smartlab_token");
    });
}

﻿const loginForm = document.getElementById("superAdminLoginForm");
const loginButton = document.getElementById("loginButton");
const loginButtonText = document.getElementById("loginButtonText");
const loginMessage = document.getElementById("loginMessage");
const passwordInput = document.getElementById("password");
const togglePassword = document.getElementById("togglePassword");
const languageToggle = document.getElementById("languageToggle");

const TOKEN_KEY = "smartlab_super_admin_token";

document.getElementById("currentYear").textContent =
    new Date().getFullYear();

const translations = {
    en: {
        eyebrow: "CENTRAL ADMINISTRATION",
        title: "Welcome back",
        subtitle: "Sign in to manage your Smart Lab network.",
        username: "Username",
        usernamePlaceholder: "Enter Super Admin username",
        password: "Password",
        passwordPlaceholder: "Enter your password",
        button: "Sign In Securely",
        access: "Authorised access only",
        help: "This portal is reserved for Smart Lab Super Administrators.",
        show: "Show",
        hide: "Hide",
        language: "हिन्दी",
        required: "Please enter your username and password.",
        invalid: "Login failed. Check your username and password.",
        forbidden: "This account does not have Super Admin access.",
        network: "Unable to connect to Smart Lab. Check that the server is running.",
        checking: "Verifying account...",
        signing: "Signing in..."
    },
    hi: {
        eyebrow: "केंद्रीय प्रशासन",
        title: "वापसी पर स्वागत है",
        subtitle: "अपने Smart Lab नेटवर्क को manage करने के लिए login करें।",
        username: "यूज़रनेम",
        usernamePlaceholder: "Super Admin यूज़रनेम दर्ज करें",
        password: "पासवर्ड",
        passwordPlaceholder: "अपना पासवर्ड दर्ज करें",
        button: "सुरक्षित लॉगिन करें",
        access: "केवल अधिकृत उपयोगकर्ता",
        help: "यह पोर्टल केवल Smart Lab Super Admin के लिए है।",
        show: "दिखाएँ",
        hide: "छिपाएँ",
        language: "English",
        required: "कृपया यूज़रनेम और पासवर्ड दर्ज करें।",
        invalid: "लॉगिन असफल। यूज़रनेम और पासवर्ड जाँचें।",
        forbidden: "इस account को Super Admin की अनुमति नहीं है।",
        network: "Smart Lab से connection नहीं हो पा रहा। Server चालू है या नहीं जाँचें।",
        checking: "Account verify हो रहा है...",
        signing: "लॉगिन हो रहा है..."
    }
};

let currentLanguage = "en";

function showMessage(message, type = "error") {
    loginMessage.textContent = message;
    loginMessage.className = `login-message ${type}`;
}

function applyLanguage() {
    const t = translations[currentLanguage];

    document.getElementById("eyebrow").textContent = t.eyebrow;
    document.getElementById("loginTitle").textContent = t.title;
    document.getElementById("loginSubtitle").textContent = t.subtitle;
    document.getElementById("usernameLabel").textContent = t.username;
    document.getElementById("passwordLabel").textContent = t.password;
    document.getElementById("username").placeholder = t.usernamePlaceholder;
    passwordInput.placeholder = t.passwordPlaceholder;
    loginButtonText.textContent = t.button;
    document.getElementById("accessText").textContent = t.access;
    document.getElementById("helpText").textContent = t.help;
    languageToggle.textContent = t.language;
    togglePassword.textContent =
        passwordInput.type === "password" ? t.show : t.hide;
}

languageToggle.addEventListener("click", () => {
    currentLanguage = currentLanguage === "en" ? "hi" : "en";
    applyLanguage();
    showMessage("");
});

togglePassword.addEventListener("click", () => {
    passwordInput.type =
        passwordInput.type === "password" ? "text" : "password";

    applyLanguage();
});

async function verifySavedSession() {
    const token = sessionStorage.getItem(TOKEN_KEY);
    if (!token) return;

    try {
        const response = await fetch("/api/auth/me", {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });

        if (!response.ok) {
            sessionStorage.removeItem(TOKEN_KEY);
            return;
        }

        const user = await response.json();

        if (user.role === "super_admin" && user.lab_id === null) {
            window.location.replace("/super-admin-dashboard.html");
        } else {
            sessionStorage.removeItem(TOKEN_KEY);
        }
    } catch {
        sessionStorage.removeItem(TOKEN_KEY);
    }
}

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showMessage("");

    const username = document.getElementById("username").value.trim();
    const password = passwordInput.value;

    if (!username || !password) {
        showMessage(translations[currentLanguage].required);
        return;
    }

    const originalButtonText = translations[currentLanguage].button;
    loginButton.disabled = true;
    loginButtonText.textContent = translations[currentLanguage].signing;

    const formData = new URLSearchParams();
    formData.append("username", username);
    formData.append("password", password);

    try {
        const response = await fetch("/api/auth/super-admin/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData.toString()
        });

        const result = await response.json().catch(() => ({}));

        if (!response.ok || !result.access_token) {
            throw new Error(
                response.status === 403
                    ? translations[currentLanguage].forbidden
                    : translations[currentLanguage].invalid
            );
        }

        const token = result.access_token;

        const profileResponse = await fetch("/api/auth/me", {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });

        if (!profileResponse.ok) {
            throw new Error(translations[currentLanguage].forbidden);
        }

        const user = await profileResponse.json();

        if (user.role !== "super_admin" || user.lab_id !== null) {
            throw new Error(translations[currentLanguage].forbidden);
        }

        sessionStorage.setItem(TOKEN_KEY, token);
        showMessage("Login successful. Opening dashboard...", "success");

        window.location.replace("/super-admin-dashboard.html");

    } catch (error) {
        showMessage(
            error.message || translations[currentLanguage].network
        );
        passwordInput.value = "";
    } finally {
        loginButton.disabled = false;
        loginButtonText.textContent = originalButtonText;
    }
});

applyLanguage();
verifySavedSession();
