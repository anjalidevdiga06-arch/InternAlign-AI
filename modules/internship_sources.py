import html
import re

import pandas as pd
import requests


ADZUNA_SEARCH_TERMS = (
    "internship",
    "intern",
    "trainee",
    "paid internship",
    "paid intern",
)
ADZUNA_PAGE_NUMBERS = (1, 2)
ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/in/search"
JOBICY_URL = "https://jobicy.com/api/jobs"
GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards"
LEVER_URL = "https://api.lever.co/v0/postings"
GREENHOUSE_BOARDS = (
    ("Groww", "groww"),
    ("Stripe", "stripe"),
    ("Figma", "figma"),
    ("Databricks", "databricks"),
)
LEVER_SITES = (("Meesho", "meesho"), ("CRED", "cred"))
MAX_LISTING_AGE_DAYS = 30

DOMAIN_OPTIONS = (
    "AI/ML",
    "Data Science",
    "Software Development",
    "Web Development",
    "Cloud",
    "Cybersecurity",
    "Product Management",
    "UX/UI Design",
    "Marketing",
    "Business Development",
    "Finance & Accounting",
    "Human Resources",
    "Legal & Compliance",
    "Operations",
    "Engineering",
    "Other",
)

INTERNSHIP_COLUMNS = (
    "Company",
    "Role",
    "Skills",
    "Skills Basis",
    "Domain",
    "Work Mode",
    "Stipend",
    "Monthly Stipend (INR)",
    "Salary Range",
    "Experience Level",
    "Eligible Degree",
    "Eligible Year",
    "Location",
    "Apply URL",
    "Posted Date",
    "Application Deadline",
    "Source",
)

SKILL_PATTERNS = (
    ("Python", r"\bpython\b"),
    ("JavaScript", r"\bjavascript\b"),
    ("TypeScript", r"\btypescript\b"),
    ("Java", r"\bjava\b"),
    ("C++", r"(?<![\w])c\+\+(?![\w])"),
    ("C#", r"(?<![\w])c#(?![\w])"),
    ("C", r"(?<![\w+#])c(?![\w+#])"),
    ("SQL", r"\bsql\b"),
    ("HTML", r"\bhtml\b"),
    ("CSS", r"\bcss\b"),
    ("React", r"\breact(?:\.js)?\b"),
    ("Node.js", r"\bnode(?:\.js)?\b"),
    ("Django", r"\bdjango\b"),
    ("Flask", r"\bflask\b"),
    ("FastAPI", r"\bfastapi\b"),
    ("REST APIs", r"\brest(?:ful)? apis?\b"),
    ("Git", r"\bgit\b"),
    ("Docker", r"\bdocker\b"),
    ("Kubernetes", r"\bkubernetes\b"),
    ("Machine Learning", r"\bmachine learning\b"),
    ("Deep Learning", r"\bdeep learning\b"),
    ("Natural Language Processing", r"\b(?:nlp|natural language processing)\b"),
    ("TensorFlow", r"\btensorflow\b"),
    ("PyTorch", r"\bpytorch\b"),
    ("Pandas", r"\bpandas\b"),
    ("NumPy", r"\bnumpy\b"),
    ("Data Science", r"\bdata science\b"),
    ("Data Analysis", r"\bdata (?:analyst|analytics|analysis)\b"),
    ("Software Development", r"\b(?:software (?:development|engineering)|developer|programmer)\b"),
    ("Web Development", r"\b(?:front[\s-]?end|back[\s-]?end|full[ -]?stack)\b"),
    ("Cloud Computing", r"\bcloud computing\b|\bcloud engineer(?:ing)?\b"),
    ("Recruitment", r"\b(?:recruitment|recruiting|talent acquisition)\b"),
    ("Communication", r"\bcommunication(?: skills)?\b"),
    ("Content Writing", r"\b(?:content writing|copywriting|content creation)\b"),
    ("Market Research", r"\bmarket research\b"),
    ("Social Media", r"\bsocial media\b"),
    ("Customer Support", r"\bcustomer (?:support|service)\b"),
    ("Financial Analysis", r"\bfinancial analysis\b|\bfinancial modeling\b"),
    ("Accounting", r"\baccounting\b"),
    ("Business Analysis", r"\bbusiness analysis\b|\bbusiness analyst\b"),
    ("Project Coordination", r"\bproject coordination\b|\bcoordination\b"),
    ("Operations", r"\boperations\b"),
    ("Quality Assurance", r"\b(?:quality assurance|software testing|qa testing)\b"),
    ("Graphic Design", r"\bgraphic design\b"),
    ("Video Editing", r"\bvideo editing\b"),
    ("Legal Research", r"\blegal research\b|\blegal compliance\b"),
    ("Excel", r"\bexcel\b"),
    ("Power BI", r"\bpower bi\b"),
    ("Tableau", r"\btableau\b"),
    ("AWS", r"\baws\b"),
    ("Azure", r"\bazure\b"),
    ("Google Cloud", r"\bgoogle cloud\b|\bgcp\b"),
    ("Cybersecurity", r"\bcybersecurity\b|\bcyber security\b"),
    ("Blockchain", r"\bblockchain\b|\bweb3\b"),
    ("Figma", r"\bfigma\b"),
    ("SEO", r"\bseo\b"),
    ("Digital Marketing", r"\bdigital marketing\b"),
    ("Project Management", r"\bproject management\b"),
)

