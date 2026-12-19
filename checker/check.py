"""Check filled-in security questionnaire answers for common mistakes.

    python3 checker/check.py                                    the made-up demo
    python3 checker/check.py --csv mine.csv --proof-dir proof   your own answers

Reads files, changes nothing, uses no network. It never prints what a cell says,
because answers can hold secrets: look the row up in your spreadsheet.
Exit codes: 0 = no problems found and nothing skipped, 1 = problems found,
2 = something couldn't be checked.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import stat
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import NamedTuple

DEMO = Path(__file__).parent / "demo"
LIBRARY = Path(__file__).parent.parent / "templates" / "answer-library.csv"
DEMO_DAY = date(2026, 12, 19)
REQUIRED = ("question_id", "status", "answer", "owner", "proof_file", "proof_date", "fresh_days")
KNOWN = REQUIRED + ("topic", "question", "what_they_mean", "pattern_yes", "pattern_partly",
                    "pattern_no_plan", "suggested_proof", "suggested_owner", "notes")
LOOKS_IMPORTANT = re.compile(r"status|answer|response|proof|evidence|owner|assign|date|expir|fresh")
STATUSES = {"yes": "yes", "y": "yes", "partly": "partly", "partial": "partly", "partially": "partly",
            "no": "no", "n": "no", "not applicable": "n/a", "not_applicable": "n/a", "n/a": "n/a", "na": "n/a"}
EMPTY_WORDS = {"", "-", "?", "n/a", "na", "none", "nil", "unknown", "missing", "pending", "available on request",
               "upon request", "on request", "see above", "same as above", "verbal", "ask us"}
NOT_A_PERSON = re.compile(r"(?:the |our |whole |entire )*(?:\w+ )?(?:team|everyone|everybody|anyone|nobody|company|staff"
                          r"|unassigned|all|all of us|department|same|tbc|engineering|it|ops|security|legal|management|leadership)", re.I)
BLANK_LEFT = re.compile(r"\bfill[\s_-]*in\b|[\[\]{}]|<[^<>]{0,40}(?:name|date|tool|insert|your)[^<>]{0,40}>"
                        r"|_{3,}|\b(?:tbd|tba|tbc|todo|fixme|xxx+)\b|\bto be (?:confirmed|determined|decided)\b|\?{3}"
                        r"|\bxx? (?:hours|days|weeks|months|people)\b|\bcan or cannot\b|yyyy|yourdomain|#(?:ref!|name\?|value!|n/a)", re.I)
BRACKETS_OK = re.compile(r"\[(?:redacted|\d+)\]|\[[^\[\]]*\]\(", re.I)  # [redacted], [1] and [web links](...)

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WRITTEN_DATE = re.compile(
    r"\b(?P<y>20\d\d)-(?P<m>\d\d)(?:-(?P<d>\d\d))?\b|\bQ(?P<q>[1-4]) (?:of )?(?P<qy>20\d\d)\b"
    r"|\b(?:(?P<d1>\d{1,2})(?:st|nd|rd|th)? )?(?P<mon>" + "|".join(MONTHS) + r")[a-z]{0,6}\.? (?:(?P<d2>\d{1,2})(?:st|nd|rd|th)?,? )?(?P<my>20\d\d)\b"
    r"|\b(?:in|by|during|before|end of|early|mid|late) (?P<only>20\d\d)\b(?!-\d)|(?P<unclear>\b(?:\d{1,2}/\d{1,2}/(?:20)?\d\d|\d{1,2}\.\d{1,2}\.20\d\d)\b)", re.I)
DEADLINE = re.compile(r"(?:\bby|scheduled for|planned for|target(?: date)?(?: to finish)?(?: is|:)?|due(?: on)?|start(?:s|ing)? on)\s*$", re.I)
OPEN_ENDED = re.compile(r"(?:next|valid|expir\w*|renew\w*|until|through)\b[^.]{0,40}$", re.I)
NO_DATE_SET = re.compile(r"\bno (?:target |fixed |firm )?date\b|\bno plans?\b|not (?:planned|scheduled|on our roadmap)"
                         r"|\b(?:do not|don't) (?:plan|have a (?:date|plan))", re.I)
PAST_CHECK = re.compile(r"\b(?:last|latest|most recent|restored|tested|practiced)\b[^.]{0,100}$", re.I)

# "No" needs a pause after it: "No customer data is kept here" can be a true yes.
FIRST_WORD = re.compile(r"\W*(?:(?P<yes>yes\b)|(?P<partly>part(?:ly|ially)\b)|(?P<no>no(?: ?[.,;:!-]| we\b|$)|not (?:today|yet|currently)\b))", re.I)
YES_WITH_GAP = re.compile(
    r"^not\b|\bnot yet\b|\b(?:do|does|have|has|is|are)(?: not|n't) (?:currently|yet)\b|\bcurrently not\b"
    r"|\b(?:plan|plans|planning|aim|intend|hope) to\b|\b(?:is|are) planned\b|\bin progress\b|\bwork(?:ing)? (?:on it|towards?)\b"
    r"|\bwill be (?:enabled|added|implemented|rolled out|in place|set up|ready|completed|finished|fixed)\b"
    r"|\bbeing (?:added|rolled out|built|set up|migrated)\b|\brolling out\b|\b(?:on|in) (?:the|our) roadmap\b|\bpartially\b"
    r"|(?<!as )\bsoon\b(?! as)|\bnext (?:month|quarter|year)\b|\bsome of (?:our|the)\b"
    r"|\bmost (?:of|staff|engineers|systems|people|accounts|tools|servers|users|employees|services|data)\b"
    r"|(?<!as )\b(?:encouraged|recommended)\b|\b(?:staff|engineers|employees|team)\b[^.]{0,40}\boptional\b"
    r"|\bstill (?:use[ds]?|shared?|allow(?:s|ed)?|rel(?:y|ies)|missing|manual)\b|\b(?:do not|don't) have (?:an?|this|one) (?!shared)"
    r"|(?<!that )(?<!which )\b(?:is|are|was|were|has been|have been)(?: not|n't) (?:enabled|enforced|configured|set up|in place|available|tested|documented|implemented|required)\b"
    r"|(?<!who )(?<!that )\b(?:(?:have|has)(?: not|n't| never)|never|nobody(?: has)?|no one(?: has)?) (?:yet |been )*"
    r"(?:tested|restored|reviewed|practiced|started|finished|checked|trained|enabled|set up|done)\b", re.I)
# Questions where a filled-in "yes" can still describe the gap itself.
CAN = r"(?:^|[.;] )(?!(?:no|nobody|none|nothing|only)\b)[^.;]*\b(?:can|could) (?:still )?(?:be )?"
YES_BUT = {key: re.compile(pattern, re.I) for key, pattern in {
    "BKP-03": CAN + r"(?:delete|change|remove)|\bnothing stops\b|\bthe same (?:region|account)\b",
    "LOG-02": CAN + r"(?:delete|change|remove|edit)(?![^.]*\bby (?:nobody|no one)\b)|\bnothing stops\b",
    "CHG-04": CAN + r"reach\b|\b(?:are|use) the same\b|(?<!not )(?<!n't )(?<!never )\bshared?\b(?! no)",
    "AI-03": r"\b(?:cannot|can't|can not) (?:turn|switch|opt|disable)\b",
    "DATA-02": r"\b(?:not|n't|not yet) (?:cover|test)|\buntested\b"}.items()}
COUNT = re.compile(r"\b(\d{1,6}) (?:out )?of (?:our |the )?(\d{1,6})\b", re.I)  # 3 of 20 laptops
EVERYONE = {"OFF-03", "PRG-03", "PRG-04", "PRG-05", "DEV-01"}
TOO_SMALL = re.compile(r"\btoo small\b|\b(?:do not|don't) need\b", re.I)
EXCEPT = re.compile(r"\b(?:except|apart from|other than)\b", re.I)
NAMES_A_GAP = re.compile(r"\b(?:not|no|except|missing|still|gaps?|lacks?|without|remain(?:s|ing)?|only|cannot)\b|n't", re.I)
NOT_YES = re.compile(r"^(?:fully |already )(?:implemented|in place|done)", re.I)

OVERPROMISES = [(label, re.compile(pattern, re.I)) for label, pattern in (
    ("100% secure", r"\b100 ?(?:%|percent) (?:secure|safe|protected|uptime|reliable)\b"),
    ("completely secure", r"\b(?:completely|totally|fully|absolutely|perfectly|always) (?:secure|safe|protected)\b"),
    ("zero risk", r"\b(?:zero|no) (?:vulnerabilities|chance|risk(?! (?:assess|regist|manag|review|owner)))\b"),
    ("unhackable", r"\b(?:un-?hackable|unbreakable|impenetrable|(?:hack|breach|bullet)[ -]?proof)\b"
                   r"|\b(?:cannot|can't|impossible to) (?:be )?(?:hack|breach|compromise|steal|stolen|leak)"),
    ("bank-level or military-grade", r"\b(?:bank|military|government)[ -]?(?:grade|level)\b"),
    ("state-of-the-art", r"\b(?:state[ -]of[ -]the[ -]art|world[ -]class|industry[ -]leading|best[ -]in[ -]class)\b"),
    ("guarantee", r"\bguarantee[sd]? (?:that|the|your|no|zero|security|safety|full|complete)\b"),
    ("always", r"\balways (?:available|online|up|patched|on time|catch\w*|detect\w*|prevent\w*)\b"),
    ("never", r"\bnever (?:been |be |get |(?:had|have) an? (?:\w+ ){0,2}|gone |go )?(?:breach|hack|compromise|incident|outage|fail|los[et]|leak|miss"
              r"|down|crash|make mistakes)"),
)]
CLAIM = re.compile(
    r"(?<!non-)(?<!non )\b(?:certified(?! (?:public|mail))|compliant(?! (?:device|laptop|endpoint|machine|browser)s?)|accredited)\b"
    r"|\b(?:have|has|hold|holds|achieved|maintain|maintains|obtained|earned|passed) (?:(?:an?|our|own|current|valid|full) )*(?:SOC ?[123]|ISO|PCI|HITRUST|FedRAMP)\b(?! readiness)"
    r"|\b(?:SOC ?[123]|ISO ?\d+|PCI(?: DSS)?|HIPAA|GDPR)[ -](?:audited|approved|attested|ready)\b"
    r"|\b(?:comply|complies|compliance) with (?=SOC|ISO|HIPAA|PCI|GDPR|HITRUST)", re.I)
STANDARD = r"SOC ?[123]|ISO(?:/IEC)? ?\d{4,5}|PCI(?: DSS)?|HITRUST|FedRAMP|HIPAA|GDPR|CCPA"
NAMED_REPORT = re.compile(rf"\b({STANDARD})\b(?:(?!{STANDARD})[^.;]){{0,25}}\b(?:report|certificate|attestation)\b", re.I)
NOT_OURS = re.compile(r"\b(?:host|hosting|provider|supplier|vendor|aws|azure|google)(?:'s\b| (?:\w+ )?(?:is|are|has|have|holds?)\b)|\bcovered by\b", re.I)
DISCLAIMER = re.compile(r"\bwe (?:are not|aren't|do not|don't|have not|haven't)\b", re.I)
ISSUER = re.compile(r"\b(?:issued|signed|audited|assessed|certified) by (?!(?i:our|us|the|my|a|an|cto|ceo|coo|founder)\b)[A-Z]")
# A "not" only cancels a claim when nothing but these words sits between them.
NEGATED = re.compile(
    r"(?:\b(?:not|never|neither|nor|without|cannot|nobody(?: is)?|no (?:system|software|product|company|vendor|service|one|app)"
    r"(?: is| can be| are)?|no(?!,))|n't)(?:[\s,/()-]|\b(?:(?:claim|say|mean|promise)(?: that)?(?: (?:we|it)(?: are| is|'re|'s)| to be)?"
    rf"|and (?={STANDARD})|{STANDARD}|type|ii?|[12]|an?|any|yet|currently|today|been|be|being|hold|have|that|as|or|nor|ever|officially"
    r"|formally|independently|fully|certified|compliant|audited|describe|call|ourselves|product)\b)*$", re.I)

SECRET = re.compile(
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bsk[-_][\w-]{16,}|\bxox[a-z]-[\w-]{10,}|\bAIza[\w-]{30,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY|\beyJ[\w-]{8,}\.[\w-]{8,}|://[^\s/:@]*:[^\s/@]+@|\bhooks\.slack\.com/services/\w|\bAccountKey=|\b(?:glpat-|npm_|whsec_)\w{16,}|[?&](?:token|key|sig|signature|password|x-amz-signature)="
    r"|\b(?:password|passwd|pass|pwd|pw|passcode|passphrase|secret|api[ _-]?key|access[ _-]?key|token)s?\b[\"']?(?: for [^.:=]{1,30}?)?(?: is\b| ?[:=]| - )[: ]*[\"']?"
    r"(?!(?:sha|aes|rsa|tls|bcrypt|argon|pbkdf|hs|rs|oauth|1password)-?\d*|\d+[ -]?(?:min|hour|day|char|month|bit|week|sec|year))(?=\S*[\d!@#$%^&*])(?=\S*[a-z])\S{6,}"
    r"|\b(?:admin|root|user(?:name)?) ?[/:] ?(?=\S*\d)(?=\S*[!@#$%^&*])\S{6,}", re.I)
RANDOM_LOOKING = re.compile(  # case matters: long runs mixing small letters, capitals and digits, or long hex
    r"(?<![\w+/])(?=[a-zA-Z+/]*\d)(?=[0-9A-Z+/]*[a-z])(?=[0-9a-z+/]*[A-Z])(?:[0-9A-Za-z+]{32,}|[0-9A-Za-z+/]{40}(?![\w+/]))|\b[0-9a-f]{32,}\b")
INTERNAL = re.compile(r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b|\barn:aws|\.internal\b", re.I)
RISKY_FILE = re.compile(r"(?:^|/)\.env|(?:^|/)id_(?:rsa|ed25519|ecdsa)|\.(?:pem|key|p12|pfx|ppk|kdbx|sql|dump|bak)$|credentials", re.I)

USUALLY_APPLIES = {"ACC-01", "ACC-02", "ACC-04", "AUTH-01", "DATA-01", "DATA-02", "ENC-01", "ENC-02", "ENC-03", "BKP-01", "BKP-02",
                   "LOG-01", "INC-01", "INC-03", "SUP-01", "OFF-01", "CHG-01", "DEL-01", "PRG-01", "PRG-02", "INC-05"}
# (question, its statuses, other question, its status, why they clash)
CLASHES = (
    ("AUTH-01", "yes", "ACC-02", "no", "MFA on every staff login, but staff share logins"),
    ("ACC-03", "yes partly", "ACC-01", "no", "access is reviewed, but there is no access list"),
    ("OFF-02", "yes", "OFF-01", "no", "closed access is double-checked, but there is no process for closing it"),
    ("BKP-02", "yes partly", "BKP-01", "no", "restores are tested, but there are no automatic backups"),
    ("BKP-03", "yes", "BKP-01", "no", "backups would survive, but there are no automatic backups"),
    ("BKP-04", "yes", "BKP-02", "no", "recovery targets are set and tested, but no restore has been tested"),
    ("LOG-02", "yes partly", "LOG-01", "no", "security logs are kept, but not recorded"),
    ("LOG-03", "yes partly", "LOG-01", "no", "alerts on security events, but the events are not recorded"),
    ("INC-02", "yes partly", "INC-01", "no", "the incident plan was practiced, but there is no plan"),
    ("DATA-04", "yes", "SUP-01", "no", "every place with customer data is mapped, but there is no supplier list"),
    ("SUP-03", "yes", "SUP-01", "no", "customers hear about new suppliers, but there is no supplier list"),
    ("CHG-02", "yes", "CHG-01", "no", "every change needs approval, but the main branch is not protected"),
    ("AI-02", "yes partly", "AI-01", "n/a", "AI supplier terms are described, but AI use is not applicable"),
    ("AI-03", "yes partly", "AI-01", "n/a", "AI features are described, but AI use is not applicable"),
    ("AI-04", "yes partly", "AI-01", "n/a", "AI permissions are described, but AI use is not applicable"),
)


class LoadError(Exception):
    """The file can't be checked. The message never includes cell contents."""


