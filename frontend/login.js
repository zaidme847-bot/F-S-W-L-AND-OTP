const $ = (selector) => document.querySelector(selector);
const form = $("#auth");

// The four screens of this page
const MODES = {
    login:  { heading: "Log in", button: "Log in", url: "/api/login", question: "New here?", other: "Create an account" },
    signup: { heading: "Create your account", button: "Create account", url: "/api/signup", question: "Already have an account?", other: "Log in" },
    forgot: { heading: "Forgot password", button: "Send OTP", url: "/api/forgot", question: "Remembered it?", other: "Log in" },
    reset:  { heading: "Set a new password", button: "Change password", url: "/api/reset", question: "No OTP?", other: "Back to log in" },
};
let mode = "login";

function show(id, text) {
    $(id).textContent = text;
    $(id).hidden = !text;
}

function setMode(next) {
    mode = next;
    const m = MODES[mode];
    $("#heading").textContent = m.heading;
    $("#submit").textContent = m.button;
    $("#question").textContent = m.question;
    $("#switch").textContent = m.other;
    $("#name-row").hidden = mode !== "signup";
    $("#otp-row").hidden = mode !== "reset";
    $("#password-row").hidden = mode === "forgot";
    $("#forgot").hidden = mode !== "login";
    form.login.readOnly = mode === "reset";
    form.password.value = form.otp.value = "";
    $("#password-label").textContent = mode === "reset" ? "New password" : "Password";
    form.password.autocomplete = mode === "login" ? "current-password" : "new-password";
    form.password.placeholder = mode === "login" ? "" : "At least 8 characters";
    show("#error", "");
    show("#success", "");
}

$("#switch").addEventListener("click", () => setMode(mode === "login" ? "signup" : "login"));
$("#forgot").addEventListener("click", () => setMode("forgot"));
$("#show").addEventListener("change", (e) => form.password.type = e.target.checked ? "text" : "password");

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    show("#error", "");
    show("#success", "");
    $("#submit").disabled = true;
    try {
        const response = await fetch(MODES[mode].url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(Object.fromEntries(new FormData(form))),
        }).catch(() => { throw new Error("Cannot reach the server. Check that app.py is running."); });
        const data = await response.json()
            .catch(() => { throw new Error("The server had a problem. Check the terminal."); });
        if (!response.ok) throw new Error(data.error);

        if (mode === "forgot" || mode === "reset") {
            setMode(mode === "forgot" ? "reset" : "login");
            show("#success", data.message);
        } else {
            show("#success", mode === "login" ? "Login successful!" : "Account created successfully!");
            setTimeout(() => location.href = "/", 1500);
            return;  // keep the button disabled until the page changes
        }
    } catch (e) {
        show("#error", e.message);
    }
    $("#submit").disabled = false;
});