DOMAIN_SKILL_DEFAULTS = {
    "AI/ML": "Machine Learning",
    "Data Science": "Data Analysis",
    "Software Development": "Software Development",
    "Web Development": "Web Development",
    "Cloud": "Cloud Computing",
    "Cybersecurity": "Cybersecurity",
    "Product Management": "Product Management",
    "UX/UI Design": "UX/UI Design",
    "Marketing": "Marketing",
    "Business Development": "Business Development",
    "Finance & Accounting": "Financial Analysis",
    "Human Resources": "Recruitment",
    "Legal & Compliance": "Legal Research",
    "Operations": "Operations",
    "Engineering": "Engineering",
}

DOMAIN_RULES = (
    ("AI/ML", ("artificial intelligence", "machine learning", "deep learning")),
    ("Data Science", ("data science", "data analytics", "data analyst")),
    ("Cybersecurity", ("cybersecurity", "cyber security", "information security", "security")),
    ("Web Development", ("web development", "web developer", "frontend", "front-end", "backend", "back-end", "full stack", "react")),
    ("Cloud", ("cloud", "devops", "aws", "azure", "kubernetes")),
    ("Software Development", ("software engineering", "software engineer", "software development", "software developer", "application development", "programming")),
    ("Product Management", ("product management", "product manager")),
    ("UX/UI Design", ("ux", "ui design", "user experience", "user interface", "graphic design")),
    ("Marketing", ("marketing", "brand partnerships", "content writing", "seo")),
    ("Business Development", ("business development", "sales", "partnerships")),
    ("Finance & Accounting", ("finance", "financial", "accounting", "audit")),
    ("Human Resources", ("human resources", "recruiting", "recruitment", "talent acquisition")),
    ("Legal & Compliance", ("legal", "compliance", "regulatory")),
    ("Operations", ("operations", "logistics", "supply chain")),
    ("Engineering", ("engineering", "engineer")),
)

_AMOUNT_PATTERN = re.compile(
    r"(?<!\w)(\d[\d,]*(?:\.\d+)?)\s*(k|lakh|lac)?",
    re.IGNORECASE,
)
_STIPEND_MENTION_PATTERN = re.compile(
    r"\bstipend\b[^.\n]{0,100}",
    re.IGNORECASE,
)
DEGREE_PATTERNS = (
    ("B.Tech", r"\bB\.?\s*Tech\b"),
    ("B.E.", r"\bB\.?\s*E\.?\b"),
    ("B.Sc.", r"\bB\.?\s*Sc\.?\b|\bBachelor of Science\b"),
    ("B.Com.", r"\bB\.?\s*Com\.?\b|\bBachelor of Commerce\b"),
    ("BBA", r"\bBBA\b|\bBachelor of Business Administration\b"),
    ("BCA", r"\bBCA\b|\bBachelor of Computer Applications\b"),
    ("M.Tech / M.E.", r"\bM\.?\s*(?:Tech|E\.?)\b"),
    ("M.Sc.", r"\bM\.?\s*Sc\.?\b|\bMaster of Science\b"),
    ("M.Com.", r"\bM\.?\s*Com\.?\b|\bMaster of Commerce\b"),
    ("MBA", r"\bMBA\b|\bMaster of Business Administration\b"),
    ("MCA", r"\bMCA\b|\bMaster of Computer Applications\b"),
    ("PhD", r"\bPh\.?\s*D\.?\b|\bDoctorate\b"),
    ("Bachelor's degree", r"\bBachelor'?s degree\b|\bUndergraduate\b"),
    ("Master's degree", r"\bMaster'?s degree\b|\bPostgraduate\b"),
)
ELIGIBLE_YEAR_PATTERNS = (
    re.compile(
        r"\b(?:class|batch)\s+(?:of\s+)?(20\d{2})"
        r"(?:\s*(?:-|/|and|or)\s*(20\d{2}))?\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(20\d{2})(?:\s*(?:-|/|and|or)\s*(20\d{2}))?"
        r"\s+(?:batch|graduates?)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bgraduat(?:e|ing|ion)\s+(?:in\s+)?(20\d{2})\b",
        re.IGNORECASE,
    ),
)


