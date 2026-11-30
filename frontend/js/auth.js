
const API_URL = "https://ai-resume-screening-gj82.onrender.com";

document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // LOGIN
    // =====================================

    const loginForm = document.getElementById("loginForm");

    if (loginForm) {

        loginForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const message = document.getElementById("loginMessage");
            const button = document.getElementById("loginBtn");

            button.disabled = true;
            button.textContent = "Logging in...";

            try {

                const response = await fetch(`${API_URL}/api/auth/login`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        email: email,
                        password: password
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.detail || "Login failed.");
                }

                // Store authentication token.
                localStorage.setItem("access_token", data.access_token);

                // Store basic user information.
                localStorage.setItem(
                    "user",
                    JSON.stringify(data.user)
                );

                message.className = "alert alert-success";
                message.textContent = "Login successful! Redirecting...";
                message.classList.remove("d-none");

                window.location.href = "index.html";

            } catch (error) {

                message.className = "alert alert-danger";
                message.textContent = error.message;
                message.classList.remove("d-none");

            } finally {

                button.disabled = false;
                button.textContent = "Login";

            }

        });

    }


    // =====================================
    // REGISTRATION
    // =====================================

    const registerForm = document.getElementById("registerForm");

    if (registerForm) {

        registerForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            const fullName = document.getElementById("fullName").value.trim();
            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const confirmPassword =
                document.getElementById("confirmPassword").value;

            const message = document.getElementById("registerMessage");
            const button = document.getElementById("registerBtn");

            if (password !== confirmPassword) {

                message.className = "alert alert-danger";
                message.textContent = "Passwords do not match.";
                message.classList.remove("d-none");

                return;
            }

            button.disabled = true;
            button.textContent = "Creating account...";

            try {

                const response = await fetch(`${API_URL}/api/auth/register`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        full_name: fullName,
                        email: email,
                        password: password
                    })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.detail || "Registration failed.");
                }

                message.className = "alert alert-success";
                message.textContent =
                    "Registration successful! Please log in.";

                message.classList.remove("d-none");

                registerForm.reset();

                setTimeout(function () {
                    window.location.href = "login.html";
                }, 1500);

            } catch (error) {

                message.className = "alert alert-danger";
                message.textContent = error.message;
                message.classList.remove("d-none");

            } finally {

                button.disabled = false;
                button.textContent = "Create Account";

            }

        });

    }

});
