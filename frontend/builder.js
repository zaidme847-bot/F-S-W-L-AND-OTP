const $ = (selector) => document.querySelector(selector);
const form = $("#builder");
const SECTIONS = ["Summary", "Education", "Skills", "Projects", "Experience", "Certifications"];

const value = (name) => form.elements[name].value.trim();
const lines = (name) => value(name).split("\n").map(line => line.trim()).filter(Boolean);
// textContent keeps whatever is typed as plain text, never HTML
const el = (tag, content) => Object.assign(document.createElement(tag), { textContent: content });
const contact = () => ["email", "phone", "links"].map(value).filter(Boolean).join(" | ");

function draw() {
    const parts = [el("h1", value("name") || "Your name")];
    if (value("title")) parts.push(el("p", value("title")));
    if (contact()) parts.push(el("p", contact()));
    SECTIONS.forEach(heading => {
        const items = lines(heading.toLowerCase());
        if (!items.length) return;
        parts.push(el("h2", heading));
        if (heading === "Summary" || heading === "Skills") {
            parts.push(...items.map(item => el("p", item)));
        } else {
            const list = el("ul", "");
            list.append(...items.map(item => el("li", item)));
            parts.push(list);
        }
    });
    $("#preview").replaceChildren(...parts);
}

// The same resume as plain text, for the analyzer
function asText() {
    const text = ["name", "title"].map(value).filter(Boolean);
    text.push(contact());
    SECTIONS.forEach(heading => {
        const items = lines(heading.toLowerCase());
        if (items.length) text.push("", heading, ...items);
    });
    return text.join("\n").trim();
}

function ready() {
    $("#error").hidden = Boolean(value("name"));
    if (value("name")) return true;
    $("#error").textContent = "Please enter your name first.";
    form.elements.name.focus();
    return false;
}

form.addEventListener("input", draw);
form.addEventListener("submit", (event) => event.preventDefault());
$("#save").addEventListener("click", () => { if (ready()) window.print(); });
$("#check").addEventListener("click", () => {
    if (!ready()) return;
    // Passed to the home page once, then removed there
    try {
        sessionStorage.resume = asText();
        location.href = "/#upload";
    } catch (e) {
        $("#error").textContent = "Your browser blocked this. Save the PDF and upload it instead.";
        $("#error").hidden = false;
    }
});
draw();
