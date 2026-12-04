"""Rule-based checks that mirror what an ATS parser and a recruiter look for.

They run on every resume, next to the Gemini review, and are shown as a
pass / warning / fail list. If Gemini cannot be reached they are also used to
build a basic report, so the site keeps working, clearly labelled.
"""
import re
from collections import Counter

from .resume import EMAIL_RE, LINK_RE, PHONE_RE

WEIGHTS = {"keywords": 0.30, "formatting": 0.20, "experience": 0.25, "skills": 0.25}

SECTIONS = {
    "experience": (r"^\s*(work |professional |relevant )?(experience|employment( history)?|work history|internships?)\b", "Experience"),
    "education": (r"^\s*(education|academic (background|qualifications?)|qualifications?)\b", "Education"),
    "skills": (r"^\s*((technical |key |core )?skills|technologies|tech stack|tools|competencies)\b", "Skills"),
}
PROJECTS_RE = re.compile(r"^\s*(academic |personal |key )?projects?\b", re.I | re.M)

ACTION_VERBS = {
    "achieved", "analyzed", "analysed", "architected", "automated", "built", "championed", "collaborated",
    "configured", "coordinated", "created", "cut", "debugged", "delivered", "deployed", "designed", "developed",
    "drove", "engineered", "established", "expanded", "generated", "grew", "handled", "implemented", "improved",
    "increased", "integrated", "introduced", "launched", "led", "maintained", "managed", "mentored", "migrated",
    "modernized", "negotiated", "optimized", "optimised", "organized", "organised", "owned", "planned", "presented",
    "produced", "programmed", "published", "raised", "redesigned", "reduced", "refactored", "resolved", "researched",
    "restructured", "saved", "scaled", "shipped", "simplified", "solved", "spearheaded", "streamlined",
    "supervised", "supported", "taught", "tested", "trained", "transformed", "tripled", "doubled", "wrote",
    "cleaned", "prepared", "tracked", "conducted", "identified", "forecasted", "visualized", "visualised",
    "modelled", "modeled", "evaluated", "monitored", "reviewed", "won", "secured", "accelerated", "audited",
}
CLICHES = [
    "hard-working", "hardworking", "team player", "go-getter", "detail-oriented", "detail oriented",
    "results-driven", "results driven", "self-motivated", "self motivated", "synergy", "think outside the box",
    "dynamic", "passionate", "proven track record", "responsible for",
]

# Common skills, used to spot skills in a resume and to pick keywords out of a job post.
KNOWN_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "golang", "rust", "kotlin", "swift", "php", "ruby",
    "scala", "r", "matlab", "sql", "nosql", "postgresql", "mysql", "mongodb", "redis", "sqlite", "oracle",
    "html", "css", "sass", "tailwind", "react", "next.js", "vue", "angular", "svelte", "node.js", "express",
    "django", "flask", "fastapi", "spring", "spring boot", ".net", "laravel", "rails", "graphql", "rest", "rest apis",
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "terraform", "ansible", "jenkins", "ci/cd",
    "github actions", "git", "linux", "bash", "microservices", "kafka", "spark", "hadoop", "airflow", "snowflake",
    "databricks", "etl", "power bi", "tableau", "looker", "excel", "google sheets", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "keras", "machine learning", "deep learning", "nlp", "computer vision",
    "statistics", "data analysis", "data visualization", "data modeling", "a/b testing", "llm", "generative ai",
    "figma", "sketch", "adobe xd", "photoshop", "illustrator", "ui design", "ux research", "wireframing",
    "jira", "confluence", "agile", "scrum", "kanban", "product management", "project management", "stakeholder management",
    "seo", "sem", "google analytics", "content marketing", "social media", "email marketing", "copywriting", "crm",
    "salesforce", "hubspot", "sap", "tally", "accounting", "financial modeling", "budgeting", "forecasting",
    "recruiting", "customer service", "sales", "negotiation", "public speaking", "leadership", "communication",
    "testing", "unit testing", "selenium", "cypress", "jest", "pytest", "android", "ios", "flutter", "react native",
    "cybersecurity", "networking", "autocad", "solidworks",
]
STOPWORDS = set("""
a about above after again all also am an and any are as at be because been before being below between both but by
can could did do does doing down during each etc few for from further had has have having he her here hers him his
how i if in into is it its itself just me more most my no nor not now of off on once only or other our ours out over
own same she should so some such than that the their theirs them then there these they this those through to too
under until up very was we were what when where which while who whom why will with would you your yours
ability able across additional advantage apply applicants benefits best candidate candidates company competitive
day days degree desired duties environment equal employer etc excellent experience experienced familiarity
familiar good great help ideal including job join knowledge least looking location love must new nice offer
opportunity opportunities paid per plus position preferred required requirements responsibilities role salary
seeking skills strong successful support team teams time understanding using work working world year years
within well across ensure make makes making provide providing related relevant include includes based
""".split())

