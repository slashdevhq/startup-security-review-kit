# Incident plan: [FILL IN: company name]

> **Template. Delete this box when it's filled in.** Replace every `[FILL IN: ...]` before you need it. Keep a copy that opens when email and chat are down. General information, not legal advice. Have a lawyer read it.

**Last updated:** [FILL IN: YYYY-MM-DD] · **Last practiced:** [FILL IN: YYYY-MM-DD, or "not yet"] · **Offline copy:** [FILL IN: where]

## Who does what

| Role | Person and phone | Backup and phone | Job |
|---|---|---|---|
| Lead | [FILL IN: name, number] | [FILL IN: name, number] | Decides, and keeps the timeline |
| Technical | [FILL IN: name, number] | [FILL IN: name, number] | Saves evidence, stops the damage, fixes it |
| Customers | [FILL IN: name, number] | [FILL IN: name, number] | Writes updates and answers questions |
| Lawyer | [FILL IN: name, firm, number] | [FILL IN: name, number] | Says who must be told, and by when |
| Insurer, if you have cover | [FILL IN: policy number, claims number] | [FILL IN: broker] | Says what the policy needs from you |

## How serious is it?

- **High:** customer data may be exposed, someone is in our systems, or a production key has leaked. Call the lead, the technical person and the lawyer now. Don't wait for proof.
- **Medium:** something looks wrong, or a serious hole is open but nobody seems to have used it. Call the lead within [FILL IN: time].
- **Low:** a small problem with no customer data involved. Open a ticket and fix it within [FILL IN: time].

If you aren't sure, pick the higher one.

## First hour

1. **Start a private timeline** in [FILL IN: place]. Write down who did what, and when. If chat or email may be affected, use [FILL IN: other channel].
2. **Stop the damage and save evidence together.** Copy logs and take snapshots before you wipe, rebuild or restart anything. If data is still leaking, stop the leak first and write down what you changed.
3. **Close the way in.** Disable the account, end all its active sessions, and revoke its tokens and app connections. A new password alone may leave an intruder signed in. Replace leaked keys, or cut off the affected system.
4. **Work out what was touched.** Which systems, which customers, what data, and from when to when. Write "not known yet" where that's true.
5. **Call the lawyer and insurer** before anyone outside the company gets a statement.

## Telling customers

**The deadline is not in this template on purpose.** It depends on each contract and on the law where you and your customers are. Some clocks may start before you have all the facts.

- Contract deadlines, checked by [FILL IN: lawyer] on [FILL IN: YYYY-MM-DD]: [FILL IN: customer or contract type, deadline, what starts the clock, who to contact]
- Legal deadlines that may apply: [FILL IN: from your lawyer]
- Who approves the message: [FILL IN: name or role]

Each message says what happened, when, what data was involved, what we've done, what the customer should do, what we don't know yet, and when the next update comes. Share facts, not guesses, and never name another customer.

## Afterwards

1. Check that the fix works and watch for a repeat until [FILL IN: how long].
2. Meet within [FILL IN: number] working days. Look for causes, not for someone to blame.
3. Give every follow-up task an owner and a date, and update this plan.

## Practice log

| Date | What we practiced | Roles present | Fixes still open |
|---|---|---|---|
| [FILL IN: YYYY-MM-DD] | [FILL IN: for example, a leaked key or stolen laptop] | [FILL IN: roles] | [FILL IN: task, owner, date] |
