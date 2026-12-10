# Group 48 Food Cold-Chain Coordinator

Phase I conversational AI prototype for the Group 48 topic in AIMLCZG521: detect a temperature excursion, quarantine a simulated food batch, and prevent release until a disposition is recorded.

## What it does

- Creates a batch with product-specific demo temperature limits supplied by the user.
- Records timestamped readings in a local SQLite database.
- Quarantines a batch and records an incident when a reading falls outside the configured range.
- Collects missing batch-creation details across turns and retains the active batch for follow-up readings.
- Blocks release until a reviewer records a `RELEASE` disposition; any release is recorded as simulated.
- Gives a clear fallback for unsupported requests and does not claim that a failed operation succeeded.

The limits are classroom fixtures, not food-safety standards. The app does not advise whether food is safe, connect to sensors, notify staff, or move physical inventory. Real use would require approved procedures, authorization, audit controls and human review.

## Architecture and technology

The Python CLI and Streamlit chat interface pass text to a deterministic pattern-based intent and entity parser. The application stores the active batch and any incomplete creation or reading request in SQLite. Business methods validate inputs, apply the workflow state machine, save records and return a response that distinguishes blocked, successful and simulated operations. There is no hosted model, external API or hidden inference step; this keeps the Phase I run local and reproducible.

See [design and requirements](DESIGN.md), [intent/entity examples](docs/intent_examples.json), [architecture diagram](docs/architecture.svg), and [dialogue flow](docs/dialogue_flow.svg).

## Run locally

Requires Python 3.10 or newer. The coordinator uses the Python standard library; the Streamlit interface uses the `streamlit` dependency in `requirements.txt`.

```powershell
cd group48-cold-chain
python -m pip install -r requirements.txt
python cli.py
```

To launch the browser chat interface instead of the CLI:

```powershell
python -m streamlit run app.py
```

The Streamlit interface stores its demo conversation data in `data/streamlit-demo.sqlite3`.

The database defaults to `data/coldchain.sqlite3`. To use a separate demo database:

```powershell
python cli.py --db data/demo.sqlite3
```

Or set `COLDCHAIN_DB` before starting the app. `.env.example` contains the non-secret default; the app does not load `.env` files automatically.

## Example conversation

```text
you> create batch B-101 product demo yogurt min 0 max 10
assistant> Created batch B-101 ... This is not a safety standard.
you> temperature is 12 C
assistant> Excursion detected. Batch quarantined; release is blocked until disposition is recorded.
you> show batch B-101
assistant> B-101 status: QUARANTINED. Product: demo yogurt. Readings: 1; incidents: 1; dispositions: 0.
you> release batch B-101 reviewer Sam
assistant> Release blocked: record a disposition before release.
```

If a message omits required information, the dialogue manager asks for the next missing slot and retains what was already supplied. Type `help` for supported requests or `cancel` to abandon an incomplete request.

## Tests and evaluation

```powershell
python -m unittest discover -s tests -v
```

To rebuild the submission PDF from `report.md`, install the optional PDF dependency and run the builder:

```powershell
python -m pip install -r report-requirements.txt
python build_pdf.py
```

The current acceptance suite contains 14 tests for positive workflows, multi-turn context, clarification/slot filling, safety gates, invalid data, unknown batches and fallback behavior. Latest output is in [evidence/unit_tests.txt](evidence/unit_tests.txt); the extended CLI transcript is in [evidence/cli_demo_transcript.txt](evidence/cli_demo_transcript.txt); and five isolated scenario transcripts are in [evidence/scenario_transcripts.md](evidence/scenario_transcripts.md). Regenerate the transcripts with `python evidence/capture_cli_demo.py` and `python evidence/capture_scenarios.py`. These are local software checks, not a Prayogshala run or a human-user study. Test requirements and known limitations are in [TESTS.md](TESTS.md).

## Project files

- `coldchain.py` — SQLite persistence, dialogue/session handling, validation and state transitions.
- `cli.py` — interactive command-line interface.
- `app.py` — Streamlit chat interface.
- `tests/` — executable functional and negative tests.
- `docs/` — architecture, conversation flow and intent examples.
- `evidence/` — reproducible local outputs; add the team’s Prayogshala screenshots and Stream details here.
- `report/` — submission PDF; `report.md` is its editable text source.
- `build_pdf.py` — rebuilds the submission PDF from the Markdown report source.
- `build_report.py` and `build_pdf.py` — rebuild the report artifacts from project content (the PDF builder requires ReportLab; Word generation also requires python-docx and Pillow).
- `CONTRIBUTIONS.md` — proposed four-way module allocation and the team’s declaration fields.
- `RUBRIC_TRACEABILITY.md` — assignment criteria mapped to the current evidence and remaining team actions.
- `AI_USAGE.md` — disclosure of AI-assisted work for the team to review.

## Team and submission status

The proposed module allocation is in [CONTRIBUTIONS.md](CONTRIBUTIONS.md). Add all four names and registration numbers, coordinator identity, actual ownership, commit evidence and genuine video timestamps before LMS submission. The official brief requires a 12–20 minute Microsoft Stream recording, institutional playback access, a readable GitHub repository/commit history and phase tag, and development/testing in BITS Prayogshala. Those team-controlled items must be completed and verified by the group; no identity, approval, commit, institutional run or recording is inferred here.

Planned Phase II extensions for this topic include IoT readings, notifications, an authorized release tool and incident trend analysis. The current prototype performs none of those actions.
