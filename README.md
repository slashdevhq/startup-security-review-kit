<a href="https://slashdev.io/playbooks/soc2-enterprise-security-reviews-ai-products"><img src="assets/banner.jpg" alt="Answer a customer security questionnaire: 57 common questions, 10 gaps to fix first, 2 one-page templates and an offline answer checker. By Slashdev" width="100%"></a>

# How to answer a customer security questionnaire at a small software company

**Answer only what is true today, name one owner for each answer, back every "yes" with dated proof, and give every "no" a plan or an honest "no date yet".** To do it quickly, write each answer once in a library you keep, then copy from it for the next customer.

This kit is for a founder or head of engineering with no security team. You get [57 common questions](#the-57-question-library) with starter wording for "yes", "partly" and "no", a [fix-first plan](#fix-first-10-gaps-that-block-deals), a [one-page security summary](templates/security-summary.md), a [one-page incident plan](templates/incident-plan.md), and a small offline [checker](#check-your-answers) that looks for common mistakes. If you sell an AI product, our playbook on [what large buyers' security teams ask AI companies](https://slashdev.io/playbooks/soc2-enterprise-security-reviews-ai-products) goes deeper on that part.

*General information, not legal or audit advice. Slashdev isn't an auditor.*

**On this page:** [What to do this week](#what-to-do-this-week) · [The library](#the-57-question-library) · [Saying no](#how-to-say-no-well) · [Fix first](#fix-first-10-gaps-that-block-deals) · [Never send](#what-never-to-send) · [Checker](#check-your-answers) · [SOC 2 and ISO 27001](#before-you-pay-for-a-soc-2-or-iso-27001-project) · [Questions](#common-questions) · [Testing](#how-we-wrote-and-tested-this)

---

## What to do this week

<img src="assets/review-steps.jpg" alt="Four steps to an honest answer. 1: pick yes, partly or no, with one person's name on each. 2: attach a dated file for each yes, with names, IDs and secrets hidden. 3: run the checker and have a second person read it all. 4: send it with your one-page summary and keep a copy." width="100%">

1. **Ask two questions first.** When do they need it, and will they accept a one-page summary with your standard answers instead of their own spreadsheet? If not, ask which questions could stop the deal.
2. **Copy the library** to a private folder outside this repo and keep every row. Work in an .xlsx file, so dates and columns survive, and export a CSV only at the end. For each question, pick "yes", "partly" or "no", and put one person's name on it.
3. **Fill the blanks with facts.** If you have to ask "do we really do that?", go and look. A "yes" that covers only some systems is a "partly".
4. **Collect proof in one folder**, with a date on each file. Hide anything that shouldn't leave the company ([list below](#what-never-to-send)).
5. **Run the checker**, then have a second person read every answer and open every proof file.
6. **Send the answers with your summary**, and keep a copy of exactly what you sent. The customer may treat it as a promise, so have a lawyer look if it becomes part of the contract.

**Next time,** check that each answer is still true, refresh its proof, then run the checker again.

---

## The 57-question library

Open [`templates/answer-library.csv`](templates/answer-library.csv) in any spreadsheet. The questions are in our own words, not copied from any questionnaire. Yours will be worded differently, so match by meaning.

**Check which way each question points before you copy a "yes" or "no".** In our library "yes" is the good answer, except for INC-05, which asks about past incidents. A customer may ask "Do you use real data in testing?" where we ask if you keep it out. Then your "yes" becomes their "no".

| Topic | Questions | What the customer wants to know |
|---|---:|---|
| Access | 4 | Who can reach our data, and do you check? |
| Sign-in | 3 | Would one stolen password be enough? |
| Data storage | 4 | Where is our data, and could another customer see it? |
| Encryption | 4 | Can a stolen copy be read? |
| Devices and servers | 2 | Are your machines protected and updated? |
| Backups | 5 | Have you proved you can recover? |
| Logging | 4 | Could you tell what happened? |
| Incident response | 5 | Do you have a plan, and will you tell us? |
| Suppliers | 3 | Who else gets our data? |
| Staff leaving | 3 | Can a former employee still get in? |
| Code changes | 5 | Can one person break or change the live product? |
| AI use | 4 | Does our data go to AI companies? |
| Deletion | 3 | If we leave, does our data go? |
| Security program | 8 | Who is in charge, who tested you, and are you insured? |

Each row says what the customer is really asking, what proof to attach, who could own it and how many days the proof stays fresh (our suggestion).

**Every fact is a blank.** Here is the "yes" pattern for testing backups:

> Yes. We restored our newest database backup and [FILL IN: files] into [FILL IN: separate test system] on [FILL IN: YYYY-MM-DD]. It worked and took [FILL IN: time]. We checked the result by [FILL IN: row counts, opening files, signing in].

We worded each "yes" for the good case only. If you have to change the words around a blank to make them true, your answer is "partly" or "no".

**Proof has to prove the answer.** A policy says what should happen. A setting shows what's switched on. A dated record shows that it happened. For "do you test restores?", only the record is enough.

Words you'll meet: **MFA** is a second check after the password, such as a passkey or an app. **SSO** lets a customer's staff sign in with their company login. A **penetration test** is when an outside company tries to break in, with your permission, and reports what it found.

---

## How to say "no" well

A clear "no" gives the customer something to work with. A "yes" that turns out to be false costs you their trust, and may cause a contract problem. Use four parts:

1. **The fact.** "Not today."
2. **What lowers the risk now.** Only what you really do.
3. **The plan and a date**, if your team agreed to one. If not, write "no date set yet".
4. **A person to talk to.**

Two examples from a made-up company. Don't copy the facts:

> **Do you support single sign-on?** Not today. Customers sign in with a password and an authenticator app, and their admin can make the app required for everyone. We plan to add SSO by 2027-06-30. Our head of engineering can walk you through it.

> **Do you have your own SOC 2 report?** Not today. Our hosting provider has its own report, which covers their data centers and not our product or staff. We can share our security summary, our last restore test and our access review. There's no date set yet for an audit.

---

## Fix first: 10 gaps that block deals

This order is our judgment, not a statistic. Your customer's list comes first if it's different.

<img src="assets/fix-first.jpg" alt="The 10 gaps in four groups. Sign-in: require MFA, end shared logins, close leavers' access. Customer data: test a restore, keep customers apart, test deletion. Code and AI: move keys out of code, require approval, list AI tools. Paperwork: write the incident plan and list every supplier with customer data." width="100%">

1. **MFA is optional for staff.** Require it on email, cloud, code, admin tools and the password manager. Prefer passkeys or hardware keys, then authenticator apps. Keep text-message codes as a last resort.
2. **People share production logins.** Give each person their own. Lock away the emergency login, limit who can use it, and write down each use.
3. **Nobody has tested a restore.** Restore a recent backup into a separate system, time it, check the data, and save the notes.
4. **You can't show that customers are kept apart.** Write one page on how it works. Add an automatic test that signs in as one customer, asks for another's data and must be refused. Cover files, search and exports too.
5. **Passwords or keys are in the code.** Move them to a secrets tool and replace each one. Deleting a key from the code isn't enough, because it stays in the history.
6. **Access stays open after people leave.** Use one checklist for staff and contractors, and have a second person check it the next day.
7. **There's no incident plan.** Fill in [our one-page plan](templates/incident-plan.md), then practice it for an hour with a made-up leak.
8. **One person can change the live product alone.** Block direct changes to the main branch and require a second person's approval. Check who can skip the rule.
9. **Nobody knows which AI tools get customer data.** List them and read the terms for the exact plan you pay for. Not training on your data and not storing it are two separate promises.
10. **There's no supplier list, and deletion is untested.** List every company that gets customer data. Then delete a made-up customer and look for what was left in files, search, logs and backups.

---

## What never to send

- **Passwords, keys, tokens or settings files**, even "just for the review" or with parts covered. If one slips out, replace it at once.
- **Screenshots you haven't cleaned.** Look for staff names and emails, account IDs, internal addresses, open browser tabs and other customers. Cover them with solid boxes and export a new flat image, because blur and removable shapes can be undone.
- **A full penetration test report without a confidentiality agreement.** Offer the tester's summary letter first.
- **Other customers' names, data or tickets.**
- **Raw logs, database copies or detailed network maps.** Send a few cleaned lines or a simple diagram.
- **A list of your open weaknesses.** Share counts and your target fix times.
- **A supplier's report as if it were yours.** Say whose it is, and check that their terms let you share it.

Proof needs the same care as the answers. Send it through a link that needs a sign-in and that you can switch off, not as an email attachment that gets forwarded.

---

## Check your answers

The checker is a small Python program that reads your filled-in library and lists common mistakes. You need Python 3.10 or newer and nothing else. It makes no network calls and doesn't change your files.

```bash
git clone https://github.com/slashdevhq/startup-security-review-kit.git
cd startup-security-review-kit
python3 checker/check.py
```

That runs a demo. The company, people and files are made up, and the answers were written to fail:

```text
Demo: the company, people and files are made up, and the answers were written to fail.
Answers read: 14. Proof age counted up to 2026-12-19.

Result: 15 problem(s) in 10 of 14 answers, and some things couldn't be checked.
  row 3   ACC-02   owner: no person is named as owner.
  row 3   ACC-02   wording: a planned date in the answer has already passed.
  row 4   AUTH-01  clash: doesn't fit with row 3 (ACC-02): MFA on every staff login, but staff share logins.
  row 5   ENC-01   overpromise: wording like "100% secure" is hard to prove. Say what you do instead.
  row 5   ENC-01   overpromise: wording like "bank-level or military-grade" is hard to prove. Say what you do instead.
  row 6   ENC-02   proof: the proof file isn't in the proof folder.
  row 7   ENC-03   possible secret: a cell looks like it holds a password or key. Remove it, and replace the key if it was real.
  row 9   BKP-02   proof date: the proof is 413 days old. The limit on this row is 90.
  row 9   BKP-02   clash: doesn't fit with row 8 (BKP-01): restores are tested, but there are no automatic backups.
  row 10  LOG-01   wording: the status is "partly", but the answer doesn't say what is missing.
  row 10  LOG-01   wording: there is no future target date. Give one, or say "no date set yet".
  row 10  LOG-01   proof: no proof file is named.
  row 11  INC-01   proof: the proof file is empty.
  row 13  OFF-01   overpromise: claims certification or compliance without naming the report, who issued it, its date and a proof file.
  row 14  CHG-01   wording: the status is "yes", but the answer reads like a gap or a plan.

Couldn't check:
  - Row 12: the proof is a web link, and this tool doesn't go online.
```

We left out the list of library questions missing from this short file, a note about comparisons that couldn't run, and the closing lines about what the tool never checks.

For your own answers, export the finished spreadsheet as "CSV UTF-8" and run:

```bash
python3 checker/check.py --csv path/to/my-answers.csv --proof-dir path/to/my-proof
```

Keep the question IDs and column names. For more than one proof file, put a semicolon between the names. Format the date columns as text, so `2026-12-01` doesn't turn into `12/1/2026`.

| It looks for | For example |
|---|---|
| Unfinished answers | A blank left in, a one-word answer, no owner, or "the team" as owner |
| Weak proof | None named, missing, empty, too old, dated in the future, or one file used for more than three answers |
| Wording that doesn't fit | A first word that doesn't match the status, "yes" for something planned, "partly" without what's missing, "no" without a date, or a date that has passed |
| Promises you can't prove | "100% secure", "bank-level", "never been breached", or "certified" without a named report, issuer, date and proof file. A supplier's report doesn't count as yours |
| Missing questions | Any library question that isn't in your file |
| Answers that clash | "Yes, we test restores" with "no, we have no automatic backups" |
| Secrets | Text that looks like a password or key. It tells you the row and doesn't print the text |

**The best result is "no problems found by these checks".** That doesn't mean your company is secure or that the answers are true. It means this list of mistakes wasn't found. The tool doesn't open proof files, follow web links or understand your systems. It only knows the wording we gave it, in English. The exit code is 1 for problems, 2 if something couldn't be checked, and 0 otherwise.

---

## Before you pay for a SOC 2 or ISO 27001 project

Both involve an outside firm looking at your company, and both take money and your team's time. Ask these first:

1. **Which deals are waiting for it?** Ask each customer if a clear summary, good proof and a call are enough for now.
2. **Which one do they want, and which type?** A SOC 2 Type 1 report looks at one point in time. Type 2 looks at a period. Get the answer in writing.
3. **What will it cover?** Decide which products, systems and people are included before you ask for a price.
4. **What does two years cost?** Add the audit firm, any software, any testing and your team's hours.
5. **Who does the work after the audit?** Access reviews, restore tests and supplier checks keep going.
6. **Who signs the report?** Ask for the firm's name and check that it's allowed to do this work. Choose the firm before the software, and ask if it accepts that software's evidence.
7. **What can we say meanwhile?** "Started" isn't "certified". Agree on the wording with the firm.

---

## Common questions

**Will a "no" lose the deal?**
It can, if the customer needs that item. Ask which questions are firm requirements. For the rest, what you do today and a real plan give them something to accept.

**Can we write "not applicable"?**
Yes, if you explain why. "We have no AI features and staff may not use AI tools" is a reason. "We're too small" isn't. Backups, access and incident plans apply to almost any company that hosts software.

**Can we use our cloud provider's SOC 2 report?**
Only as proof about them. It doesn't cover your code, your staff or how you set up their service.

**Can AI fill in the questionnaire for us?**
It can match questions to your library and tidy the wording. It can't know what's true, so a person must check every line. Don't paste private details into a tool your own AI rules don't allow.

**How fast should we promise to report a breach?**
Ask a lawyer. It depends on your contracts and on the law where you and your customers are. We left the number blank on purpose.

---

## How we wrote and tested this

- **The guide, library and templates are our own judgment.** We didn't survey buyers or audit firms, and a customer may want something else.
- **The checker has 34 automated tests.** They cover the exact demo report, honest and risky sentences, made-up secrets, odd spreadsheets, dates and proof files. They passed on a Mac with Python 3.10, 3.12 and 3.14. Not tried: Windows, Linux, or files saved by Excel or Google Sheets.
- **The tests don't cover every word it knows.** We ran 361 copies of the checker, each with one small change, mostly a dropped word. The tests noticed 102 of them. So treat the word lists as examples.
- **It misses a lot.** It can't spot a false answer such as "We test restores every month", if a fresh file is named. It also misses proof about something else, "MFA is available to staff who want it", "Access is closed within 90 days", plain negatives such as "We have no cyber insurance" marked yes, an insurance policy that has ended, clashes outside our 15 pairs, blanks typed as "..." or in round brackets, PINs, and letters-only passwords.
- **It raises false alarms too.** A code commit number can look like a key, and a careful answer with an exception in it can look like a gap.

Run the tests with `python3 -m unittest discover -s checker`. **Found a mistake?** [Tell us](CONTRIBUTING.md), without real answers or customer names.

---

## Who makes this

**[Slashdev](https://slashdev.io) is an AI-first software development company.**

| If you need | Start here |
|---|---|
| To get an AI product through a large customer's review | [Security reviews for AI products](https://slashdev.io/playbooks/soc2-enterprise-security-reviews-ai-products) |
| To show that customers can't see each other's data | [Separating customers' data, and testing it](https://slashdev.io/playbooks/multi-tenant-data-isolation-rls-audits-ai-saas) |
| To keep company data under control when you use AI | [AI security and governance](https://slashdev.io/enterprise-ai/enterprise-ai-security-soc2-vpc-governance) |
| To design financial software with audits in mind | [Financial software architecture](https://slashdev.io/fintech/soc2-pci-dss-financial-software-architecture) |

Want help closing the gaps in your product? **[Book a call](https://slashdev.io/book)**.

---

## License

The guide and templates are under [CC BY 4.0](LICENSE): use them anywhere, with credit and a link to Slashdev. Everything in `checker/` is under the [MIT License](LICENSE-CODE).
