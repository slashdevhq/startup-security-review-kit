"""Tests for check.py. Run with: python3 -m unittest discover -s checker"""
from __future__ import annotations

import ast
import csv
import io
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import check  # noqa: E402

TODAY = date(2026, 12, 19)
HEADER = list(check.REQUIRED)
GOOD = ["ACC-01", "yes", "The list is kept in Example IAM and covers all servers.", "Demo Person A", "a.txt", "2026-12-01", "90"]
NEVER = """
Never checked by this tool:
  - whether an answer is true, or its proof file supports it (files are not opened)
  - whether a proof file is safe to send
  - whether a customer will accept the answer
"""
DEMO_REPORT = """Demo: the company, people and files are made up, and the answers were written to fail.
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
  - 13 of 15 comparisons between answers, because a question or its status is missing: ACC-03 with ACC-01, OFF-02 with OFF-01, BKP-03 with BKP-01, BKP-04 with BKP-02, LOG-02 with LOG-01, LOG-03 with LOG-01, INC-02 with INC-01, DATA-04 with SUP-01, SUP-03 with SUP-01, CHG-02 with CHG-01, AI-02 with AI-01, AI-03 with AI-01, AI-04 with AI-01.
""" + NEVER
# 413 days: 2025-11-01 to 2026-11-01 is 365, plus 48 more to 2026-12-19 (29 left in November + 19).

# status | answer. Ordinary honest answers that must get no finding at all.
HONEST = """
yes|No one shares a login. Each person signs in through Example ID.
yes|We do not have a shared login on any server.
yes|We never store passwords in plain text.
yes|Backups are always encrypted before upload.
yes|Support staff never see card numbers, because our payment supplier handles them.
yes|We will tell affected customers as soon as we confirm an incident.
yes|The most recent restore test was on 2026-11-02.
yes|Reviews happen every quarter. The next one is on 2027-01-15.
yes|Only compliant devices can connect to production.
yes|No one has production access except two engineers.
yes|These are targets, not guarantees of recovery time.
yes|No system is 100% secure, but we test ours every month.
yes|We can't claim to be unhackable, so we test every release.
yes|We have no risk assessment older than one year.
yes|We are not certified. Our host has its own report.
yes|We are not SOC 2, ISO 27001 or HIPAA certified.
yes|We are neither certified nor compliant with any named standard.
yes|We don\u2019t claim that we are HIPAA compliant.
yes|Each server has a valid TLS certificate from our provider.
yes|We read our host's SOC 2 report on 2026-11-01.
yes|Our host is SOC 2 certified under a SOC 2 report issued by Example Auditors on 2026-05-01.
yes|Passwords: minimum 12 characters, checked against leaked lists.
yes|The token is SHA256 hashed before it is stored.
yes|We run version 18.2.26 of the framework on every server.
yes|Releases use zero-downtime deploys with two approvals.
yes|MFA is optional for customers, and admins can require it.
yes|Read the [supplier page](https://example.com/suppliers) for the list.
no|Not today. We review changes by hand. Target date: 2026-12-19.
no|Not today. We plan to finish this in Q4 2026 with our host.
no|Not today. We plan to finish this by March 2027 at the latest.
no|We do not offer this and it is not on our roadmap.
no|Not today. Backups are manual. Target date to finish: no date set yet.
partly|Databases are covered. Files are not. Last test on 2026-09-01, next by 2027-02-01.
not_applicable|We have no AI features and staff may not use AI tools.
""".strip().splitlines()

