# Food Cold-Chain Excursion and Batch-Quarantine Coordinator

**AIMLCZG521 Conversational AI, Assignment 1 Phase I**  
**Group 48**

**Team completion copy:** the technical report and local evidence are prepared. Add the four real member identities, faculty approval evidence, Prayogshala screenshots, repository URL/commit tag and Stream recording details before LMS submission.

## Abstract

This Phase I prototype gives a receiving or cold-chain operations coordinator a conversational command-line interface to register demo batch limits, record temperature readings, inspect batch history and review a temperature excursion. An out-of-range reading creates an incident and quarantines the batch. Release is blocked until a reviewer and reason are recorded in a `RELEASE` disposition. A later release command records only `RELEASED_SIMULATED`; it does not move physical inventory. The application uses a deterministic pattern parser, explicit conversation slots and SQLite persistence. Fourteen automated local acceptance tests pass. The demo limits are synthetic inputs and are not food-safety standards.

## 1. Problem, user and scope

Temperature-controlled food batches need traceable observations and a review gate when a recorded value falls outside an approved product range. The target user is a receiving or cold-chain operations coordinator who needs to see batch identity and history and keep the batch on hold while a reviewer records a disposition.

Group 48’s assigned topic is the food cold-chain excursion and batch-quarantine coordinator. Phase I demonstrates conversational intake, local recordkeeping, excursion detection, quarantine and a disposition-controlled simulated release. The expected benefit is a consistent, inspectable record of what was entered and how the workflow changed.

The prototype accepts user-supplied demo limits; it does not establish whether a product is safe. It does not connect sensors, send notifications, authenticate reviewers, synchronize data, or perform a real release. Human review against current approved procedures is required outside this classroom simulation. The topic and Phase II direction match the Group 48 row in Appendix A of the supplied assignment brief [1, pp. 1, 5]. Faculty approval evidence is not included in the workspace and must be attached if required by the course.

## 2. Objectives and conversational use cases

| # | Example conversation | Expected behavior and output | Success check |
|---|---|---|---|
| 1 | “Create batch B-02 product demo item min 0 max 10”; then “temperature is 12 C” | Create the batch, retain it as active context, record the reading, report the excursion and quarantine | Batch is `QUARANTINED`; user does not repeat the batch ID |
| 2 | Create B-03 with range 0–10; then “temperature is 5 C” | Save an in-range reading and confirm it is within the configured demo range | Reading is stored; batch remains `IN_TRANSIT` |
| 3 | “Show batch B-02” | Report current status, product and reading/incident/disposition counts | Response matches persisted history |
| 4 | Request release before recording a disposition | Explain that release is blocked | Status remains quarantined; no release is recorded |
| 5 | Record a `RELEASE` disposition with reviewer/reason, then request release | Record disposition and state that the subsequent release is simulated | Status becomes `RELEASED_SIMULATED`; no physical action is claimed |

Additional dialogue-quality scenarios test incomplete batch creation, a temperature supplied before a batch ID, an unknown batch, and an unsupported request. The assistant asks only for missing details, carries supplied slots across turns, and gives an explicit no-action response when it cannot fulfill an input.

## 3. Architecture and technical design

The interface is an interactive Python CLI. A rule-based parser identifies supported intents and extracts entities such as batch ID, product, temperatures, reviewer and disposition decision. The dialogue manager merges these entities with active-batch and pending-slot context stored in SQLite. Validation precedes business actions. The state machine and data layer save the result, and the response reports success, failure, a blocked operation or a simulation accurately.

![High-level architecture](docs/architecture.png)

*Figure 1. Group 48 Phase I component and data-flow diagram. Source: Group 48 project implementation.*

![Dialogue flow](docs/dialogue_flow.png)

*Figure 2. Intent/entity parsing, slot clarification, workflow validation and truthful response flow. Source: Group 48 project implementation.*