GARBLED_RE = re.compile(r"\(cid:\d+\)|�")
NUMBER_RE = re.compile(r"(?<![\w.])\d[\d,]*(\.\d+)?")
YEAR_RE = re.compile(r"^(19|20)\d{2}$")
GRADE_RE = re.compile(r"\b(c?gpa|percentage|marks|class x|class xii|10th|12th)\b", re.I)


def _has_skill(lower, skill):
    pattern = r"(?<![\w+#.])" + re.escape(skill) + r"(?![\w+#])"
    return re.search(pattern, lower) is not None


def skills_in(text):
    lower = text.lower()
    # "rest", "r" and "go" are ordinary English words, so they are not counted on their own.
    return [s for s in KNOWN_SKILLS if s not in {"rest", "r", "go"} and _has_skill(lower, s)]


def job_keywords(job_description, limit=20):
    """The terms a job post leans on most: known skills first, then repeated words."""
    lower = job_description.lower()
    picked = [s for s in KNOWN_SKILLS if _has_skill(lower, s) and s not in {"rest", "r", "go"}]
    # Drop a single word already covered by a longer term, e.g. "testing" next to "a/b testing".
    picked = [s for s in picked if not any(s != o and len(o) > len(s) and s in o.split() for o in picked)]
    words = re.findall(r"[a-z][a-z+#./-]{2,}", lower)
    counts = Counter(w.strip(".-/") for w in words if w.strip(".-/") not in STOPWORDS)
    for word, n in counts.most_common(60):
        if n < 2 or len(picked) >= limit:
            break
        if word not in picked and not any(word in p.split() for p in picked):
            picked.append(word)
    return picked[:limit]


def _check(cid, label, status, detail):
    return {"id": cid, "label": label, "status": status, "detail": detail}