# check | start of the message | status | answer. Each must get exactly this one finding.
RISKY = """
unfinished|the answer still|yes|Uses [FILL IN: tool] in production today.
unfinished|the answer still|yes|Uses FILL IN: tool in production today.
unfinished|the answer still|yes|We keep it in <tool name> for all staff.
unfinished|the answer still|yes|The list is kept in TBD by our CTO.
unfinished|the answer still|yes|The last check was on YYYY-MM-DD by the CTO.
unfinished|the answer still|yes|Write to security@yourdomain.com with any report.
unfinished|the answer still|yes|We keep the list in #REF! for staff.
unfinished|the answer is empty|yes|Yes.
unfinished|the answer is empty|not_applicable|N/A
wording|the status is "yes"|yes|We plan to do this in the spring.
wording|the status is "yes"|yes|No, we are still looking for a tool.
wording|the status is "yes"|yes|MFA will be enabled for all staff shortly.
wording|the status is "yes"|yes|Most staff use MFA on their accounts.
wording|the status is "yes"|yes|All admins use MFA except the old server.
wording|the status is "yes"|yes|MFA for staff is optional on email.
wording|the status is "yes"|yes|The first test is set for 2027-02-01 with staff.
wording|the status is "yes"|yes|MFA isn't enforced on the support tool.
wording|the status is "yes"|yes|One shared login is still used by three people.
wording|the answer says something was last done|yes|The last restore test was on 2024-02-01 and it worked.
wording|the status is "no"|no|Yes, this is in place. Reviewed until 2027-01-01.
wording|the status is "partly"|partly|Our main database is covered. Target date: 2027-02-01.
wording|there is no future target|no|We don't have this and it isn't a concern.
wording|there is no future target|partly|Files are not covered. Databases were tested in May 2026.
wording|a planned date|no|Not today. We planned to finish by 2026-12-18 at the latest.
wording|a planned date|no|Not today. We will finish by Q3 2026. The contract runs to 2027-05-01.
overpromise|wording like "100% secure"|yes|No doubt we are 100% secure here.
overpromise|wording like "100% secure"|yes|We are not certified and 100% secure on every server.
overpromise|wording like "completely secure"|yes|Your data is completely safe with our team.
overpromise|wording like "zero risk"|yes|There is zero risk of data loss.
overpromise|wording like "unhackable"|yes|Our data cannot be hacked by anyone outside.
overpromise|wording like "bank-level|yes|We use military-grade encryption for all files.
overpromise|wording like "state|yes|We use state-of-the-art encryption for all files.
overpromise|wording like "guarantee"|yes|We guarantee that your data stays private.
overpromise|wording like "always"|yes|Our platform is always available to customers.
overpromise|wording like "never"|yes|We have never had a security incident.
overpromise|claims|yes|We're certified per our CTO 2026.
overpromise|claims|yes|We have SOC 2 and can share it.
overpromise|claims|yes|We comply with HIPAA in all our work.
overpromise|claims|yes|To your question: no, fully certified by the best.
overpromise|claims|yes|We are not just compliant, we go further.
overpromise|claims|yes|We are not certified for A and we are certified for B.
overpromise|claims|yes|We are cer\u200btified and it is great.
overpromise|claims|yes|We are HIPAA certified under a SOC 2 report issued by Example Auditors on 2026-05-01.
overpromise|claims|yes|We are ISO 27001 certified under a SOC 2 report issued by Example Auditors on 2026-05-01.
overpromise|claims|yes|We hold a HIPAA certificate, so we are certified. It was issued by Example Auditors on 2026-05-01.
overpromise|claims|not_applicable|We are SOC 2 certified under a SOC 2 report issued by Example Auditors on 2027-05-01.
overpromise|claims|yes|We are \uff43ertified and it is great.
overpromise|claims|yes|We are SOC 2 certified under a SOC 2 report issued by Our CTO on 2026-05-01.
overpromise|claims|yes|We are SOC 2 certified under a SOC 2 report issued by Example Auditors.
possible secret|a cell looks|yes|Log in to the server with password: hunter2 please.
possible secret|a cell looks|yes|The key is AKIAABCDEFGHIJKLMNOP for the bucket.
possible secret|a cell looks|yes|Use postgres://app:s3cr3t@db.example.com/main to connect here.
possible secret|a cell looks|yes|The value q9Zt4Lm2Xc7Vb1Np6Rk8Ws3Yd5Hf0JgA opens the vault.
internal detail|the answer shows|yes|The database sits at 10.0.4.12 behind the firewall.
""".strip().splitlines()


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.proof = self.tmp / "proof"
        self.proof.mkdir()
        (self.proof / "a.txt").write_text("demo\n")

    def run_csv(self, *rows, header=HEADER, raw=None, proof=True, delimiter=","):
        """Run the program on these rows. Returns (exit code, printed report, errors)."""
        path, buffer = self.tmp / "in.csv", io.StringIO()
        csv.writer(buffer, delimiter=delimiter).writerows([header, *rows])
        path.write_bytes(raw if raw is not None else buffer.getvalue().encode("utf-8"))
        args = ["--csv", str(path), "--as-of", str(TODAY)] + (["--proof-dir", str(self.proof)] if proof else [])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = check.main(args)
        return code, out.getvalue(), err.getvalue()

    def problems(self, *rows, **options):
        """The printed problem lines as (row, check, message)."""
        found = re.findall(r"^  row (\d+) +(?:\(no ID\)|\S+) +([\w ]+): (.*)$", self.run_csv(*rows, **options)[1], re.M)
        return [(int(number), name, message) for number, name, message in found]


