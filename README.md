# GenLayer Milestone & Deliverable Verifier

A GenLayer v0.4.0 Intelligent Contract (`MilestoneVerifier.py`) for trust-minimized milestone deliverable verification using **live URL fetching** (`gl.nondet.web.render`), **structured rubric auditing**, and **comparative AI consensus** (`gl.eq_principle.prompt_comparative`).

## Key Features (Addressing Steward Feedback)

1. **Live URL Fetching (`_fetch_proof_urls`):**
   - Accepts comma-separated `proof_urls` (and `counter_evidence_urls` during challenges) and fetches live page text via `gl.nondet.web.render(url, mode="text")` inside the GenVM consensus block (up to 3 URLs per evaluation, with graceful fetch-error reporting).
   - Stores a `fetched_evidence_summary` on-chain so validators and reviewers can audit what was actually retrieved.
2. **Structured Rubric Verification (`submit_deliverable`):**
   - Evaluates builder proof notes and live fetched URLs against each criterion in `rubric_criteria`.
   - Produces a per-criterion `rubric_breakdown` (`criterion`, `met`, `evidence`), an `overall_score` (0–100), and transitions milestone status to `VERIFIED` or `REJECTED`.
3. **Appellate Challenge Adjudication (`challenge_verdict`):**
   - Allows challenging a `VERIFIED` or `REJECTED` verdict with `challenge_reason` and live `counter_evidence_urls`, weighing original rubric findings against freshly fetched counter-evidence to reach `ADJUDICATED_VERIFIED`, `ADJUDICATED_REJECTED`, or `NEEDS_REVIEW`.

## Contract Methods (`MilestoneVerifier.py`)

- `create_milestone(builder_address, title, deliverables, rubric_criteria) -> u256` — Creates a milestone in `PENDING` status with explicit rubric criteria.
- `submit_deliverable(milestone_id, deliverable_proof, proof_urls) -> str` — Fetches live proof URLs and evaluates deliverables against the rubric.
- `challenge_verdict(milestone_id, challenge_reason, counter_evidence_urls) -> str` — Fetches live counter-evidence URLs and runs comparative appellate adjudication.
- `get_milestone(milestone_id) -> str` / `get_milestone_count() -> u256` — Read-only state getters.
