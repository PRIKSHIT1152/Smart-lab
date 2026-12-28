
const switchToSuperAdmin = document.getElementById("switchToSuperAdmin");
if (switchToSuperAdmin) {
    switchToSuperAdmin.addEventListener("click", () => {
        sessionStorage.removeItem("smartlab_token");
        sessionStorage.removeItem("smartlab_super_admin_token");
    });
}


const loginForm = document.getElementById("loginForm");

loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;
    const message = document.getElementById("loginMessage");
    const button = document.getElementById("loginButton");

    button.disabled = true;
    button.textContent = "Please wait...";
    message.textContent = "";

    try {
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);

        const response = await fetch("/api/auth/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/x-www-form-urlencoded"
            },
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Login failed");
        }

        sessionStorage.setItem("smartlab_token", result.access_token);

        window.location.href = "/index.html";

    } catch (error) {
        message.textContent = error.message;
    } finally {
        button.disabled = false;
        button.textContent = "Login";
    }
});