def row(**changes):
    return [changes.get(name, value) for name, value in zip(HEADER, GOOD)]


class Report(Case):
    def test_demo_prints_exactly_this(self):
        done = subprocess.run([sys.executable, "-B", str(HERE / "check.py")], capture_output=True, text=True)
        self.assertEqual((done.stdout, done.stderr, done.returncode), (DEMO_REPORT, "", 1))

    def test_best_result_is_modest(self):
        keys = sorted({k for clash in check.CLASHES for k in (clash[0], clash[2])})
        for index in range(len(keys)):
            (self.proof / f"{index}.txt").write_text("demo\n")
        code, out, _ = self.run_csv(*[row(question_id=k, proof_file=f"{i}.txt") for i, k in enumerate(keys)])
        self.assertEqual(out, "Answers read: 24. Proof age counted up to 2026-12-19.\n\n"
                              "Result: no problems found by these checks.\n" + NEVER)
        self.assertEqual((code, len(keys)), (0, 24))
        self.assertIsNone(re.search(r"\b(?:secure|ready|pass(?:ed)?|compliant|all clear)\b", out, re.I))

    def test_skipped_checks_are_named_and_exit_2(self):
        code, out, _ = self.run_csv(GOOD, proof=False)
        self.assertEqual(code, 2)
        self.assertIn("Result: no problems found by these checks, but some things couldn't be checked.\n", out)
        self.assertIn("  - Proof files: no --proof-dir was given, so nothing shows that they exist.\n", out)
        self.assertIn("  - 15 of 15 comparisons between answers", out)

    def test_missing_proof_folder_keeps_other_findings(self):
        (self.proof / "a.txt").unlink()
        self.proof.rmdir()
        code, out, _ = self.run_csv(row(owner=""))
        self.assertEqual(code, 1)
        self.assertIn("owner: no person is named as owner.", out)
        self.assertIn("  - Proof files: the --proof-dir folder doesn't exist or isn't a folder.", out)

    def test_crashing_check_is_reported_without_its_text(self):
        (self.tmp / "in.csv").write_text(",".join(HEADER) + "\n" + ",".join(row(owner="TBD")))
        rows, _ = check.load_rows(self.tmp / "in.csv")
        for error in (RuntimeError("hunter2"), SystemExit("hunter2")):
            def crash(*_):
                raise error
            findings, skipped = check.run_checks(rows, TODAY, checks=(("answers", check.check_rows), ("proof", crash)))
            report = check.format_report(rows, findings, skipped, TODAY)
            self.assertIn("owner: no person is named", report)
            self.assertIn(f"The proof check stopped early ({type(error).__name__}), so its results are missing.", report)
            self.assertNotIn("hunter2", report)

    def test_nothing_from_a_cell_is_ever_printed(self):
        secret = "password=Zebra-4417"
        for name in HEADER:
            code, out, err = self.run_csv(row(**{name: secret}))
            self.assertEqual(code, 1, name)
            self.assertIn("possible secret", out, name)
            self.assertNotIn("Zebra", out + err, name)
        for raw in (f"{secret}\n1\n", f'{",".join(HEADER)}\n"{secret}', f'{",".join(HEADER)}\n{secret}\n', f'{",".join(HEADER)},{secret} owner\n'):
            code, out, err = self.run_csv(raw=raw.encode())
            self.assertEqual((code, out), (2, ""))
            self.assertTrue(err.startswith("Couldn't check anything: "))
            self.assertNotIn("Zebra", err)

    def test_changes_no_files_and_uses_no_network(self):
        (self.tmp / "in.csv").write_text(",".join(HEADER) + "\n" + ",".join(GOOD))
        state = lambda: {p: (p.stat().st_mtime_ns, p.is_file() and p.read_bytes()) for p in self.tmp.rglob("*")}
        before = state()
        subprocess.run([sys.executable, "-B", str(HERE / "check.py"), "--csv", "in.csv", "--proof-dir", "proof"], cwd=self.tmp, capture_output=True)
        self.assertEqual(before, state())
        tree = ast.parse((HERE / "check.py").read_text(encoding="utf-8"))
        imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        imports |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imports, {"__future__", "argparse", "csv", "io", "re", "stat", "sys", "unicodedata", "datetime", "pathlib", "typing"})


