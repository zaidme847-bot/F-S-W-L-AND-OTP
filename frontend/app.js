const $ = (selector) => document.querySelector(selector);
const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* Light and dark theme */
const themeButton = $("#theme");
const isDark = () => document.documentElement.dataset.theme
    ? document.documentElement.dataset.theme === "dark"
    : window.matchMedia("(prefers-color-scheme: dark)").matches;
const nameTheme = () => themeButton.textContent = isDark() ? "Light mode" : "Dark mode";
themeButton.addEventListener("click", () => {
    const theme = isDark() ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try { localStorage.theme = theme; } catch (e) {}
    nameTheme();
});
nameTheme();

/* Upload form */
const form = $("#form");
if (form) {
    const file = $("#resume"), text = $("#resume-text"), drop = $("#drop");
    const showSource = () => {
        const source = form.elements.source.value;
        $("#pane-file").hidden = source !== "file";
        $("#pane-text").hidden = source !== "text";
        file.required = source === "file";
        text.required = source === "text";
    };
    form.querySelectorAll("[name=source]").forEach(r => r.addEventListener("change", showSource));
    showSource();

    file.addEventListener("change", () => {
        const chosen = file.files[0];
        $("#file-name").textContent = chosen ? chosen.name : "Click or drop your resume here";
        drop.classList.toggle("ready", Boolean(chosen));
    });
    ["dragenter", "dragover"].forEach(e => file.addEventListener(e, () => drop.classList.add("over")));
    ["dragleave", "drop"].forEach(e => file.addEventListener(e, () => drop.classList.remove("over")));

    // A made-up person, for trying the site
    $("#sample").addEventListener("click", () => {
        text.value = [
            "Asha Verma", "asha.verma@example.com | +91 00000 00000", "",
            "Education", "BCA, final year", "",
            "Skills", "Python, Flask, SQL, HTML, CSS, JavaScript, Git, Communication, Teamwork", "",
            "Projects", "Library system: built a Flask app used by 200 students.",
            "Attendance tracker: automated reports and reduced manual work by 40%."
        ].join("\n");
        text.focus();
    });

    // A resume sent here from the Create resume page
    try {
        if (sessionStorage.resume) {
            text.value = sessionStorage.resume;
            sessionStorage.removeItem("resume");
            form.elements.source.value = "text";
            showSource();
        }
    } catch (e) {}

    // Coming back with the Back button must not leave the overlay showing
    window.addEventListener("pageshow", () => { $("#loading").hidden = true; showSource(); });
}

/* Results page */
function countUp(el, end) {
    if (calm) return;
    let start;
    const step = (now) => {
        start ??= now;
        const t = Math.min((now - start) / 1200, 1);
        el.textContent = Math.round(end * (1 - (1 - t) ** 3));
        if (t < 1) requestAnimationFrame(step);
    };
    el.textContent = 0;
    requestAnimationFrame(step);
}

document.querySelectorAll("[data-filter]").forEach(button => button.addEventListener("click", () => {
    const show = button.dataset.filter;
    document.querySelectorAll("[data-filter]").forEach(b => b.setAttribute("aria-pressed", b === button));
    document.querySelectorAll(".checks li").forEach(li => li.hidden = show !== "all" && !li.classList.contains(show));
}));

document.querySelectorAll("[data-copy]").forEach(button => button.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = "Copied";
    } catch (e) {
        button.textContent = "Could not copy. Select the words above instead.";
    }
}));

const printButton = $("#print");
if (printButton) printButton.addEventListener("click", () => window.print());

/* Sending the resume to the Python backend and showing the results */
const el = (tag, content, props = {}) => Object.assign(document.createElement(tag), { textContent: content }, props);
const chips = (id, items, empty) => $(id).replaceChildren(...(items.length
    ? items.map((item, i) => { const s = el("span", item); s.style.setProperty("--i", i); return s; })
    : [el("p", empty)]));
const meter = (percent) => {
    const bar = el("div", "", { className: "meter" }), fill = el("i", "");
    fill.style.setProperty("--w", percent + "%");
    bar.append(fill);
    return bar;
};

function showView(results) {
    $("#home").hidden = results;
    $("#results").hidden = !results;
}