def _clean_text(value):
    if isinstance(value, (list, tuple)):
        value = " ".join(str(item) for item in value)
    text = html.unescape(str(value or ""))
    return re.sub(r"<[^>]+>", " ", text)


def _match_skills(text):
    return [
        skill
        for skill, pattern in SKILL_PATTERNS
        if re.search(pattern, text, re.IGNORECASE)
    ]


def _extract_skills(title, description, category_text, domain):
    description_skills = _match_skills(description)
    title_skills = _match_skills(title)
    skills = list(dict.fromkeys(description_skills + title_skills))
    if skills:
        if description_skills:
            basis = "From listing description"
        else:
            basis = "Inferred from role title"
        return ", ".join(skills), basis

    category_skills = _match_skills(category_text)
    if category_skills:
        return ", ".join(category_skills), "Inferred from source category"

    domain_skill = DOMAIN_SKILL_DEFAULTS.get(domain)
    if domain_skill:
        return domain_skill, "Inferred from job domain"
    return "Not stated by source", "Not stated by source"


def _extract_eligible_degree(job, description):
    provided_degree = job.get("eligible_degree")
    if provided_degree:
        return str(provided_degree)

    degrees = [
        degree
        for degree, pattern in DEGREE_PATTERNS
        if re.search(pattern, description, re.IGNORECASE)
    ]
    return ", ".join(dict.fromkeys(degrees)) or "Not provided by source"


def _extract_eligible_year(job, description):
    provided_year = job.get("eligible_year")
    if provided_year:
        return str(provided_year)

    for pattern in ELIGIBLE_YEAR_PATTERNS:
        match = pattern.search(description)
        if match:
            years = [year for year in match.groups() if year]
            return " - ".join(dict.fromkeys(years))
    return "Not provided by source"


def _classify_domain(job, text):
    categories = job.get("jobIndustry") or []
    if isinstance(categories, str):
        categories = [categories]

    category = job.get("category") or {}
    if isinstance(category, dict):
        categories.extend(
            value for value in (category.get("label"), category.get("tag"))
            if value
        )

    domain_text = " ".join(
        [_clean_text(value) for value in categories] + [text]
    ).casefold()

    for domain, keywords in DOMAIN_RULES:
        if any(keyword in domain_text for keyword in keywords):
            return domain
    return "Other"


def _classify_work_mode(text, default="Not specified"):
    normalized = text.casefold()
    if re.search(r"\bhybrid\b|\bpart[\s_-]?remote\b", normalized):
        return "Hybrid"
    if re.search(
        r"\b(remote|telecommut(?:e|ing)|wfh|distributed|anywhere)\b"
        r"|\bwork[\s_-]+from[\s_-]+home\b",
        normalized,
    ):
        return "Remote"
    if re.search(
        r"\b(on[\s_-]?site|in[\s_-]?office|in[\s_-]?person|"
        r"office[\s_-]?based|on[\s_-]?premises)\b",
        normalized,
    ):
        return "On-site"
    return default


def _classify_job_work_mode(job, text, default="Not specified"):
    structured_values = []
    for key in (
        "workMode",
        "work_mode",
        "workplaceType",
        "jobLocationType",
        "remoteType",
        "remote_type",
        "remote",
        "isRemote",
        "is_remote",
    ):
        value = job.get(key)
        if isinstance(value, bool):
            if value:
                return "Remote"
        elif isinstance(value, dict):
            structured_values.extend(str(item) for item in value.values() if item)
        elif isinstance(value, (list, tuple)):
            structured_values.extend(str(item) for item in value if item)
        elif value:
            if key in ("remote", "isRemote", "is_remote") and str(
                value
            ).strip().casefold() in ("true", "yes", "1"):
                return "Remote"
            structured_values.append(str(value))

    structured_mode = _classify_work_mode(" ".join(structured_values), "")
    if structured_mode:
        return structured_mode
    return _classify_work_mode(text, default)


