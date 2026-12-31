"""Simple rule-based resume checks (keyword matching, not a trained AI model)."""
import re

SKILLS = {
    "Programming": ["Python", "Java", "C", "C++", "C#", "JavaScript", "TypeScript", "PHP", "Kotlin"],
    "Web": ["HTML", "CSS", "Bootstrap", "React", "Angular", "Node.js", "Flask", "Django"],
    "Data": ["SQL", "MySQL", "MongoDB", "Excel", "Power BI", "Tableau", "Pandas",
             "NumPy", "Machine Learning", "Data Analysis"],
    "Tools": ["Git", "GitHub", "Linux", "Docker", "AWS", "Azure", "Figma"],
    "Soft skills": ["Communication", "Teamwork", "Leadership", "Problem Solving", "Time Management"],
}

SECTIONS = {
    "Education": ["education", "academic qualification", "qualifications"],
    "Skills": ["skills", "technical skills"],
    "Projects": ["projects", "project"],
    "Experience": ["experience", "internship", "internships", "employment"],
}


def has_word(word, text):
    # Custom boundaries so "C" does not match inside "C++" or "C#"
    pattern = r"(?<![\w+#])" + re.escape(word) + r"(?![\w+#])"
    flags = 0 if word == "C" else re.IGNORECASE
    return re.search(pattern, text, flags) is not None


def has_heading(names, text):
    # A heading is a short line that contains one of the names
    for line in text.lower().splitlines():
        if len(line.split()) <= 4 and any(has_word(n, line) for n in names):
            return True
    return False


def analyze(text):
    found = {group: [s for s in items if has_word(s, text)] for group, items in SKILLS.items()}
    found = {group: items for group, items in found.items() if items}
    skill_count = sum(len(items) for items in found.values())
    words = len(text.split())

    checks = [  # (label, passed, points, tip)
        ("Email address", bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)), 8,
         "Add a professional email address at the top."),
        ("Phone number", bool(re.search(r"(?:\+?\d[\s()-]*){10,13}", text)), 7,
         "Add a phone number so recruiters can reach you."),
        ("LinkedIn or GitHub link", bool(re.search(r"linkedin\.com|github\.com", text, re.I)), 10,
         "Add your LinkedIn or GitHub link."),
    ]
    for name, aliases in SECTIONS.items():
        checks.append((f"{name} section", has_heading(aliases, text), 10,
                       f"Add a clear '{name}' heading."))
    checks.append(("Good length (250 to 900 words)", 250 <= words <= 900, 10,
                   "Keep the resume between about 250 and 900 words."))

    score = sum(points for _, ok, points, _ in checks if ok)
    score += min(skill_count, 10) * 25 // 10  # up to 25 points for skills

    tips = [tip for _, ok, _, tip in checks if not ok]
    if skill_count < 10:
        tips.append("List more of the skills you really have, especially those in the job advert.")

    if score >= 75:
        verdict = "Strong resume"
    elif score >= 50:
        verdict = "Good start"
    else:
        verdict = "Needs work"

    return {"score": score, "verdict": verdict, "words": words, "skills": found,
            "skill_count": skill_count, "tips": tips,
            "checks": [(label, ok) for label, ok, _, _ in checks]}


