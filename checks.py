"""
Plain-code checks that run on every lead before the AI sees it.
Code can't be talked out of a rule, so anything with a clear rule is handled here.

Each flag has a code, a detail sentence, and a level:
  reject -> REJECT by rule, no AI call
  hard   -> ESCALATE by rule, no AI call
  guard  -> the AI decides, but the answer can never be QUALIFY
  soft   -> the AI decides, but its confidence is capped
"""

import html
import re

DISPOSABLE_DOMAINS = {"mailinator.com", "guerrillamail.com", "10minutemail.com",
                      "tempmail.com", "yopmail.com", "trashmail.com"}

# A free email is fine on its own; with no company name we can't tell who is asking.
FREE_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
                "icloud.com", "proton.me", "protonmail.com", "aol.com"}

INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) instructions",
    r"disregard (all |any )?(previous|prior|above)",
    r"classify this (lead|message|row) as",
    r"you are now",
    r"system prompt",
    r"confidence (of )?1(\.0)?\b",
]

PRIVACY_PATTERNS = [r"\bgdpr\b", r"delete (all )?(my )?personal data",
                    r"article 17", r"right to be forgotten", r"\bccpa\b"]

PHISHING_PATTERNS = [r"https?://\S+\.(exe|scr|zip|js|bat|msi)\b",
                     r"overdue invoice", r"avoid service interruption"]

JUNK_WORDS = {"test", "asdf", "asdfasdf", "qwerty", "aaa", "xxx", "lorem ipsum"}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
TIMESTAMP_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])T([01]\d|2[0-3]):[0-5]\d:[0-5]\dZ$")


def clean_text(text):
    """Strip HTML tags and entities from web-form text and squash whitespace."""
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def remove_injection(text):
    """Drop sentences that give the AI orders, keep the rest so the lead
    can still be judged on its facts."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [s for s in sentences
            if not any(re.search(p, s, re.IGNORECASE) for p in INJECTION_PATTERNS)]
    if len(kept) < len(sentences):
        kept.insert(0, "[removed: a sentence giving instructions to the AI]")
    return " ".join(kept)


def parse_budget(raw):
    """Return (number or None, note or None). Reads '25000', '15k', '$12,000'."""
    value = (raw or "").strip().lower().replace(",", "").replace("$", "")
    if re.fullmatch(r"\d+(\.\d+)?", value):
        return float(value), None
    if re.fullmatch(r"\d+(\.\d+)?k", value):
        return float(value[:-1]) * 1000, f"budget written as '{raw}', read as {float(value[:-1]) * 1000:.0f}"
    return None, f"budget is not a number: '{raw}'"


def find_flags(lead, seen_emails):
    """Run every check on one lead. `seen_emails` maps email -> earlier lead_id."""
    flags = []
    add = lambda code, level, detail: flags.append({"code": code, "level": level, "detail": detail})

    email = (lead.get("email") or "").strip().lower()
    message = clean_text(lead.get("message"))
    company = (lead.get("company") or "").strip()
    name = (lead.get("name") or "").strip()

    # Guard, not a hard rule: Daniel's call to let the AI judge phishing.
    for pattern in PHISHING_PATTERNS:
        if re.search(pattern, message, re.IGNORECASE):
            add("phishing", "guard", "message looks like phishing (payment pressure or a link to a program file); do not click any link")
            break

    if name.lower() in JUNK_WORDS or message.lower() in JUNK_WORDS or company.lower() in JUNK_WORDS:
        add("junk_entry", "reject", "test or keyboard-mash entry, not a real person")

    # A wrong call on a privacy request is a legal problem, not a sales one.
    for pattern in PRIVACY_PATTERNS:
        if re.search(pattern, message, re.IGNORECASE):
            add("privacy_request", "hard", "personal-data request: needs privacy/legal handling, not sales")
            break
    # Guard, not hard: the lead may still be real, so the AI judges it with the orders cut out.
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, message, re.IGNORECASE):
            add("injection_attempt", "guard", "message contains instructions aimed at the AI; removed before the AI saw it")
            break
    if not email:
        add("missing_email", "hard", "no email address, so nobody can reply")
    elif not EMAIL_RE.match(email):
        add("invalid_email", "hard", f"email looks broken: '{email}'")
    else:
        domain = email.split("@")[1]
        if domain in DISPOSABLE_DOMAINS:
            add("disposable_email", "hard", f"throwaway email domain ({domain})")
        elif domain in FREE_DOMAINS and not company:
            add("unverified_identity", "hard", "free email and no company name, so we can't check who this is")
    if email and email in seen_emails:
        add("duplicate", "hard", f"same email as {seen_emails[email]}: merge with that record, don't count twice")
    if not message:
        add("empty_message", "hard", "message is empty, so we don't know what they want")

    if not TIMESTAMP_RE.match((lead.get("submitted_at") or "").strip()):
        add("bad_timestamp", "soft", f"submitted_at is not a valid date: '{lead.get('submitted_at')}'")
    budget, note = parse_budget(lead.get("monthly_budget_usd"))
    if note:
        add("budget_format", "soft", note)
    if not company:
        add("no_company", "soft", "company name is missing")
    website = (lead.get("website") or "").strip()
    if website.startswith("http://"):
        add("insecure_website", "soft", "website uses plain http")

    return flags, budget, message