def _amount_value(value):
    match = _AMOUNT_PATTERN.search(str(value or ""))
    if not match:
        return None

    amount = float(match.group(1).replace(",", ""))
    suffix = (match.group(2) or "").casefold()
    if suffix == "k":
        amount *= 1_000
    elif suffix in ("lakh", "lac"):
        amount *= 100_000
    return amount


def _currency_label(currency):
    normalized = str(currency or "").strip().upper()
    symbols = {
        "INR": "₹",
        "RS": "₹",
        "RS.": "₹",
        "USD": "$",
        "EUR": "€",
        "GBP": "£",
    }
    return symbols.get(normalized, normalized)


def _extract_stipend(job, description, default_currency=None):
    raw_stipend = next(
        (
            job[key]
            for key in ("stipend", "stipend_amount", "stipendAmount")
            if job.get(key) is not None and str(job.get(key)).strip()
        ),
        None,
    )
    stipend_text = ""
    currency = (
        job.get("stipendCurrency")
        or job.get("stipend_currency")
        or default_currency
    )
    period = (
        job.get("stipendPeriod")
        or job.get("stipend_period")
        or ""
    )

    if isinstance(raw_stipend, dict):
        currency = raw_stipend.get("currency") or currency
        period = raw_stipend.get("period") or period
        stipend_text = str(
            raw_stipend.get("amount")
            or raw_stipend.get("value")
            or ""
        )
    elif raw_stipend is not None:
        stipend_text = str(raw_stipend)
    else:
        match = _STIPEND_MENTION_PATTERN.search(description)
        if not match:
            return "Not disclosed", None
        context_start = max(0, match.start() - 30)
        stipend_text = description[context_start:match.end()]

    currency_match = re.search(
        r"₹|INR|Rs\.?|USD|EUR|GBP",
        stipend_text,
        re.IGNORECASE,
    )
    if currency_match:
        currency = currency_match.group(0)

    amount = _amount_value(stipend_text)
    if amount is None:
        return stipend_text.strip() or "Not disclosed", None

    currency_label = _currency_label(currency)
    amount_label = f"{amount:,.0f}"
    if currency_label:
        amount_label = f"{currency_label}{amount_label}"

    normalized_period = str(period).casefold()
    has_monthly_period = bool(
        re.search(r"monthly|per\s*month|/\s*month", stipend_text, re.I)
        or re.search(r"monthly|month", normalized_period)
    )
    if has_monthly_period:
        stipend_label = f"{amount_label}/month"
    elif period:
        stipend_label = f"{amount_label} per {period}"
    else:
        stipend_label = f"{amount_label} (period not stated)"

    monthly_amount = (
        amount
        if has_monthly_period and currency_label == "₹"
        else None
    )
    return stipend_label, monthly_amount


def _format_salary_range(job, default_currency=None):
    low = _amount_value(job.get("salary_min", job.get("salaryMin")))
    high = _amount_value(job.get("salary_max", job.get("salaryMax")))
    if low is None and high is None:
        return "Not disclosed"

    currency = (
        job.get("salary_currency")
        or job.get("salaryCurrency")
        or default_currency
    )
    currency_label = _currency_label(currency)
    amounts = [
        f"{amount:,.0f}"
        for amount in (low, high)
        if amount is not None
    ]
    range_label = " - ".join(amounts)
    if currency_label:
        range_label = f"{currency_label}{range_label}"

    period = job.get("salary_period") or job.get("salaryPeriod")
    if period:
        range_label += f" per {period}"
    else:
        range_label += " (period not stated)"

    predicted = str(job.get("salary_is_predicted", "")).casefold()
    if predicted in ("1", "true", "yes"):
        range_label = f"Estimated: {range_label}"
    return range_label