class Row(NamedTuple):
    number: int      # row number as a spreadsheet shows it
    key: str         # ACC-01 style ID, or "" when unusable
    status: str      # yes, partly, no, n/a, or "" when not understood
    cells: dict


class Finding(NamedTuple):
    row: Row
    check: str
    message: str


def clean(text: str) -> str:
    """Undo invisible characters, curly quotes and long dashes that spreadsheets add."""
    text = re.sub(r"[\u00ad\u200b-\u200f\u2060\ufeff]", "", unicodedata.normalize("NFKC", text))
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", re.sub(r"[\u2018\u2019]", "'", text))
    return re.sub(r"\s+", " ", text).strip()


def question_key(text: str) -> str:
    match = re.fullmatch(r"([A-Za-z]{1,5})[ _.-]*0*(\d{1,3})", clean(text))
    return f"{match[1].upper()}-{int(match[2]):02d}" if match else ""


def load_rows(path: Path) -> tuple[list[Row], list[str]]:
    """Return (rows, notes about what was skipped). Stops rather than guessing."""
    try:
        if not path.is_file():
            raise LoadError("the --csv file doesn't exist or isn't a regular file.")
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise LoadError('the file isn\'t UTF-8 text. In Excel, save it as "CSV UTF-8 (Comma delimited)".') from None
    except OSError as exc:
        raise LoadError(f"the file couldn't be read ({type(exc).__name__}).") from None
    if "\0" in text:
        raise LoadError("the file contains NUL bytes, so it isn't a plain CSV.")
    first = text.split("\n", 1)[0]
    delimiter = "," if "," in first else ";" if ";" in first else "\t"
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        table = list(reader)
    except csv.Error:
        raise LoadError(f"broken CSV near line {reader.line_num}. Look for a missing or extra quote mark.") from None
    if not table:
        raise LoadError("the file is empty.")
    headers = [re.sub(r"[^a-z0-9]+", "_", clean(h).lower()).strip("_") for h in table[0]]
    missing = [name for name in REQUIRED if name not in headers]
    if missing:
        raise LoadError(f"missing column(s): {', '.join(missing)}. Keep the header names from the answer library.")
    notes, rows, empty = [], [], 0
    for index, name in enumerate(headers):
        if name and headers.index(name) != index:
            raise LoadError(f"column {index + 1} has the same name as column {headers.index(name) + 1}.")
        if name in KNOWN or (not name and not any(len(r) > index and r[index].strip() for r in table[1:])):
            continue
        if LOOKS_IMPORTANT.search(name):
            raise LoadError(f"column {index + 1} looks important but isn't one this tool reads. Move its content to: {', '.join(REQUIRED)}.")
        notes.append(f"Column {index + 1}: not one this tool knows. It was only searched for passwords and keys.")
    for number, values in enumerate(table[1:], start=2):
        if not any(clean(v) for v in values):
            empty += 1
            continue
        if len(values) != len(headers):
            raise LoadError(f"row {number} has {len(values)} cells, but the header has {len(headers)}.")
        cells = {name or f"column_{i}": clean(v) for i, (name, v) in enumerate(zip(headers, values))}
        cells["files"] = values[headers.index("proof_file")]  # as typed, because file names may hold odd characters
        rows.append(Row(number, question_key(cells["question_id"]), STATUSES.get(cells["status"].lower().rstrip("."), ""), cells))
    if not rows:
        raise LoadError("the file has headers but no answers.")
    if empty:
        notes.append(f"{empty} empty row(s) were skipped.")
    return rows, notes


