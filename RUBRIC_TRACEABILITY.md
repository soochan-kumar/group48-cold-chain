# Phase I rubric and deliverable traceability

The supplied assignment brief assigns 10 marks: problem/use cases (1), architecture/design (2), core implementation (4), initial testing/evidence (1), and individual contribution/video (2). This audit maps the project package to those criteria without claiming external evidence that is not present.

| Criterion | Evidence in this package | Status and remaining proof |
|---|---|---|
| Problem definition and use-case analysis (1) | `DESIGN.md`, five measurable use cases, boundaries, benefits and Phase II scope in `report/` | Content prepared. Add/attach faculty scope approval evidence if required. |
| Architecture and technical design (2) | `docs/architecture.svg`, `docs/dialogue_flow.svg`, intent/entity catalog, module interfaces, state/data model, deployment and technology trade-offs in `DESIGN.md` | Content prepared. Team should verify the diagrams and explanations match its final code and approved scope. |
| Core functional implementation (4) | `cli.py`, `coldchain.py`, SQLite persistence, conversational context/slot filling, quarantine and disposition gate, local run instructions | 14 local tests pass. The group still needs to reproduce the run in BITS Prayogshala and capture its own verification screenshots as required by the brief. |
| Initial testing and execution evidence (1) | `TESTS.md`, `tests/test_coldchain.py`, `evidence/unit_tests.txt`, `evidence/cli_demo_transcript.txt`, five isolated captured runs in `evidence/scenario_transcripts.md` | Local evidence is genuine and reproducible; it is not a Prayogshala screenshot or human-user study. Add team-generated institutional screenshots/logs. |
| Individual contribution and video (2) | Proposed module allocation in `CONTRIBUTIONS.md`; walkthrough plan in `evidence/demo_outline.md` | Not complete: add four real names/registration numbers, coordinator, actual module ownership, challenge/resolution, commit evidence and timestamps; record/upload/test the 12–20 minute Stream video. This portion cannot be evidenced by a proposed split. |

## Mandatory package checks

| Brief requirement | Location/status |
|---|---|
| Report as PDF named `Group_[ID]_A1_PhaseI_Report.pdf` | `report/Group_48_A1_PhaseI_Report.pdf`; team identity/video/URL fields remain pending |
| Four-person identification and contribution matrix | Appendix in report and `CONTRIBUTIONS.md`; names/IDs must be added by team |
| GitHub URL, readable history and `assignment-1` tag | `GITHUB_LINK.txt`; not supplied or created |
| Microsoft Stream URL with institutional access | `STREAM_LINK.txt`; recording not available |
| BITS Prayogshala development/testing and report screenshots | Not performed in this local workspace; team action required |
| Reproduction instructions/dependencies/safe environment example | `README.md`, `requirements.txt`, `.env.example` |
| AI-assistance disclosure | `AI_USAGE.md` and report |

No member identity, approval, commit, signature, institutional run, screenshot, or video claim should be added unless the team can verify it.
