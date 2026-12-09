# Group 48 contribution plan and declaration

The four work areas below are a proposed balanced allocation for the Group 48 team. They are not a claim that any named person has completed that work. Before submission, assign each area to a real member, have that member run and explain the code, and replace the evidence fields with matching repository commits/files and Stream timestamps.

| Member | Proposed technical ownership | Files/functions to own and demonstrate | Challenge to explain |
|---|---|---|---|
| Member 1 | Conversation design, intent patterns, slot filling, CLI interaction | `cli.py`; `ColdChainCoordinator.respond`, `_continue_create`, `_continue_reading` in `coldchain.py` | Preserving details across turns while asking only for missing information |
| Member 2 | SQLite persistence and batch history | Schema and database methods in `coldchain.py`: `_db`, `create_batch`, `batch`, `_set_active`, `_pending` | Keeping batch, reading, incident, disposition and conversation records consistent |
| Member 3 | Excursion rules and workflow state machine | `record_reading`, `record_disposition`, `release` in `coldchain.py`; transition design in `DESIGN.md` | Preventing release before a recorded reviewer disposition and marking simulation accurately |
| Member 4 | Acceptance tests, reproducibility, evidence and report packaging | `tests/test_coldchain.py`, `TESTS.md`, `evidence/`, `build_pdf.py`, `report.md`, `README.md` | Turning requirements into repeatable positive, negative and multi-turn checks |

## Member identity and evidence fields

Fill these at the end when the team confirms names, registration numbers, the coordinator, real ownership, and authentic evidence.

| Member | Name | Registration number | Coordinator? | Actual owned module/files | Challenge and resolution | Stream timestamp | Commit/file evidence | Signature/date |
|---|---|---|---|---|---|---|---|---|
| 1 | `[add name]` | `[add number]` | `[yes/no]` | `[confirm]` | `[complete after work]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 2 | `[add name]` | `[add number]` | `[yes/no]` | `[confirm]` | `[complete after work]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 3 | `[add name]` | `[add number]` | `[yes/no]` | `[confirm]` | `[complete after work]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |
| 4 | `[add name]` | `[add number]` | `[yes/no]` | `[confirm]` | `[complete after work]` | `[mm:ss–mm:ss]` | `[commit/file]` | `[complete]` |

The four members must have meaningful speaking and execution time in the video. The report, commits and video must agree. Do not claim a commit, contribution, approval, signature or recording timestamp that does not exist.
