# Problem, requirements and system design

## Problem, target user and expected benefit

Food batches may pass through temperature-controlled storage and transport. If an observed temperature falls outside the product’s approved range, an operations coordinator needs to preserve the batch history and hold the batch for review. Group 48’s Phase I assistant records a batch, readings, incidents and reviewer disposition. It blocks the simulated release workflow until the required disposition is present.

The target user is a receiving or cold-chain operations coordinator. Expected benefits are traceable records, earlier visibility of an excursion, and a consistent release gate. These are prototype objectives; they do not establish food safety.

## Boundaries and measurable objectives

The system uses manually entered demo thresholds and readings. It is a classroom simulation: no sensors, alert service, food-safety decision or physical inventory action is connected.

| Objective | Measurement in Phase I | Acceptance target |
|---|---|---|
| Register and retrieve batch records | Batch create/detail tests | Valid record is persisted and returned |
| Keep the conversational context | Multi-turn tests | A follow-up can use the active batch without repeating its ID |
| Record readings and detect excursions | In-range/out-of-range tests | In-range preserves the current state; out-of-range records an incident and quarantines |
| Enforce disposition before release | Workflow tests | Release is refused until the latest disposition is `RELEASE` |
| Recover from incomplete/invalid input | Clarification and negative tests | Ask for missing slots, reject invalid operations, and avoid false success messages |

## Five initial conversational use cases

| # | Example input | Expected dialogue/output | Success criterion |
|---|---|---|---|
| 1 | “Create batch B-02 product demo item min 0 max 10”, then “temperature is 12 C” | Create the batch, remember it, record the reading, and report an excursion/quarantine | `B-02` is `QUARANTINED`; the user need not repeat its ID |
| 2 | “Create batch B-03 product demo item min 0 max 10”, then “temperature is 5 C” | Save the reading and confirm it is within the configured demo range | Reading is stored; batch remains `IN_TRANSIT` |
| 3 | “Show batch B-02” | Return status and counts of readings, incidents and dispositions | Output agrees with persisted batch history |
| 4 | “Release batch B-02 reviewer Sam” before disposition | Explain that release is blocked until disposition is recorded | State remains quarantined and no release is recorded |
| 5 | Record a `RELEASE` disposition with reviewer and reason, then request release | Confirm the disposition and mark any release as simulated | State becomes `RELEASED_SIMULATED`; output explicitly says no physical release occurred |

Additional clarification test: “temperature is 12 C” without a selected batch asks which batch and retains the 12°C value. An incomplete batch request prompts only for the next missing field and retains previously supplied values.

## Conversational design: intents, entities and context

The prototype uses deterministic regular-expression patterns rather than a trained language model. `respond` recognizes supported intents, extracts entities, validates required fields, and calls a business method. This makes the behavior inspectable and repeatable, with the trade-off of limited English paraphrase coverage. Representative utterances and fields are catalogued in [`docs/intent_examples.json`](docs/intent_examples.json).

| Intent | Main entities/slots | Example |
|---|---|---|
| `create_batch` | `batch_id`, `product`, `min_temp_c`, `max_temp_c` | “Create batch B-02 product demo item min 0 max 10” |
| `record_temperature` | `temperature_c`, `batch_id` (or active-batch context) | “Temperature is 12 C” |
| `show_batch` | `batch_id` | “Show batch B-02” |
| `record_disposition` | `decision`, `batch_id`, `reviewer`, `reason` | “Record disposition HOLD for batch B-02 reviewer Sam reason inspect again” |
| `release_batch` | `batch_id`, `reviewer` | “Release batch B-02 reviewer Sam” |
| `help` / `cancel` / `fallback` | Supported command or incomplete request | “Help”, “cancel”, or an unsupported question |

Conversation state is stored by session ID. The active batch supports later readings. Pending creation/readings store the slots already given so the assistant asks for missing details without asking the user to repeat known values. Users can cancel an incomplete request. See the [dialogue-flow diagram](docs/dialogue_flow.svg).

## Architecture and data flow