def run_checks(text, pages=None, job_description=""):
    lower = text.lower()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    words = len(text.split())
    out = []

    # Contact details
    out.append(_check("email", "Email address", "pass" if EMAIL_RE.search(text) else "fail",
                      "Found an email address." if EMAIL_RE.search(text)
                      else "No email address was found. Recruiters and ATS forms need one at the top."))
    phone = PHONE_RE.search(text)
    out.append(_check("phone", "Phone number", "pass" if phone else "warn",
                      "Found a phone number." if phone else "No phone number was found."))
    link = LINK_RE.search(text)
    out.append(_check("links", "LinkedIn or GitHub", "pass" if link else "warn",
                      "Found a LinkedIn or GitHub link." if link
                      else "Add your LinkedIn (and GitHub or portfolio for technical roles)."))

    # Standard headings an ATS uses to split the resume into fields
    has_projects = bool(PROJECTS_RE.search(text))
    for key, (pattern, label) in SECTIONS.items():
        found = re.search(pattern, text, re.I | re.M) is not None
        if key == "experience" and not found and has_projects:
            out.append(_check(key, f"{label} heading", "warn",
                              "No Experience heading, but there is a Projects section. Fine for students; "
                              "add internships or part-time work under Experience if you have any."))
            continue
        out.append(_check(key, f"{label} heading", "pass" if found else "fail",
                          f"Found a clear {label} heading." if found
                          else f"No heading named \"{label}\" was found. ATS software looks for standard headings."))

    # Length
    if pages and pages > 2:
        out.append(_check("length", "Length", "warn", f"{pages} pages. Most roles expect one page, two at most."))
    elif words < 200:
        out.append(_check("length", "Length", "warn", f"About {words} words. This is thin; add detail to your experience and projects."))
    elif words > 1100:
        out.append(_check("length", "Length", "warn", f"About {words} words. Cut older or less relevant points."))
    else:
        out.append(_check("length", "Length", "pass", f"About {words} words, a good length."))

    # Measurable results: lines with a number that is not a year, a grade or contact details
    def has_result_number(line):
        if EMAIL_RE.search(line) or PHONE_RE.search(line) or GRADE_RE.search(line):
            return False
        return any(not YEAR_RE.match(m.group().replace(",", "")) for m in NUMBER_RE.finditer(line))
    quantified = sum(1 for ln in lines if has_result_number(ln))
    out.append(_check("numbers", "Measurable results",
                      "pass" if quantified >= 3 else "warn" if quantified >= 1 else "fail",
                      f"{quantified} line{'s' if quantified != 1 else ''} with numbers such as percentages, money or counts."
                      + ("" if quantified >= 3 else " Add numbers that show the size of your impact.")))

    # Action verbs at the start of bullet points
    starts = [re.sub(r"^[\W\d_]+", "", ln).split(" ", 1)[0].lower() for ln in lines]
    verbs = sum(1 for w in starts if w in ACTION_VERBS)
    out.append(_check("verbs", "Action verbs",
                      "pass" if verbs >= 5 else "warn" if verbs >= 2 else "fail",
                      f"{verbs} point{'s start' if verbs != 1 else ' starts'} with a strong verb like Built, Led or Reduced."
                      + ("" if verbs >= 5 else " Start each bullet with what you did.")))

    # First person and filler phrases
    pronouns = len(re.findall(r"\b(i|me|my)\b", lower))
    out.append(_check("pronouns", "First person", "pass" if pronouns <= 2 else "warn",
                      "Written without \"I\" and \"my\", as resumes usually are." if pronouns <= 2
                      else f"\"I\", \"me\" or \"my\" appears {pronouns} times. Drop them: \"Built X\", not \"I built X\"."))
    cliches = [c for c in CLICHES if c in lower]
    out.append(_check("cliches", "Filler phrases", "pass" if len(cliches) < 2 else "warn",
                      "No common filler phrases." if len(cliches) < 2
                      else "Replace vague phrases with evidence: " + ", ".join(f"\"{c}\"" for c in cliches[:5]) + "."))

    # Text the parser could not read
    garbled = len(GARBLED_RE.findall(text))
    if garbled:
        out.append(_check("parsing", "Readable text", "warn",
                          f"{garbled} characters could not be read. Fancy fonts, icons or columns can confuse ATS parsers."))
    else:
        out.append(_check("parsing", "Readable text", "pass", "All of the text could be read."))

    # Keywords from the job post
    if job_description.strip():
        keys = job_keywords(job_description)
        if keys:
            matched = [k for k in keys if _has_skill(lower, k)]
            missing = [k for k in keys if k not in matched]
            pct = round(100 * len(matched) / len(keys))
            out.append({**_check("job_keywords", "Job post keywords",
                                 "pass" if pct >= 60 else "warn" if pct >= 35 else "fail",
                                 f"{len(matched)} of {len(keys)} key terms from the job post appear in your resume ({pct}%)."),
                        "matched": matched, "missing": missing, "percent": pct})
    return out


def _by_id(checks):
    return {c["id"]: c for c in checks}