class Wording(Case):
    def test_honest_answers_get_no_finding(self):
        for line in HONEST:
            status, answer = line.split("|", 1)
            with self.subTest(answer):
                self.assertEqual(self.problems(row(question_id="XX-01", status=status, answer=answer)), [])

    def test_risky_answers_get_exactly_their_finding(self):
        for line in RISKY:
            name, start, status, answer = line.split("|", 3)
            with self.subTest(answer):
                found = self.problems(row(question_id="XX-01", status=status, answer=answer))
                self.assertEqual([f[:2] for f in found], [(2, name)])
                self.assertTrue(found[0][2].startswith(start), found)

    def test_dates_nobody_can_read_safely(self):
        for text in ("03/04/2027", "2027-02-30"):
            found = [f[2] for f in self.problems(row(status="no", answer=f"Not today. We will finish by {text} at the latest."))]
            self.assertEqual(found, ["a date in the answer can't be read safely. Write it as YYYY-MM-DD.",
                                     'there is no future target date. Give one, or say "no date set yet".'])

    def test_backed_claim_still_needs_a_proof_file(self):
        answer = "Our host is SOC 2 certified under a SOC 2 report issued by Example Auditors on 2026-05-01."
        names = [f[1] for f in self.problems(row(answer=answer, proof_file="pending"))]
        self.assertEqual(names, ["overpromise", "proof"])


class Cells(Case):
    def test_status_spellings(self):
        for text in ("Yes ", "Y", "YES", "\u00a0yes"):
            self.assertEqual(self.problems(row(status=text)), [], text)
        for text in ("N/A", "Not Applicable"):
            self.assertEqual(self.problems(row(question_id="AI-01", status=text, proof_file="")), [], text)
        self.assertEqual(self.problems(row(status="Partial", answer="MFA is not enforced on email. No date set yet.")), [])
        for text in ("", "maybe", "TRUE", "yes/no"):
            self.assertEqual([f[1] for f in self.problems(row(status=text))], ["status"], text)

    def test_not_applicable_on_a_basic_question(self):
        self.assertEqual([f[1] for f in self.problems(row(question_id="INC-01", status="n/a"))], ["not applicable"])

    def test_owner_must_be_a_person_or_single_role(self):
        for text in ("", "TBD", "?", "the team", "Engineering team", "Everyone", "all", "IT", "[FILL IN: name]", "n/a", "7"):
            self.assertEqual([f[1] for f in self.problems(row(owner=text))], ["owner"], text)
        for text in ("CTO", "Team lead", "Åsa Öberg", "person@example.com"):
            self.assertEqual(self.problems(row(owner=text)), [], text)

    def test_ids_match_despite_capitals_spaces_and_zeros(self):
        found = self.problems(row(), row(question_id=" acc 1"), row(question_id="ACC\u201301", status="no", answer="Not today, and no date set yet."))
        self.assertEqual(found, [(3, "question ID", "the same question is answered on row 2."),
                                 (4, "question ID", "the same question is answered on row 2, with a different status.")])
        self.assertEqual([f[1] for f in self.problems(row(question_id=""), row(question_id="1.2.3"))], ["question ID"] * 2)

    def test_every_clash_in_both_directions(self):
        no = {"status": "no", "answer": "Not today, and no date set yet.", "proof_file": ""}
        na = {"status": "n/a", "answer": "We have no AI features or tools."}
        also_partly = {"ACC-03", "BKP-02", "LOG-02", "LOG-03", "INC-02", "AI-02", "AI-03", "AI-04"}
        self.assertEqual(len(check.CLASHES), 15)
        for key_a, _, key_b, status_b, _ in check.CLASHES:
            other = row(question_id=key_b, **(no if status_b == "no" else na))
            clashing = self.problems(other, row(question_id=key_a))
            self.assertEqual([(f[0], f[1]) for f in clashing], [(3, "clash")], key_a)
            self.assertEqual([f[1] for f in self.problems(row(question_id=key_b), row(question_id=key_a))], [], key_a)
            partly = self.problems(other, row(question_id=key_a, status="partly", answer="Files are not covered. No date set yet."))
            self.assertEqual([f[1] for f in partly], ["clash"] if key_a in also_partly else [], key_a)


