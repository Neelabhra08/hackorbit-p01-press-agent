# Public JSON cases: Did the press start?

```bash
python -m p01_press --input cases/p01_press/cancel-case.json
```


Run commands from the workspace root. The Python CLI is the authoritative
new-case interface; GitHub Pages does not execute Python.

## Shared envelope and errors

Every case file has exactly three top-level fields:

- `schema`: the problem schema and version, such as `hackorbit.p04/v1`.
- `case_id`: a non-empty string copied to the result.
- `input`: the problem-specific object documented below.

Inputs are UTF-8 JSON, at most 1,000,000 bytes. Duplicate keys, non-finite
numbers, unknown fields, wrong types, and invalid references are rejected.
A valid answer can still be `undetermined` or `contradictory`; that is not an
input error.

Results contain `schema`, `case_id`, `status`, `answer`, `evidence`, and
`errors`. Invalid input returns `status: "invalid_input"` and CLI exit code 2.
Valid execution returns `status: "ok"` and exit code 0. Invalid input never
falls back to a built-in scenario.

## Problem schema and limits

### P01 Press: `hackorbit.p01/v1`

Required input: `producer_message` and `timeline`. Optional input: `cancel_plan`,
`pollable`, and `timing`. Timeline events contain `event_time`, `status`, and
`delivered_at`; times are HH:MM:SS at or after 09:01:00. Optional timing fields
are `navy_print_delay`, `producer_response_time`, and `poll_interval`.

The default offline interpreter is deterministic and supports only known
statement wordings. Unsupported language is an explicit input error. A running
agent escalates instead of placing an order. Use the optional model adapter for
unseen language.


## Optional HTTP model

```bash
python -m p01_press --input cases/p01_press/cancel-case.json --http-model
```

Configure `HACKORBIT_LLM_ENDPOINT`, `HACKORBIT_LLM_MODEL`, and optionally
`HACKORBIT_LLM_API_KEY`. The default remains deterministic and keyless.
Do not commit or print credentials. No live provider is required by the tests.


## Verify

```bash
python -m pytest tests/ -q
python -m p01_press --input cases/p01_press/cancel-case.json
```