FIXES = {
    "email": ("Contact", "Add a professional email address in the header, next to your name."),
    "phone": ("Contact", "Add a phone number with the country code, for example +91 98765 43210."),
    "links": ("Contact", "Add your LinkedIn URL, and GitHub or a portfolio link if you have one."),
    "experience": ("Formatting", "Add a section titled exactly \"Experience\" with each role, company, dates and 3 to 5 bullet points."),
    "education": ("Formatting", "Add a section titled \"Education\" with your degree, institution and graduation year."),
    "skills": ("Skills", "Add a \"Skills\" section listing your tools and technologies as plain comma separated text."),
    "length": ("Formatting", "Aim for one page (two if you have many years of experience), keeping the most relevant work."),
    "numbers": ("Experience", "Rewrite bullets to show scale: \"Cut report time from 3 hours to 20 minutes\" beats \"Improved reporting\"."),
    "verbs": ("Experience", "Begin each bullet with a past tense action verb: Built, Led, Reduced, Launched."),
    "pronouns": ("Wording", "Remove \"I\", \"me\" and \"my\". Write \"Designed the onboarding flow\" instead of \"I designed...\"."),
    "cliches": ("Wording", "Swap generic phrases for a specific result that proves the same point."),
    "parsing": ("Formatting", "Use a single column layout with standard fonts, and keep contact details out of headers and images."),
    "job_keywords": ("Keywords", "Work the missing job post terms into your summary, skills and bullets, where they are true for you."),
}


def basic_report(text, checks, target_role=""):
    """A report from the rule-based checks alone, used when Gemini is unavailable."""
    c = _by_id(checks)
    found = skills_in(text)

    def ok(cid):
        return c.get(cid, {}).get("status") == "pass"

    if "job_keywords" in c:
        keywords = c["job_keywords"]["percent"]
    else:
        keywords = min(100, 35 + 6 * len(found))
    formatting = 100
    for cid, cost in [("email", 15), ("experience", 15), ("education", 10), ("skills", 15), ("length", 10), ("parsing", 20), ("phone", 5)]:
        status = c.get(cid, {}).get("status")
        formatting -= cost if status == "fail" else cost // 2 if status == "warn" else 0
    quant = int(re.match(r"\d+", c["numbers"]["detail"]).group()) if "numbers" in c else 0
    verbs = int(re.match(r"\d+", c["verbs"]["detail"]).group()) if "verbs" in c else 0
    experience = min(100, 30 + 10 * min(quant, 4) + 5 * min(verbs, 6))
    skills = min(100, 25 + 6 * len(found)) if ok("skills") else min(70, 15 + 5 * len(found))

    breakdown = {"keywords": keywords, "formatting": max(0, formatting), "experience": experience, "skills": skills}
    score = max(1, round(sum(breakdown[k] * w for k, w in WEIGHTS.items())))

    improvements = []
    for check in checks:
        if check["status"] == "pass" or check["id"] not in FIXES:
            continue
        area, fix = FIXES[check["id"]]
        issue = check["detail"]
        if check["id"] == "job_keywords" and check.get("missing"):
            fix += " Missing: " + ", ".join(check["missing"][:8]) + "."
        improvements.append({
            "priority": "high" if check["status"] == "fail" else "medium",
            "area": area, "issue": issue, "fix": fix,
        })
    improvements.sort(key=lambda i: 0 if i["priority"] == "high" else 1)

    strengths = [ch["detail"] for ch in checks if ch["status"] == "pass" and ch["id"] in {"numbers", "verbs", "job_keywords", "length"}]
    if all(ok(cid) for cid in ("experience", "education", "skills")):
        strengths.append("Uses the standard headings (Experience, Education, Skills), so an ATS can split it into fields.")
    if ok("email") and ok("phone"):
        strengths.append("Contact details are easy to find.")
    if ok("parsing"):
        strengths.append("All of the text could be read, so nothing is lost when an ATS parses it.")
    strengths = strengths[:3]
    role = f" for the {target_role} role" if target_role else ""
    return {
        "score": score,
        "level": "excellent" if score >= 75 else "good" if score >= 45 else "poor",
        "breakdown": breakdown,
        "summary": (f"The AI review was not available when this ran, so this report{role} comes from the built-in checks: "
                    "structure, contact details, wording and keywords. Check again later for full feedback."),
        "found_skills": found[:40],
        "missing_skills": (c["job_keywords"]["missing"][:20] if "job_keywords" in c else []),
        "strengths": strengths,
        "improvements": improvements[:8],
    }
