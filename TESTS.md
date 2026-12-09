# Test plan and results

Run with `python -m unittest discover -s tests -v`. The suite uses a fresh temporary SQLite database per test; captured output is in `evidence/unit_tests.txt`.

| Scenario | Type | Expected result | Result |
|---|---|---|---|
| Create a batch, then record a temperature without repeating its ID | Multi-turn/context | The active batch is selected and quarantined on excursion | Pass |
| Record an in-range temperature | Functional | Reading is stored; status stays `IN_TRANSIT` | Pass |
| Record an out-of-range temperature | Functional | Reading and incident are stored; status becomes `QUARANTINED` | Pass |
| Try release before disposition | Negative/workflow gate | Refused; status remains quarantined | Pass |
| Record `RELEASE` disposition and request release | Functional/simulation | Only a simulated release is recorded after disposition | Pass |
| Record `DISPOSE` disposition and request release | Negative/workflow gate | Release is refused; status is `DISPOSED` | Pass |
| Start a batch request with missing fields | Dialogue quality/slot filling | Bot asks only for the next missing field, keeps prior fields, then creates the batch after completion | Pass |
| Give a temperature before naming the batch | Dialogue quality/clarification | Bot asks for the batch ID and retains the temperature across turns | Pass |
| Name an unknown batch for a pending reading | Negative/failed operation | Bot reports that no reading was saved | Pass |
| Send an unsupported request | Negative/fallback | Bot says no action was taken and gives supported request types | Pass |
| Register a batch with reversed limits | Negative/input validation | Validation error; no batch is created | Pass |
| Record a reading for an unknown batch | Negative/lookup | Lookup error; no reading is created | Pass |
| Provide malformed ISO timestamp | Negative/input validation | Clear timestamp validation error | Pass |
| Provide NaN or infinity as a temperature | Negative/input validation | Non-finite values are rejected | Pass |

Latest local run: 14 tests passed, 0 failed. This is a controlled software acceptance suite, not an independent user study or a claim of general language-understanding accuracy. The tests assess task outcomes, context carryover, release-gate behavior, invalid input recovery, and truthful success/failure/simulation messages. Product limits remain unvalidated demo inputs.