class Proof(Case):
    def test_dates_and_limits(self):
        # 90 days before 2026-12-19: 19 in December + 30 in November + 31 in October = 80, so 10 more: 2026-09-20.
        for day, message in (("2026-12-19", None), ("2026-09-20", None),
                             ("2026-09-19", "the proof is 91 days old. The limit on this row is 90."),
                             ("2026-12-20", "the proof date is in the future."),
                             *((bad, "the proof date is missing or not YYYY-MM-DD. Spreadsheets often change date formats when they save.")
                               for bad in ("", "12/1/2026", "1-Dec-26", "2026-02-30", "20261201"))):
            self.assertEqual(self.problems(row(proof_date=day)), [(2, "proof date", message)] if message else [], day)
        for days in ("", "0", "-5", "367", "9999", "90.5", "9" * 20):
            self.assertEqual(self.problems(row(fresh_days=days)), [(2, "proof date", "fresh_days must be a whole number from 1 to 366.")], days[:9])

    def test_files(self):
        (self.proof / "empty.txt").write_text("")
        (self.proof / "folder").mkdir()
        (self.proof / "SOC 2 \u2013 host.pdf").write_text("demo\n", encoding="utf-8")
        (self.tmp / "outside.txt").write_text("demo\n")
        (self.proof / "link.txt").symlink_to(self.tmp / "outside.txt")
        (self.proof / "inner.txt").symlink_to(self.proof / "a.txt")
        (self.proof / ".env").write_text("demo\n")
        missing, outside = "the proof file isn't in the proof folder.", "the proof file is outside the proof folder."
        for name, message in (("a.txt", None), ("./a.txt", None), ("inner.txt", None), ("SOC 2 \u2013 host.pdf", None), ("a.txt; inner.txt", None),
                              ("gone.pdf", missing), ("a.txt; gone.pdf", missing), ("../outside.txt", outside), ("link.txt", outside),
                              (str(self.tmp / "outside.txt"), outside), ("~/a.txt", outside), ("C:\\a.txt", outside),
                              ("empty.txt", "the proof file is empty."), ("folder", "the proof is a folder or special file. Name one file."),
                              ("", "no proof file is named."), ("Available on request.", "no proof file is named.")):
            self.assertEqual(self.problems(row(proof_file=name)), [(2, "proof", message)] if message else [], name)
        self.assertEqual([f[1] for f in self.problems(row(proof_file=".env"))], ["possible secret"])
        self.assertIn("  - Row 2: the proof file couldn't be opened.", self.run_csv(row(proof_file="z" * 5000))[1])
        self.assertIn("  - Row 2: the proof is a web link", self.run_csv(row(proof_file="https://example.com/a"))[1])

    def test_no_needs_no_proof_but_named_proof_is_still_checked(self):
        answer = "Not today, and no date set yet."
        self.assertEqual(self.problems(row(status="no", answer=answer, proof_file="", proof_date="")), [])
        self.assertEqual([f[1] for f in self.problems(row(status="no", answer=answer, proof_file="gone.txt"))], ["proof"])

    def test_one_file_for_everything(self):
        rows = [row(question_id=f"XX-{n:02d}", proof_file=name) for n, name in enumerate(("a.txt", "A.txt", "./a.txt", "a.txt"), 1)]
        (self.proof / "A.txt").write_text("demo\n")
        self.assertEqual(self.problems(*rows[:3]), [])
        self.assertEqual(self.problems(*rows), [(2, "proof", "one file is the proof for 4 answers (rows 2, 3, 4, 5). Check that it proves each one.")])