function showResults(data, role, advert) {
    const { result, match, writing, job, filename, text } = data;
    showView(true);
    window.scrollTo({ top: 0, behavior: "instant" });
    $("#r-file").textContent = filename;
    const score = $("#r-score");
    score.textContent = result.score;
    countUp(score, result.score);
    $(".ring .value").style.setProperty("--value", result.score);
    $("#r-verdict").textContent = result.verdict;
    $("#r-counts").textContent = `${result.words} words, ${result.skill_count} skills found`;
    $(".checks").replaceChildren(...result.checks.map(([label, ok], i) => {
        const li = el("li", "", { className: ok ? "yes" : "no" });
        li.style.setProperty("--i", i);
        li.append(el("span", ok ? "Passed:" : "To fix:", { className: "sr" }), " " + label);
        return li;
    }));
    document.querySelectorAll("[data-filter]").forEach(b => b.setAttribute("aria-pressed", b.dataset.filter === "all"));
    $(".tips").replaceChildren(...(result.tips.length ? result.tips : ["All checks passed."]).map(t => el("li", t)));

    $("#r-role").textContent = `${match.name}: ${match.percent}% match`;
    $("#r-meter").replaceChildren(meter(match.percent));
    chips("#r-have", match.have, "None yet.");
    chips("#r-missing", match.missing, "Nothing missing.");
    const copy = $("[data-copy]");
    copy.hidden = !match.missing.length;
    copy.dataset.copy = match.missing.join(", ");
    copy.textContent = "Copy missing list";
    $(".compare").replaceChildren(...data.roles_compared.map(m => {
            const li = el("li", "", { className: m.name === role ? "chosen" : "" });
            li.append(el("span", m.name), el("b", m.percent + "%"), meter(m.percent));
            return li;
        }));

    $("#r-job").hidden = !advert;
    if (advert) {
        $("#r-job-title").textContent = job.total ? `Job advert: ${job.percent}% match` : "No skills from our list were found in that advert";
        $("#r-job-body").hidden = !job.total;
        $("#r-job-meter").replaceChildren(meter(job.percent));
        chips("#r-job-have", job.have, "None yet.");
        chips("#r-job-missing", job.missing, "Nothing missing.");
    }

    chips("#r-verbs", writing.verbs, "None found. Start points with words like built, improved or led.");
    $("#r-numbers").textContent = writing.numbers ? `${writing.numbers} found.`
        : 'None found. Show results, for example "cut load time by 30%".';
    $("#r-skills").replaceChildren(...(Object.keys(result.skills).length ? Object.entries(result.skills).flatMap(([group, items]) => {
        const box = el("div", "", { className: "chips" });
        items.forEach((s, i) => { const c = el("span", s); c.style.setProperty("--i", i); box.append(c); });
        return [el("h3", group), box];
    }) : [el("p", "No skills from our list were found.")]));
    $("#r-text").value = text;
}

const fail = (message) => {
    const box = $("#error");
    box.textContent = message;
    box.hidden = false;
    box.scrollIntoView({ block: "center" });
};

$("#form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.target;
    $("#error").hidden = true;
    $("#loading").hidden = false;
    try {
        const response = await fetch("/api/analyze", { method: "POST", body: new FormData(form) })
            .catch(() => { throw new Error("Cannot reach the server. Check that app.py is running."); });
        const data = await response.json()
            .catch(() => { throw new Error("The server had a problem. Check the terminal for details."); });
        if (response.status === 401) return location.assign("/login");
        if (!response.ok) throw new Error(data.error);
        showResults(data, form.elements.role.value, form.elements.advert.value.trim());
    } catch (e) {
        fail(e.message);
    } finally {
        $("#loading").hidden = true;
    }
});

async function loadRoles() {
    try {
        const { roles } = await (await fetch("/api/roles")).json();
        roles.forEach((role, i) => {
            const label = el("label", "");
            label.append(el("input", "", { type: "radio", name: "role", value: role, checked: i === 0 }), el("span", role));
            $(".roles").append(label);
        });
    } catch (e) {
        fail("Could not load job roles. Start app.py and open http://127.0.0.1:5000");
    }
}
loadRoles();

/* Number of registered members */
async function loadMembers() {
    try {
        const response = await fetch("/api/members");
        if (!response.ok) return;
        const { count } = await response.json();
        $("#member-count").textContent = count;
        $("#member-label").textContent = count === 1 ? "registered member" : "registered members";
        $("#members").hidden = false;
    } catch (e) {} // The rest of the page works without the count
}
// Runs on every visit, including coming back with the Back button
window.addEventListener("pageshow", loadMembers);

$("#logout").addEventListener("click", async () => {
    await fetch("/api/logout", { method: "POST" });
    location.href = "/login";
});

// Menu links and "Check another" go back to the home view
document.querySelectorAll('a[href^="#"]').forEach(a => a.addEventListener("click", (e) => {
    e.preventDefault();
    showView(false);
    const target = a.getAttribute("href").slice(1);
    if (target) document.getElementById(target).scrollIntoView();
    else window.scrollTo(0, 0);
}));