| Component | Interface and responsibility |
|---|---|
| CLI (`cli.main`) | Parses a database path, starts a session, reads user turns and displays assistant responses |
| Dialogue manager (`respond`) | Recognizes supported request patterns, extracts slots, applies conversation context, asks for missing details and handles fallback |
| Workflow (`create_batch`, `record_reading`, `record_disposition`, `release`) | Validates data, creates incidents, applies state transitions and enforces the release gate |
| Persistence (`_db`, `batch`, context helpers) | Stores batches, readings, incidents, dispositions and active/pending conversation state in SQLite |
| Test suite | Runs scenario and negative acceptance cases against isolated temporary databases |

There is no hosted or pretrained model, retrieval index, external API, or inference framework. This design is transparent and repeatable, but its English pattern coverage is intentionally limited. SQLite avoids a separate service but provides no multi-user synchronization or role authorization. The CLI fits Group 48’s Appendix A stack [1, p. 5].

### Data and workflow state

The `batches` table stores configured limits and current status. Each `readings` row records a value, timestamp and range result. An out-of-range reading creates an `incidents` row and changes the batch to `QUARANTINED`. A reviewer disposition is stored with decision and reason. The `conversations` table stores the active batch, pending intent/slots and update time. SQLite foreign keys are enabled for each connection.

| Current state | Event and condition | Result |
|---|---|---|
| `IN_TRANSIT` | Reading falls within configured range | `IN_TRANSIT` |
| `IN_TRANSIT` or `DISPOSITION_RECORDED` | Reading falls outside range | `QUARANTINED`, with incident |
| `QUARANTINED` | Valid `RELEASE` disposition recorded | `DISPOSITION_RECORDED` |
| `DISPOSITION_RECORDED` | Latest disposition is `RELEASE`; release request is valid | `RELEASED_SIMULATED` |
| `QUARANTINED` | `DISPOSE` disposition | `DISPOSED` |
| `QUARANTINED` | `HOLD` disposition | Remains `QUARANTINED` |

An in-range reading never clears quarantine. Closed batches reject readings. A new excursion after a release disposition re-quarantines the batch and requires another disposition.

### Technology and deployment choices

The application runs locally with Python 3.10 or newer and only the Python standard library. SQLite is created at `data/coldchain.sqlite3` by default; `--db` or `COLDCHAIN_DB` can select a separate path. The pattern parser requires no model files, model identifier, quantization or inference service. This avoids network and secret-management dependencies in the demo. The trade-off is that the assistant only understands documented command patterns. `.env.example` documents the optional database path and contains no credentials.

## 4. Core implementation and execution

`cli.py` starts the interactive loop. `coldchain.py` implements the database, conversation state, pattern/slot handling, validation, incident creation, state transitions and response text. Users can enter a complete batch command or provide missing creation fields one at a time. A temperature can use active-batch context; when no batch is selected, the assistant asks for an ID while retaining the temperature. `help` lists supported actions and `cancel` abandons a pending request.

To reproduce the application:

```powershell
cd group48-cold-chain
python -m pip install -r requirements.txt
python cli.py --db data/demo.sqlite3
```

To reproduce automated checks:

```powershell
python -m unittest discover -s tests -v
```

### Execution transcript

The following transcript is from a local process run using a temporary SQLite database. The input lines are echoed by the capture harness; assistant responses are the CLI’s process output. This is local software evidence, not a Prayogshala screenshot or the required team recording.

```text
you> create batch B-101 product demo yogurt min 0 max 10
assistant> Created batch B-101 for demo yogurt. Configured demo range: 0°C to 10°C. This is not a safety standard.
you> temperature is 12 C
assistant> Excursion detected. Batch quarantined; release is blocked until disposition is recorded.
you> show batch B-101
assistant> B-101 status: QUARANTINED. Product: demo yogurt. Readings: 1; incidents: 1; dispositions: 0.
you> release batch B-101 reviewer Sam
assistant> Release blocked: record a disposition before release.
you> record disposition release for batch B-101 reviewer Sam reason reviewed demo incident
assistant> Disposition recorded. Any release remains simulated in this prototype.
you> release batch B-101 reviewer Sam
assistant> Simulated release recorded after disposition. No physical release action occurred.
```