def iso_date(text: str) -> date | None:
    try:
        return date.fromisoformat(text) if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text) else None
    except ValueError:
        return None


def dates_in(text: str) -> list[tuple[int, date | None, date | None]]:
    """(position, first day, last day) of each date. None means it can't be read safely, like 03/04/2027."""
    found = []
    for m in WRITTEN_DATE.finditer(text):
        year = int(m["y"] or m["qy"] or m["my"] or m["only"] or 0)
        day = int(m["d"] or m["d1"] or m["d2"] or 0)
        month = int(m["m"] or 0) or (MONTHS.index(m["mon"][:3].lower()) + 1 if m["mon"] else 0)
        first, last = (int(m["q"]) * 3 - 2, int(m["q"]) * 3) if m["q"] else (month or 1, month or 12)
        try:
            start = date(year, first, day or 1)
            end = start if day else date.fromordinal(date(year + last // 12, last % 12 + 1, 1).toordinal() - 1)
        except ValueError:
            start = end = None
        found.append((m.start(), start, end))
    return found


def has_blank(text: str) -> bool:
    return bool(BLANK_LEFT.search(BRACKETS_OK.sub("", text)))


def no_proof(text: str) -> bool:
    return text.lower().rstrip(".") in EMPTY_WORDS or has_blank(text)


def claim_is_backed(answer: str, proof: str, today: date) -> bool:
    squash = lambda items: {re.sub(r"[^A-Z0-9]|DSS|IEC", "", s.upper()) for s in items}
    reported = squash(NAMED_REPORT.findall(answer)) - {"HIPAA", "GDPR", "CCPA"}
    dated = any(start and start <= today for _, start, _ in dates_in(answer))
    return bool(reported) and squash(re.findall(STANDARD, answer, re.I)) <= reported and bool(ISSUER.search(answer)) and dated and not no_proof(proof)


def check_rows(rows, today, _folder):
    out, first_seen = [], {}
    for row in rows:
        def add(check, message):
            out.append(Finding(row, check, message))
        answer, owner, proof = (row.cells[c] for c in ("answer", "owner", "proof_file"))
        if any(SECRET.search(value) or RANDOM_LOOKING.search(value) for value in row.cells.values()):
            add("possible secret", "a cell looks like it holds a password or key. Remove it, and replace the key if it was real.")
        if INTERNAL.search(answer):
            add("internal detail", "the answer shows a private address or cloud resource name.")
        if not row.key:
            add("question ID", "the question ID is blank or not like ACC-01. Keep the library's IDs, so answers can be compared.")
        elif row.key in first_seen:
            add("question ID", f"the same question is answered on row {first_seen[row.key].number}"
                + (", with a different status." if row.status != first_seen[row.key].status else "."))
        first_seen.setdefault(row.key, row)
        if not row.status:
            add("status", "the status is blank or not one of: yes, partly, no, not_applicable.")
        if (owner.lower().rstrip(".") in EMPTY_WORDS or has_blank(owner) or NOT_A_PERSON.fullmatch(owner.rstrip("."))
                or not re.search(r"[^\W\d]{2}", owner)):
            add("owner", "no person is named as owner.")
        if has_blank(answer):
            add("unfinished", "the answer still has a blank, bracket or placeholder in it.")
        elif len(re.findall(r"\w+", answer)) < 4:
            add("unfinished", "the answer is empty or too short to explain anything.")
        else:
            for message in check_wording(row, answer, today):
                add("wording", message)
        if row.status == "n/a" and (row.key in USUALLY_APPLIES or TOO_SMALL.search(answer)):
            add("not applicable", "this question applies to almost any company that hosts software. Check that it really doesn't apply.")
        for label, pattern in OVERPROMISES:
            if any(not NEGATED.search(answer[max(0, m.start() - 160):m.start()]) for m in pattern.finditer(answer)):
                add("overpromise", f'wording like "{label}" is hard to prove. Say what you do instead.')
        claims = [m for m in CLAIM.finditer(answer) if not NEGATED.search(answer[max(0, m.start() - 160):m.start()])]
        backed = claim_is_backed(answer, proof, today)
        if row.key == "PRG-02" and row.status == "yes":
            if not backed or NOT_OURS.search(answer):
                add("overpromise", "a yes here needs your own report: its name, who issued it, its date and a proof file. A supplier's report doesn't count.")
        elif claims and not backed and not (NOT_OURS.search(answer) and DISCLAIMER.search(answer)):
            add("overpromise", "claims certification or compliance without naming the report, who issued it, its date and a proof file.")
    return out, []


def check_wording(row, answer, today):
    """Yield problems where the status, the dates and the wording don't fit together."""
    dates = [(pos, start, end, answer[:pos]) for pos, start, end in dates_in(answer)]
    if any(start is None for _, start, _, _ in dates):
        yield "a date in the answer can't be read safely. Write it as YYYY-MM-DD."
    real = [d for d in dates if d[1]]
    first = FIRST_WORD.match(answer)
    if first and row.status and first.lastgroup != row.status:
        yield "the answer's first word doesn't match the status. Fix one of them, then run this again."
        return  # the checks below depend on the status
    if row.key == "INC-05" and row.status in ("yes", "no"):  # the one question where "no" is the good answer
        if row.status == "no" and not re.search(r"\b(?:aware|know|known|found)\b", answer, re.I):
            yield 'say what you checked and that you are "not aware of" an incident. Nobody can prove there was none.'
        return
    if row.status == "yes":
        counts = [(int(a), int(b)) for a, b in COUNT.findall(answer)]
        exception = EXCEPT.search(answer)
        if (YES_WITH_GAP.search(answer) or row.key in YES_BUT and YES_BUT[row.key].search(answer)
                or row.key in EVERYONE and any(a < b for a, b in counts) or row.key == "ACC-04" and any(a == b for a, b in counts)
                or any(start > today and not OPEN_ENDED.search(before) for _, start, _, before in real)
                or exception and not re.search(r"\b(?:no|nobody|none|not|only)\b", answer[:exception.start()].split(". ")[-1], re.I)):
            yield 'the status is "yes", but the answer reads like a gap or a plan.'
        limit = int(row.cells["fresh_days"]) if re.fullmatch(r"[0-9]{1,3}", row.cells["fresh_days"]) else 366
        if any(PAST_CHECK.search(before) and (today - end).days > limit for _, _, end, before in real):
            yield "the dates in the answer are older than this row's limit."
    elif row.status in ("no", "partly"):
        if row.status == "no" and NOT_YES.search(answer):
            yield 'the status is "no", but the answer says it\'s in place.'
        if row.status == "partly" and not NAMES_A_GAP.search(answer):
            yield 'the status is "partly", but the answer doesn\'t say what is missing.'
        if any(end < today and DEADLINE.search(before) for _, _, end, before in real):
            yield "a planned date in the answer has already passed."
        elif not any(end >= today for _, _, end, _ in real) and not NO_DATE_SET.search(answer):
            yield 'there is no future target date. Give one, or say "no date set yet".'


def check_proof_dates(rows, today, _folder):
    out, used = [], {}
    for row in rows:
        proof, days = row.cells["proof_file"], row.cells["fresh_days"]
        day = iso_date(row.cells["proof_date"])
        limit = int(days) if re.fullmatch(r"[0-9]{1,3}", days) and 0 < int(days) <= 366 else None
        if no_proof(proof):
            if row.status in ("yes", "partly", "") or (row.key, row.status) == ("INC-05", "no"):
                out.append(Finding(row, "proof", "no proof file is named."))
            continue
        for name in {n.lower().replace("\\", "/").removeprefix("./") for n in split_files(row)}:
            used.setdefault(name, []).append(row)
        if limit is None:
            out.append(Finding(row, "proof date", "fresh_days must be a whole number from 1 to 366."))
        if day is None:
            out.append(Finding(row, "proof date", "the proof date is missing or not YYYY-MM-DD. Spreadsheets often change date formats when they save."))
        elif day > today:
            out.append(Finding(row, "proof date", "the proof date is in the future."))
        elif limit and (today - day).days > limit:
            out.append(Finding(row, "proof date", f"the proof is {(today - day).days} days old. The limit on this row is {limit}."))
    for shared in used.values():
        if len(shared) > 3:
            numbers = ", ".join(str(r.number) for r in shared)
            out.append(Finding(shared[0], "proof", f"one file is the proof for {len(shared)} answers (rows {numbers}). Check that it proves each one."))
    return out, []


def split_files(row: Row) -> list[str]:
    return [part.strip() for part in re.split(r"[;\r\n]", row.cells["files"]) if part.strip()]


def check_proof_files(rows, _today, folder):
    named = [(row, name) for row in rows if not no_proof(row.cells["proof_file"]) for name in split_files(row)]
    out, notes, root = [], [], None
    for row, name in named:
        if RISKY_FILE.search(name.replace("\\", "/")):
            out.append(Finding(row, "possible secret", "the proof looks like a key, settings file or database copy. Don't send it."))
    if folder is None:
        return out, ["Proof files: no --proof-dir was given, so nothing shows that they exist."] if named else []
    if not folder.is_dir():
        return out, ["Proof files: the --proof-dir folder doesn't exist or isn't a folder."]
    root = folder.resolve()
    for row, name in named:
        if re.match(r"\w+://", name) or name.lower().startswith("www."):
            notes.append(f"Row {row.number}: the proof is a web link, and this tool doesn't go online.")
            continue
        path = Path(name.replace("\\", "/"))
        try:
            target = (root / path).resolve()
            if path.is_absolute() or name.startswith("~") or re.match(r"[A-Za-z]:", name) or not target.is_relative_to(root):
                out.append(Finding(row, "proof", "the proof file is outside the proof folder."))
            elif not stat.S_ISREG(target.stat().st_mode):
                out.append(Finding(row, "proof", "the proof is a folder or special file. Name one file."))
            elif target.stat().st_size == 0:
                out.append(Finding(row, "proof", "the proof file is empty."))
        except (FileNotFoundError, NotADirectoryError):
            out.append(Finding(row, "proof", "the proof file isn't in the proof folder."))
        except (OSError, RuntimeError, ValueError):
            notes.append(f"Row {row.number}: the proof file couldn't be opened.")
    return out, notes


def check_clashes(rows, _today, _folder):
    out, skipped, by_key = [], [], {}
    for row in rows:
        by_key.setdefault(row.key, []).append(row)
    for key_a, statuses, key_b, status_b, why in CLASHES:
        pairs = [(a, b) for a in by_key.get(key_a, []) for b in by_key.get(key_b, [])]
        if not pairs or any(not a.status or not b.status for a, b in pairs):
            skipped.append(f"{key_a} with {key_b}")
        out += [Finding(a, "clash", f"doesn't fit with row {b.number} ({key_b}): {why}.")
                for a, b in pairs if a.status in statuses.split() and b.status == status_b]
    notes = [f"{len(skipped)} of {len(CLASHES)} comparisons between answers: a question is missing, or its status isn't clear."] if skipped else []
    return out, notes


def check_library(rows, _today, _folder):
    with LIBRARY.open(encoding="utf-8", newline="") as handle:
        library = [item["question_id"] for item in csv.DictReader(handle)]
    gone = [key for key in library if key not in {row.key for row in rows}]
    return [], [f"{len(gone)} of the library's {len(library)} questions aren't in this file: {', '.join(gone)}."] if gone else []


CHECKS = (("answers", check_rows), ("proof dates", check_proof_dates), ("proof files", check_proof_files), ("comparisons", check_clashes),
          ("library questions", check_library))


def run_checks(rows, today, folder=None, notes=(), checks=CHECKS) -> tuple[list[Finding], list[str]]:
    """Run every check. A check that crashes is reported, and earlier findings are kept."""
    findings, skipped = [], list(notes)
    for name, check in checks:
        try:
            found, notes_from_check = check(rows, today, folder)
        except (Exception, SystemExit) as exc:
            skipped.append(f"The {name} check stopped early ({type(exc).__name__}), so its results are missing.")
            continue
        findings += found
        skipped += notes_from_check
    return sorted(findings, key=lambda f: f.row.number), skipped


def format_report(rows, findings, skipped, today, demo=False) -> str:
    lines = ["Demo: the company, people and files are made up, and the answers were written to fail."] if demo else []
    lines += [f"Answers read: {len(rows)}. Proof age counted up to {today}.", ""]
    if findings:
        lines.append(f"Result: {len(findings)} problem(s) in {len({f.row.number for f in findings})} of {len(rows)} answers" + (", and some things couldn't be checked." if skipped else "."))
    else:
        lines.append("Result: no problems found by these checks" + (", but some things couldn't be checked." if skipped else "."))
    lines += [f"  row {f.row.number:<3} {f.row.key or '(no ID)':<8} {f.check}: {f.message}" for f in findings]
    if skipped:
        lines += ["", "Couldn't check:"] + [f"  - {note}" for note in skipped]
    lines += ["", "Never checked by this tool:",
              "  - whether an answer is true, or its proof file supports it (files are not opened)",
              "  - whether a proof file is safe to send",
              "  - whether a customer will accept the answer"]
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check filled-in security answers for common mistakes.", allow_abbrev=False)
    parser.add_argument("--csv", type=Path, metavar="FILE", help="your answers (default: the made-up demo)")
    parser.add_argument("--proof-dir", type=Path, metavar="FOLDER", help="folder that holds your proof files")
    parser.add_argument("--as-of", metavar="YYYY-MM-DD", help="count proof age up to this day (default: today)")
    args = parser.parse_args(argv)
    demo = args.csv is None
    if demo and args.proof_dir:
        parser.error("--proof-dir needs --csv")
    today = iso_date(args.as_of) if args.as_of is not None else DEMO_DAY if demo else date.today()
    if today is None:
        parser.error("--as-of must be a real date written as YYYY-MM-DD")
    try:
        rows, notes = load_rows(DEMO / "answers.csv" if demo else args.csv)
    except LoadError as exc:
        print(f"Couldn't check anything: {exc}", file=sys.stderr)
        return 2
    findings, skipped = run_checks(rows, today, DEMO / "proof" if demo else args.proof_dir, notes)
    print(format_report(rows, findings, skipped, today, demo))
    return 1 if findings else 2 if skipped else 0


if __name__ == "__main__":
    raise SystemExit(main())