def _make_record(
    job,
    title,
    description,
    company,
    location,
    apply_url,
    posted_date,
    source,
    work_mode,
    default_currency=None,
    application_deadline=None,
    experience_level=None,
):
    category = job.get("category") or {}
    category_values = (
        [
            value
            for value in (category.get("label"), category.get("tag"))
            if value
        ]
        if isinstance(category, dict)
        else [category]
    )
    industries = job.get("jobIndustry") or []
    if isinstance(industries, str):
        industries = [industries]
    category_values.extend(industries)
    category_text = " ".join(_clean_text(value) for value in category_values)
    cleaned_title = _clean_text(title)
    cleaned_description = _clean_text(description)
    text = " ".join(
        value
        for value in (cleaned_title, cleaned_description, category_text)
        if value
    )
    domain = _classify_domain(job, text)
    skills, skills_basis = _extract_skills(
        cleaned_title,
        cleaned_description,
        category_text,
        domain,
    )
    stipend, monthly_stipend = _extract_stipend(
        job,
        cleaned_description,
        default_currency,
    )
    source_experience_level = (
        job.get("jobLevel")
        or job.get("experience_level")
        or experience_level
    )
    if not source_experience_level:
        source_experience_level = (
            "Internship"
            if _is_internship_title(cleaned_title)
            else "Not provided by source"
        )
    return {
        "Company": company or "Not specified",
        "Role": title or "Internship",
        "Skills": skills,
        "Skills Basis": skills_basis,
        "Domain": domain,
        "Work Mode": (
            work_mode
            if work_mode in ("Remote", "Hybrid", "On-site")
            else "Any"
        ),
        "Stipend": stipend,
        "Monthly Stipend (INR)": monthly_stipend,
        "Salary Range": _format_salary_range(job, default_currency),
        "Experience Level": source_experience_level,
        "Eligible Degree": _extract_eligible_degree(
            job,
            f"{cleaned_title} {cleaned_description}",
        ),
        "Eligible Year": _extract_eligible_year(
            job,
            f"{cleaned_title} {cleaned_description}",
        ),
        "Location": location or "Not specified",
        "Apply URL": apply_url or "",
        "Posted Date": posted_date or "",
        "Application Deadline": application_deadline or "Not provided",
        "Source": source,
    }


def adzuna_job_to_record(job):
    title = job.get("title", "")
    description = _clean_text(job.get("description", ""))
    combined_text = f"{title} {description}".casefold()

    if not any(term in combined_text for term in ("intern", "trainee")):
        return None

    company = job.get("company") or {}
    location = job.get("location") or {}
    category = job.get("category") or {}
    if isinstance(category, dict):
        job = {**job, "category": category}

    return _make_record(
        job,
        title,
        description,
        company.get("display_name"),
        location.get("display_name"),
        job.get("redirect_url"),
        job.get("created"),
        "Adzuna",
        _classify_job_work_mode(
            job,
            " ".join(
                (combined_text, str(location.get("display_name", "")))
            ),
        ),
        default_currency="INR",
    )


def fetch_adzuna_internships(
    app_id,
    app_key,
    request_get=requests.get,
    max_days_old=MAX_LISTING_AGE_DAYS,
):
    records = []
    errors = []

    for search_term in ADZUNA_SEARCH_TERMS:
        for page_number in ADZUNA_PAGE_NUMBERS:
            try:
                response = request_get(
                    f"{ADZUNA_URL}/{page_number}",
                    params={
                        "app_id": app_id,
                        "app_key": app_key,
                        "results_per_page": 50,
                        "what": search_term,
                        "where": "India",
                        "sort_by": "date",
                        "max_days_old": max_days_old,
                        "content-type": "application/json",
                    },
                    timeout=20,
                )
                response.raise_for_status()
                jobs = response.json().get("results", [])
                for job in jobs:
                    record = adzuna_job_to_record(job)
                    if record is not None:
                        records.append(record)
            except requests.RequestException:
                errors.append(search_term)
            except (TypeError, ValueError, AttributeError):
                errors.append(search_term)

    return records, errors


def jobicy_job_to_record(job):
    job_types = job.get("jobType") or []
    if not any("intern" in str(job_type).casefold() for job_type in job_types):
        return None

    title = job.get("jobTitle", "")
    description = job.get("jobDescription") or job.get("jobExcerpt", "")
    return _make_record(
        job,
        title,
        description,
        job.get("companyName"),
        job.get("jobGeo"),
        job.get("url"),
        job.get("pubDate"),
        "Jobicy",
        "Remote",
        experience_level="Internship",
    )