### Five captured acceptance scenarios

Each transcript below was captured by running the CLI in a separate process with a fresh temporary SQLite database. User lines are capture-harness inputs; assistant lines are the application output. The complete reproducible log is in `evidence/scenario_transcripts.md`, generated by `evidence/capture_scenarios.py`. These are local software runs, not Prayogshala screenshots or the required team recording.

**1. Excursion detection and quarantine**

```text
you> create batch B-201 product demo yogurt min 0 max 10
assistant> Created batch B-201 for demo yogurt. Configured demo range: 0°C to 10°C. This is not a safety standard.
you> temperature is 12 C
assistant> Excursion detected. Batch quarantined; release is blocked until disposition is recorded.
```

**2. In-range reading**

```text
you> create batch B-202 product demo juice min 0 max 8
assistant> Created batch B-202 for demo juice. Configured demo range: 0°C to 8°C. This is not a safety standard.
you> temperature is 5 C
assistant> Reading is within the configured demo range.
```

**3. Batch history lookup**

```text
you> create batch B-203 product demo milk min 0 max 6
assistant> Created batch B-203 for demo milk. Configured demo range: 0°C to 6°C. This is not a safety standard.
you> temperature is 5 C
assistant> Reading is within the configured demo range.
you> show batch B-203
assistant> B-203 status: IN_TRANSIT. Product: demo milk. Readings: 1; incidents: 0; dispositions: 0.
```

**4. Release blocked without disposition**

```text
you> create batch B-204 product demo cheese min 0 max 8
assistant> Created batch B-204 for demo cheese. Configured demo range: 0°C to 8°C. This is not a safety standard.
you> temperature is 12 C
assistant> Excursion detected. Batch quarantined; release is blocked until disposition is recorded.
you> release batch B-204 reviewer Sam
assistant> Release blocked: record a disposition before release.
```

**5. Disposition-gated simulated release**

```text
you> create batch B-205 product demo berries min 0 max 8
assistant> Created batch B-205 for demo berries. Configured demo range: 0°C to 8°C. This is not a safety standard.
you> temperature is 12 C
assistant> Excursion detected. Batch quarantined; release is blocked until disposition is recorded.
you> record disposition release for batch B-205 reviewer Sam reason reviewed demo incident
assistant> Disposition recorded. Any release remains simulated in this prototype.
you> release batch B-205 reviewer Sam
assistant> Simulated release recorded after disposition. No physical release action occurred.
```

## 5. Testing and evaluation

The acceptance suite covers five functional workflows and multiple negative/dialogue-quality cases. It verifies multi-turn context, slot completion without repeating supplied fields, range behavior, incident history, disposition gates, finite numeric input, malformed timestamps, unknown batches and fallback behavior. The complete output is preserved in `evidence/unit_tests.txt`; `evidence/capture_cli_demo.py` reproduces the extended single-session transcript, and `evidence/capture_scenarios.py` reproduces the five isolated transcripts above.

| Metric | Measurement | Local result |
|---|---|---|
| Acceptance-suite pass rate | Passed unit tests ÷ total unit tests | 14 ÷ 14 = 100% |
| Context and slot carryover | Active-batch, missing-batch and partial-create scenarios | 3 ÷ 3 pass |
| Release-gate cases | Release before disposition and after `DISPOSE` | 2 ÷ 2 refused as required |
| Graceful failure/no false success | Unknown pending batch and unsupported request | 2 ÷ 2 return a clear no-action/failure response |

These are controlled software checks, not a user study or food-safety validation; they do not measure general NLU accuracy, satisfaction or latency. Local results are not a Prayogshala run. The group must repeat the checks there and add screenshots [1, pp. 1–2].

