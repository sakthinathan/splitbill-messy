# SplitBill Repository Rules

## Contract

- Treat `SPEC.md` as the source of truth.
- Amounts are rupee strings with exactly two decimal places, for example `"100.00"`.
- Split expenses into whole rupees. Divide the whole amount among participants in listed order.
- Give each remaining rupee to the earliest participants that need a one-rupee share.
- The payer is owed the full expense amount, then owes their own share like every other participant.
- Omitted expense participants means every participant in the group's stored order.
- Preserve names exactly except for trimming surrounding whitespace. Apostrophes, such as in `O'Brien`, are valid.
- A missing group is `404`.
- Invalid amounts, unknown people, blank names, malformed payloads, and empty or duplicate participants
  are `400` or `422`, never `500`.
- A payer who is not in the group must be rejected.
- Paying only for oneself must produce no transfer.

## Settlement Behavior

- Use integer paisa or whole-rupee arithmetic rather than float division for settlement calculations.
- Preserve the order of participants and settlement transfers.
- Do not change the public response shapes in `SPEC.md`:
  - `POST /groups` returns `{id, name, participants}` with `201`.
  - `POST /groups/{id}/expenses` returns a successful expense response with `201`.
  - `GET /groups/{id}/settlement` returns `{transfers: [{from, to, amount}]}`.

## Validation and Data Access

- Validate route inputs before database or settlement operations.
- Reject unknown, blank, empty, and duplicate participant names.
- Repeatedly verify missing groups and raise lookup errors for `404` handling.
- Use parameterized SQLite statements; never interpolate values into SQL.
- Centralize environment lookup for database paths and currency settings in `app/config.py`.
- Preserve exception-to-status behavior in `app/exceptions.py`.

## Style

- Keep every line in `app/` at 100 characters or fewer.
- Ruff lint rules are `E`, `F`, `I`, and `B`.
- Keep imports sorted and remove unused imports.
- Keep `_check_expense` and other validation functions under 45 lines and 8 branches.
- Prefer small, named helpers over large conditionals.
- Add no unrelated formatting or refactoring.

## Tests

- Use pytest and add focused tests for behavior introduced or changed.
- Cover the normal path and relevant invalid or edge paths.
- Test omitted participants, unknown participants and payers, blank names, apostrophes, and payer-only
  expenses.
- Coverage should include every module in `app/` except `app/demo.py`.
- Run the smallest relevant test command during development, then run:
  - `ruff check app tests`
  - `pytest`
  - `pytest --cov=app --cov-report=term-missing`
- Do not write tests that only restate constants or implementation details.
