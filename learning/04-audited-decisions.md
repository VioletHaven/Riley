# Lesson 04 — Audited Decisions and Safe Paths

This lesson explains a few ideas used in the remote authorization work. It is a reference, not a claim that the lesson or challenge has been completed.

## 1. An audit log is a receipt

When Riley considers an action, we want a small record of the decision:
- what capability was requested;
- which interface requested it;
- whether Riley allowed, denied, or asked for approval;
- when the decision happened;
- a short reason code.

We do **not** need to copy the user's entire message, file contents, password, audio, or camera image into the audit log.

Think of it like a store receipt. It records the transaction details, not everything said in the store.

## 2. Fail closed means stop when safety recording fails

The audited gateway follows this order:

1. Evaluate the request.
2. Write the audit event.
3. Return the decision only if the audit write worked.

If the database cannot record the event, the wrapper raises an error. A future action executor must not continue as though it received a usable authorization decision.

This is called **fail closed**.

## 3. Immutable data protects approvals

An approval should refer to one exact request. Imagine Riley asks permission to write a file containing "hello". If the request could later be changed to contain something else, the approval would no longer mean what the user saw.

The request object therefore freezes its arguments. It also freezes nested dictionaries and lists, not just the outside dictionary.

The approval controller also re-checks the request through its own gateway. It does not accept a decision object supplied by the caller. Before issuing a token, it calls a trusted UI callback with the exact request and decision. That callback must show the proposal and collect the user's actual response; it must not simply pass along a boolean produced by the AI. After the user responds, the controller checks policy again. This matters because a request might become disallowed while a confirmation dialog is open.

A frozen outer dictionary with a mutable list inside is not truly immutable.

## 4. A canonical path is not the same as the path the user selected

A symbolic link is like a shortcut that points somewhere else. Resolving a path follows those links and gives the destination.

That creates a common mistake:

- inspect the selected path;
- resolve it;
- check whether the resolved destination is a symlink.

The last check cannot detect the original symlink because resolution already followed it. The corrected read-grant code compares the normalized original path with its resolved destination and rejects a mismatch.

## 5. Files changed in this lesson

- `riley/authorization.py` — recursively freezes request arguments.
- `riley/approvals.py` — fingerprints the frozen arguments for one-use approvals.
- `riley/authorization_service.py` — records decisions before returning them.
- `riley/read_permissions.py` — rejects symlinked read-grant folder paths.
- `tests/` — checks these safety properties.

## Optional challenge

Without running code, predict what happens in each case:

1. Riley receives an unknown capability name. Should it allow, ask, or deny?
2. A user approves a request, but its file content changes before execution. Should the old approval still work?
3. The audit database is unavailable. Should the executor continue?
4. A folder selected for read access is actually a symlink to another location. Should Riley grant it?

Try to explain *why*, not just give the one-word answer. We can review your answers together later.