def _is_internship_title(title):
    return bool(
        re.search(r"\bintern(?:ship)?\b", str(title), re.IGNORECASE)
    )


def _is_india_or_global_remote(location, country="", description=""):
    location_text = " ".join(
        _clean_text(value) for value in (location, country)
    ).casefold()
    india_terms = (
        "india",
        "bengaluru",
        "bangalore",
        "mumbai",
        "hyderabad",
        "chennai",
        "pune",
        "delhi",
        "gurgaon",
        "gurugram",
        "noida",
        "kolkata",
        "ahmedabad",
        "jaipur",
        "karnataka",
        "maharashtra",
        "telangana",
        "tamil nadu",
    )
    if any(term in location_text for term in india_terms):
        return True

    remote_terms = ("worldwide", "global", "anywhere", "apac")
    return (
        "remote" in location_text
        and any(term in location_text for term in remote_terms)
    ) or (
        "remote" in location_text
        and "india" in _clean_text(description).casefold()
    )


def greenhouse_job_to_record(job, company_name, board_token):
    title = job.get("title", "")
    location = (job.get("location") or {}).get("name", "")
    description = job.get("content", "")
    if not _is_internship_title(title) or not _is_india_or_global_remote(
        location,
        description=description,
    ):
        return None

    return _make_record(
        job,
        title,
        description,
        job.get("company_name") or company_name,
        location,
        job.get("absolute_url"),
        job.get("first_published"),
        f"Greenhouse ({company_name})",
        _classify_job_work_mode(
            job,
            " ".join((title, location, _clean_text(description)))
        ),
        application_deadline=job.get("application_deadline"),
    )


def fetch_greenhouse_internships(
    request_get=requests.get,
    boards=GREENHOUSE_BOARDS,
):
    records = []
    errors = []

    for company_name, board_token in boards:
        try:
            response = request_get(
                f"{GREENHOUSE_URL}/{board_token}/jobs",
                params={"content": "true"},
                timeout=20,
            )
            response.raise_for_status()
            jobs = response.json().get("jobs", [])
            for job in jobs:
                record = greenhouse_job_to_record(
                    job,
                    company_name,
                    board_token,
                )
                if record is not None:
                    records.append(record)
        except requests.RequestException:
            errors.append(f"Greenhouse ({company_name})")
        except (TypeError, ValueError, AttributeError):
            errors.append(f"Greenhouse ({company_name})")

    return records, errors


def lever_job_to_record(job, company_name):
    title = job.get("text", "")
    categories = job.get("categories") or {}
    location = categories.get("location", "")
    locations = categories.get("allLocations") or []
    if locations and not location:
        location = ", ".join(str(value) for value in locations)
    description = job.get("descriptionPlain") or job.get("description", "")
    country = job.get("country", "")

    if not _is_internship_title(title) or not _is_india_or_global_remote(
        location,
        country=country,
        description=description,
    ):
        return None

    created_at = job.get("createdAt")
    posted_date = (
        pd.to_datetime(created_at, unit="ms", utc=True).isoformat()
        if created_at is not None
        else ""
    )
    workplace_type = job.get("workplaceType", "")
    return _make_record(
        job,
        title,
        description,
        company_name,
        location,
        job.get("hostedUrl") or job.get("applyUrl"),
        posted_date,
        f"Lever ({company_name})",
        _classify_job_work_mode(
            job,
            " ".join((title, location, workplace_type, description))
        ),
    )


def fetch_lever_internships(
    request_get=requests.get,
    sites=LEVER_SITES,
):
    records = []
    errors = []

    for company_name, site in sites:
        try:
            response = request_get(
                f"{LEVER_URL}/{site}",
                params={"mode": "json"},
                timeout=20,
            )
            response.raise_for_status()
            jobs = response.json()
            for job in jobs:
                record = lever_job_to_record(job, company_name)
                if record is not None:
                    records.append(record)
        except requests.RequestException:
            errors.append(f"Lever ({company_name})")
        except (TypeError, ValueError, AttributeError):
            errors.append(f"Lever ({company_name})")

    return records, errors


def fetch_jobicy_internships(request_get=requests.get):
    try:
        response = request_get(
            JOBICY_URL,
            params={
                "count": 100,
                "geo": "apac",
                "type": "internship",
            },
            headers={"Accept": "application/json"},
            timeout=20,
        )
        response.raise_for_status()
        jobs = response.json().get("jobs", [])
        records = []
        for job in jobs:
            record = jobicy_job_to_record(job)
            if record is not None:
                records.append(record)
        return records, []
    except requests.RequestException:
        return [], ["Jobicy"]
    except (TypeError, ValueError, AttributeError):
        return [], ["Jobicy"]