## 6. Limitations and Phase II plan

The parser recognizes a small set of English patterns. There is no authentication, role-based reviewer approval, IoT ingestion, notification, network synchronization, trend dashboard or authorized release tool. The software cannot validate food safety; its per-batch temperatures are user-provided demo values. Phase II options listed for Group 48 are IoT readings, notifications, authorized release integration and incident trend analysis [1, p. 5]. The current implementation performs none of these extensions.

## 7. Contribution plan, AI disclosure and submission evidence

The four-way module allocation in `CONTRIBUTIONS.md` is a proposed work plan, prepared at the user’s request. It is not a statement that any identified student performed or completed a task. Add the real names, registration numbers and coordinator at the end of this report, then confirm each person’s actual files/functions, technical challenge, commit evidence and demonstration timestamps. The report, repository and video must agree [1, pp. 2–4].

| Proposed member | Work area | Files/functions to explain and run |
|---|---|---|
| Member 1 | Conversation design, intent patterns, slot filling and CLI | `cli.py`; `respond`, `_continue_create`, `_continue_reading` |
| Member 2 | SQLite persistence and batch history | Database schema; `_db`, `create_batch`, `batch`, conversation context helpers |
| Member 3 | Excursion rules and workflow state machine | `record_reading`, `record_disposition`, `release` |
| Member 4 | Acceptance tests, reproducibility, evidence and report | `tests/`, `evidence/`, `build_pdf.py`, `report.md` |

This proposed allocation must be replaced or confirmed against actual member work before anyone signs the declaration.

The required 12–20 minute Microsoft Stream recording has not been provided or recorded. `STREAM_LINK.txt` is intentionally marked pending; a practical four-member outline is in `evidence/demo_outline.md`. The GitHub URL, readable commit history and `assignment-1` tag also remain to be supplied. No BITS Prayogshala run or screenshot is claimed. These evidence gaps affect the individual-contribution/video marks and may affect acceptance evidence.

OpenAI Codex assisted with interpreting the supplied brief, revising dialogue/validation code, adding tests/evidence scripts, and drafting this report and documentation. See `AI_USAGE.md`. The team must review and understand all code and text and revise the disclosure if additional AI use occurs. Every member must be able to explain and reproduce their claimed work.

## References

[1] BITS Pilani WILP, *AIMLCZG521 Conversational AI, Assignment 1—Phase I: System Design and Core Implementation*, supplied assignment brief, pp. 1–7. Topic description and Phase II options: Group 48, Appendix A, p. 5.

## Appendix A. Group member identification and declaration

Complete this section with the four registered members and coordinator. The names and registration numbers were not supplied for this prepared copy.

| Member | Name | Registration number | Coordinator? |
|---|---|---|---|
| 1 | `[add name]` | `[add number]` | `[yes/no]` |
| 2 | `[add name]` | `[add number]` | `[yes/no]` |
| 3 | `[add name]` | `[add number]` | `[yes/no]` |
| 4 | `[add name]` | `[add number]` | `[yes/no]` |

| Member | Actual module/files | Challenge and resolution | Video timestamp | Commit/file evidence | Sign/date |
|---|---|---|---|---|---|
| 1 | `[confirm actual work]` | `[complete]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 2 | `[confirm actual work]` | `[complete]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 3 | `[confirm actual work]` | `[complete]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 4 | `[confirm actual work]` | `[complete]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |

Declaration: The team must confirm that member contributions and evaluation evidence are accurate, disclose AI assistance, and ensure every member can explain and reproduce their work before signing.

| Member | Signature | Date |
|---|---|---|
| 1 | `[sign here]` | `[date]` |
| 2 | `[sign here]` | `[date]` |
| 3 | `[sign here]` | `[date]` |
| 4 | `[sign here]` | `[date]` |