![Group 48 cold-chain architecture](docs/architecture.png)

Text moves through this pipeline: CLI input → normalization and rule-based intent/entity parsing → clarification and session-context merge → input validation → batch workflow/state transition → SQLite persistence → response generation. No retrieval, hosted model, external tool or API is used in Phase I. The component and conversational flows are separately shown in `docs/architecture.svg` and `docs/dialogue_flow.svg`.

| Module/interface | Responsibility |
|---|---|
| `cli.main()` | Parses `--db`, starts an interactive session, sends user messages to the coordinator and prints responses |
| `ColdChainCoordinator.respond(session_id, message)` | Applies intent patterns, slot collection, context and fallback behavior |
| `create_batch`, `record_reading`, `record_disposition`, `release`, `batch` | Validate and execute individual business operations |
| `_db()` and context helpers | Open SQLite, create/migrate session slots, and persist active/pending dialogue state |
| `tests/test_coldchain.py` | Runs isolated functional and negative scenarios against temporary databases |

## Data model and workflow state

SQLite stores `batches`, `readings`, `incidents`, `dispositions` and `conversations`. A reading is timestamped and carries an `in_range` result. An excursion creates a linked incident. A conversation row holds its active batch and, where applicable, pending fields. The implementation enables SQLite foreign-key checks for each connection.

| Current state | Event/guard | Resulting state |
|---|---|---|
| `IN_TRANSIT` | In-range reading | `IN_TRANSIT` |
| `IN_TRANSIT` or `DISPOSITION_RECORDED` | Out-of-range reading | `QUARANTINED`, with an incident record |
| `QUARANTINED` | `RELEASE` disposition with reviewer and reason | `DISPOSITION_RECORDED` |
| `DISPOSITION_RECORDED` | Release request and latest disposition is `RELEASE` | `RELEASED_SIMULATED` |
| `QUARANTINED` | `DISPOSE` disposition | `DISPOSED` |
| `QUARANTINED` | `HOLD` disposition | Remains `QUARANTINED` |

In-range readings do not clear quarantine. Closed states `RELEASED_SIMULATED` and `DISPOSED` reject new readings. A later excursion after a release disposition returns the batch to quarantine and requires a fresh disposition.

## Technology and deployment choices

| Choice | Reason and trade-off |
|---|---|
| Python 3.10+ | Readable implementation and standard-library-only runtime; no framework installation burden |
| Interactive CLI | Matches Group 48’s Appendix A stack and makes conversation turns easy to replay; no graphical interface |
| Pattern matching and explicit slots | Transparent, deterministic, and testable; less flexible than statistical NLU or an LLM |
| SQLite | Local persistence and reproducible setup without a database service; no multi-user sync or role control |
| Per-batch limits | Avoids assuming one range fits all products; validity must come from approved procedures, never from this application |
| Simulated release | Demonstrates workflow gating without affecting real inventory |

Run with `python cli.py` from the project directory. The database defaults to `data/coldchain.sqlite3`; `--db` or `COLDCHAIN_DB` selects another path. There are no models, model identifiers, quantization settings, external APIs or secrets to configure.

## Evaluation metrics

The Phase I evaluation uses controlled tests rather than a user study. The primary metric is acceptance-suite pass rate (`passed tests / total tests`). Context carryover is checked by asking for a temperature without repeating the active batch. Workflow safety is measured by whether release is refused before an eligible disposition and after `DISPOSE`. Recovery is checked by whether invalid/unsupported input returns a useful response without saving a false operation. Report the exact latest counts from `evidence/unit_tests.txt`; do not interpret these results as general NLU precision, food-safety accuracy, or user satisfaction.

## Limitations and Phase II plan

The parser supports a limited set of English templates and is not a general-purpose assistant. There is no authentication, role-based approval, sensor ingestion, notification, network sync, audit export or trend dashboard. Temperature values and product ranges are not checked against scientific or regulatory sources. Phase II options from the Group 48 topic are IoT readings, notifications, an authorized release tool and incident trend analysis. Any real operational decision must use approved procedures and qualified human review.