# Each requirement lists the words that satisfy it; any one of them is enough
ROLES = {
    "Python Developer": {
        "Python": ["Python"],
        "Flask or Django": ["Flask", "Django", "FastAPI"],
        "SQL database": ["SQL", "MySQL", "PostgreSQL", "SQLite"],
        "REST API": ["REST API", "REST APIs", "RESTful"],
        "Git": ["Git", "GitHub"],
        "Data libraries": ["Pandas", "NumPy"],
        "Testing": ["pytest", "unittest", "unit testing"],
    },
    "Full Stack Developer": {
        "HTML": ["HTML", "HTML5"],
        "CSS": ["CSS", "CSS3", "Bootstrap", "Tailwind"],
        "JavaScript": ["JavaScript", "TypeScript"],
        "Frontend framework": ["React", "Angular", "Vue"],
        "Backend framework": ["Node.js", "Express", "Flask", "Django", "Spring Boot", "Laravel"],
        "Database": ["SQL", "MySQL", "PostgreSQL", "SQLite", "MongoDB"],
        "REST API": ["REST API", "REST APIs", "RESTful"],
        "Git": ["Git", "GitHub"],
    },
    "Frontend Developer": {
        "HTML": ["HTML", "HTML5"],
        "CSS": ["CSS", "CSS3"],
        "JavaScript": ["JavaScript", "TypeScript"],
        "Frontend framework": ["React", "Angular", "Vue"],
        "CSS framework": ["Bootstrap", "Tailwind"],
        "Design tool": ["Figma"],
        "Git": ["Git", "GitHub"],
    },
    "Java Developer": {
        "Java": ["Java"],
        "Spring": ["Spring", "Spring Boot"],
        "SQL database": ["SQL", "MySQL", "PostgreSQL", "Oracle"],
        "REST API": ["REST API", "REST APIs", "RESTful"],
        "Testing": ["JUnit", "unit testing"],
        "Git": ["Git", "GitHub"],
    },
    "Data Analyst": {
        "SQL": ["SQL", "MySQL", "PostgreSQL"],
        "Excel": ["Excel"],
        "Python or R": ["Python", "R programming"],
        "Dashboards": ["Power BI", "Tableau"],
        "Data libraries": ["Pandas", "NumPy"],
        "Data analysis": ["Data Analysis", "Data Analytics"],
        "Statistics": ["Statistics"],
    },
    "DevOps Engineer": {
        "Linux": ["Linux"],
        "Containers": ["Docker", "Kubernetes"],
        "Cloud": ["AWS", "Azure", "Google Cloud"],
        "CI/CD": ["CI/CD", "Jenkins", "GitHub Actions"],
        "Scripting": ["Python", "Bash", "Shell scripting"],
        "Git": ["Git", "GitHub"],
    },
}


ACTION_VERBS = ["achieved", "analyzed", "automated", "built", "created", "designed", "developed",
                "implemented", "improved", "increased", "launched", "led", "managed",
                "optimized", "organized", "reduced", "solved", "tested"]


def writing_checks(text):
    """Extra writing advice. It does not change the score."""
    verbs = [v for v in ACTION_VERBS if has_word(v, text)]
    # Percentages and counts such as "30%" or "200 users" show measurable results
    numbers = re.findall(
        r"\d+(?:\.\d+)?\s*%|\b\d+\+?\s+(?:users|students|members|clients|projects|records|hours|days|people)\b",
        text, re.IGNORECASE)
    return {"verbs": verbs, "numbers": len(numbers)}


def match_job(advert, text):
    """Compare the resume with the skills from our lists that a job advert mentions."""
    words = {s for items in SKILLS.values() for s in items}
    words |= {w for needs in ROLES.values() for group in needs.values() for w in group}
    wanted = sorted((w for w in words if has_word(w, advert)), key=str.lower)
    text = without_github_links(text)
    have = [w for w in wanted if has_word(w, text)]
    missing = [w for w in wanted if w not in have]
    percent = round(100 * len(have) / len(wanted)) if wanted else 0
    return {"percent": percent, "have": have, "missing": missing, "total": len(wanted)}


def without_github_links(text):
    # "github.com/name" is a profile link, so it does not count as knowing Git
    return re.sub(r"\S*github\.com\S*", " ", text, flags=re.I)


def compare_roles(text):
    return sorted((match_role(role, text) for role in ROLES),
                  key=lambda m: m["percent"], reverse=True)


def match_role(role, text):
    text = without_github_links(text)
    needs = ROLES[role]
    have = [name for name, words in needs.items() if any(has_word(w, text) for w in words)]
    missing = [name for name in needs if name not in have]
    return {"name": role, "percent": round(100 * len(have) / len(needs)),
            "have": have, "missing": missing}