def combine_internship_sources(live_records):
    live_data = pd.DataFrame(live_records, columns=INTERNSHIP_COLUMNS)
    if live_data.empty:
        return live_data.reset_index(drop=True)

    def listing_key(row):
        values = []
        for column in ("Role", "Company", "Location"):
            value = row.get(column, "")
            if pd.isna(value):
                value = ""
            values.append(
                re.sub(r"\s+", " ", str(value)).strip().casefold()
            )
        return tuple(values)

    keep = []
    seen = set()
    for _, row in live_data.iterrows():
        key = listing_key(row)
        if key in seen:
            keep.append(False)
            continue
        seen.add(key)
        keep.append(True)

    return live_data.loc[keep].reset_index(drop=True)


_UNAVAILABLE_VALUES = {
    "",
    "none",
    "nan",
    "n/a",
    "na",
    "not disclosed",
    "not provided",
    "not provided by source",
    "not specified",
    "not stated by source",
    "unknown",
    "-",
    "—",
}


def _has_available_value(value):
    if pd.isna(value):
        return False
    return str(value).strip().casefold() not in _UNAVAILABLE_VALUES


def _has_stipend_amount(value):
    if not _has_available_value(value):
        return False

    text = str(value).strip()
    amount = _amount_value(text)
    if amount is None or amount <= 0:
        return False

    duration_only = re.search(
        r"\b(?:for|duration|lasting)\s+\d+\s*(?:months?|weeks?|days?)\b",
        text,
        re.IGNORECASE,
    )
    has_currency = re.search(
        r"₹|\b(?:INR|Rs\.?|USD|EUR|GBP)\b",
        text,
        re.IGNORECASE,
    )
    return not duration_only or bool(has_currency)


def filter_internships_by_core_fields(internships):
    if internships.empty:
        return internships.reset_index(drop=True)

    has_stipend_amount = internships["Stipend"].map(_has_stipend_amount)
    has_apply_url = internships["Apply URL"].map(
        lambda value: _has_available_value(value)
        and str(value).strip().casefold().startswith(
            ("https://", "http://")
        )
    )
    has_valid_work_mode = internships["Work Mode"].isin(
        ("Remote", "Hybrid", "On-site", "Any")
    )
    has_skills = internships["Skills"].map(_has_available_value)
    has_domain = internships["Domain"].map(_has_available_value) & (
        internships["Domain"] != "Other"
    )
    has_location = internships["Location"].map(_has_available_value)

    complete = (
        has_stipend_amount
        & has_apply_url
        & has_valid_work_mode
        & has_skills
        & has_domain
        & has_location
    )
    return internships.loc[complete].reset_index(drop=True)


def hide_unavailable_columns(internships):

    visible_columns = [
        column
        for column in internships.columns
        if internships[column].map(_has_available_value).any()
    ]
    display_data = internships.loc[:, visible_columns].copy()

    def display_value(column, value):
        if _has_available_value(value):
            return value
        if column == "Work Mode":
            return "Any"
        if column in ("Stipend", "Monthly Stipend (INR)", "Salary Range"):
            return "Not disclosed"
        if column == "Application Deadline":
            return "Not provided"
        return "Not provided by source"

    for column in display_data.columns:
        display_data[column] = display_data[column].map(
            lambda value: display_value(column, value)
        )
    return display_data


def filter_recent_internships(internships, now=None):
    if internships.empty:
        return internships.reset_index(drop=True)

    reference_time = pd.Timestamp.now(tz="UTC") if now is None else pd.Timestamp(now)
    if reference_time.tzinfo is None:
        reference_time = reference_time.tz_localize("UTC")
    else:
        reference_time = reference_time.tz_convert("UTC")

    posted_dates = pd.to_datetime(
        internships["Posted Date"],
        utc=True,
        errors="coerce",
    )
    cutoff = reference_time - pd.Timedelta(days=MAX_LISTING_AGE_DAYS)
    recent = posted_dates.notna() & (posted_dates >= cutoff) & (
        posted_dates <= reference_time
    )
    return internships.loc[recent].reset_index(drop=True)