class Files(Case):
    def test_spreadsheet_habits_are_read(self):
        header = ["Question ID", "STATUS", " Answer", "Owner ", "Proof-File", "Proof Date", "Fresh days", "", ""]
        bad = row(owner="TBD") + ["", ""]
        for delimiter in ",;\t":
            found = self.problems([""] * 9, bad, header=header, delimiter=delimiter)
            self.assertEqual(found, [(3, "owner", "no person is named as owner.")], repr(delimiter))
        self.assertIn("  - 1 empty row(s) were skipped.", self.run_csv([""] * 9, bad, header=header)[1])
        text = "\r".join([",".join(HEADER), ",".join(row(owner="TBD"))])
        self.assertEqual(len(self.problems(raw=b"\xef\xbb\xbf" + text.encode())), 1)

    def test_row_numbers_survive_line_breaks_in_cells(self):
        found = self.problems(row(answer="One line here.\nAnother\u2028line here."), [], row(question_id="ACC-03", owner=""))
        self.assertEqual([f[0] for f in found], [4])

    def test_unknown_column_is_named_by_position_and_searched_for_secrets(self):
        code, out, _ = self.run_csv(GOOD + ["password: hunter2"], header=HEADER + ["Region"])
        self.assertEqual(code, 1)
        self.assertIn("possible secret", out)
        self.assertIn("  - Column 8: not one this tool knows.", out)

    def test_stops_on_files_it_cant_trust(self):
        head, good = ",".join(HEADER), ",".join(GOOD)
        for raw, message in (
                (b"", "the file is empty."), (f"{head}\n\n".encode(), "the file has headers but no answers."),
                (f"{head},OWNER\n{good},x".encode(), "column 8 has the same name as column 4."),
                (f"{head},Evidence link\n{good},x".encode(), "column 8 looks important"),
                (f"{head},\n{good},stray".encode(), None), (f"{head.replace('owner', 'who')}\n{good}".encode(), "missing column(s): owner."),
                (f"{head}\n{good},x".encode(), "row 2 has 8 cells, but the header has 7."), (f"{head}\nACC-01,yes".encode(), "row 2 has 2 cells"),
                (f'{head}\nACC-01,yes,"open'.encode(), "broken CSV near line 2."), (f'{head}\nACC-01,yes,"a"b,c,d,e,f'.encode(), "broken CSV near line 2."),
                (f"{head}\n{good}".encode("utf-16"), "the file isn't UTF-8 text."), (f"{head}\n{good} caf\u00e9".encode("cp1252"), "the file isn't UTF-8 text."),
                (f"{head}\n{good}\0".encode(), "the file contains NUL bytes")):
            code, out, err = self.run_csv(raw=raw)
            if message is None:
                self.assertIn("  - Column 8: not one this tool knows.", out)
                continue
            self.assertEqual((code, out), (2, ""), message)
            self.assertIn(f"Couldn't check anything: {message}", err)


class Library(Case):
    def setUp(self):
        super().setUp()
        self.path = HERE.parent / "templates" / "answer-library.csv"
        with self.path.open(encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def test_blank_library_gets_findings_on_every_row(self):
        rows, _ = check.load_rows(self.path)
        findings, _ = check.run_checks(rows, TODAY)
        self.assertEqual((len(rows), len({r.key for r in rows})), (50, 50))
        self.assertEqual(len(findings), 200)  # 50 rows x 4: status, answer, owner, proof

    def test_patterns_never_read_as_already_true(self):
        for item in self.rows:
            for column in ("pattern_yes", "pattern_partly", "pattern_no_plan"):
                bare = re.sub(r"\[FILL IN: [^\[\]]+\]", "@", item[column])
                self.assertNotRegex(bare, r"[\[\]]|FILL", item["question_id"])
                for sentence in re.split(r"(?<=[.?!])\s+", bare)[1:]:
                    says_no = column == "pattern_no_plan" and re.search(r"\b(?:no|not|nobody|No|Nobody)\b", sentence)
                    self.assertTrue("@" in sentence or says_no, (item["question_id"], column, sentence))
            self.assertEqual([item[c] for c in ("status", "answer", "owner", "proof_file", "proof_date")], [""] * 5)

    def test_unfilled_pattern_is_caught_and_rules_use_real_ids(self):
        for item in self.rows:
            for status, column in (("yes", "pattern_yes"), ("partly", "pattern_partly"), ("no", "pattern_no_plan")):
                names = [f[1] for f in self.problems(row(question_id=item["question_id"], status=status, answer=item[column]))]
                self.assertEqual(names, ["unfinished"], item["question_id"])
        ids = {item["question_id"] for item in self.rows}
        self.assertLessEqual({k for c in check.CLASHES for k in (c[0], c[2])} | check.USUALLY_APPLIES, ids)
