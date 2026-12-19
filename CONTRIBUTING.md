# Suggest a change

Clearer questions, better proof ideas, missed mistakes and false alarms are all welcome.

**Never post real answers, customer names, passwords, keys or proof files here.** Make up an example that shows the same problem.

## Something in the guide or library is wrong

Open an issue that names the question ID or section and says what it should say. If you point to an outside fact, link the official page.

## The checker missed something, or got it wrong

Open an issue with one made-up row: the question ID, the status and the answer. Say what you expected.

## Changing the code or library yourself

1. Keep `checker/check.py` to Python's standard library, offline and read-only. It must never print what a cell says, and never tell people that they are secure.
2. Add a test in `checker/test_check.py` that fails without your change. For a new wording rule, add an honest sentence that must not be flagged too.
3. In `templates/answer-library.csv`, write questions in your own words and make every fact a `[FILL IN: ...]` blank.
4. Run the tests:

```bash
python3 -m unittest discover -s checker
```

By contributing, you agree to the licenses in this repo: CC BY 4.0 for the guide and templates, MIT for `checker/`.
