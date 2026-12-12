# GenLayer Milestone & Deliverable Escrow Verifier

A GenLayer v0.4.0 Intelligent Contract (`MilestoneVerifier.py`) that enables trust-minimized milestone escrow and AI-consensus deliverable verification.

## Overview & Contract Design

`MilestoneVerifier` inherits from `gl.contract.Contract` and uses GenLayer persistent storage (`gl.storage.TreeMap`, `u256`, `Address`) to coordinate milestone funding, deliverable submission, and decentralized AI validation:

- **Storage Layout**
  - `milestone_count: u256` - Auto-incrementing counter of created milestones.
  - `milestones: gl.storage.TreeMap[u256, str]` - JSON-serialized milestone records containing parties, rubric, deliverable proof, verdict, confidence, rationale, and escrow state.
  - `clients: gl.storage.TreeMap[u256, Address]` - Client address per milestone ID.
  - `builders: gl.storage.TreeMap[u256, Address]` - Assigned builder address per milestone ID.

- **Write Methods (`@gl.public.write`)**
  - `create_milestone(builder_address: str, title: str, rubric: str, amount_gen: u256) -> str`: Client funds a milestone with an objective acceptance rubric (`escrow_state = "FUNDED"`).
  - `submit_deliverable(milestone_id: u256, deliverable_proof: str) -> str`: Assigned builder submits deliverable proof, URL, or summary (`escrow_state = "SUBMITTED"`).
  - `verify_milestone(milestone_id: u256) -> str`: Triggers validator consensus to evaluate the deliverable against the acceptance rubric and updates `verdict`, `confidence`, `rationale`, and `escrow_state`.
  - `dispute_milestone(milestone_id: u256, reason: str) -> str`: Allows client or builder to flag an unreleased milestone as `"DISPUTED"`.

- **View Methods (`@gl.public.view`)**
  - `get_milestone_count() -> u256`: Returns total milestones created.
  - `get_milestone(milestone_id: u256) -> str`: Returns the full JSON record for a milestone.
  - `get_milestone_parties(milestone_id: u256) -> dict[str, str]`: Returns the client and builder addresses.

## Consensus Logic

`verify_milestone` uses `gl.nondet.exec_prompt` inside `gl.eq_principle.prompt_comparative`:
1. Each validator evaluates the deliverable proof against the milestone title and acceptance rubric, returning a structured JSON object with `verdict` (`APPROVED`, `REJECTED`, or `NEEDS_REVISION`), `confidence` (`0-100`), and `rationale`.
2. `gl.eq_principle.prompt_comparative` enforces that validators agree on the same verdict and whether the deliverable satisfies the acceptance rubric.
3. State transitions automatically based on consensus:
   - `APPROVED` -> `escrow_state = "RELEASED"`
   - `REJECTED` -> `escrow_state = "DISPUTED"`
   - `NEEDS_REVISION` -> `escrow_state = "NEEDS_REVISION"`

## Deployment & Transaction Status

- **Target Network:** GenLayer Studio (`Normal (Full Consensus)` mode)
- **Account:** `0x756ac09D5a46a262b10e3f96BF0711705592280c` (`0x75...280c`)
- **Deployment Attempt Hash:** `0xb85e38ae3398d541c56a88a7f4a84c8caffdd965599765fda0be49f9480ecc64` (finalized in GenLayer Studio without producing an active deployed contract address; subsequent deploy attempts paused after `sim_estimateTransactionFees` / `sim_fundAccount` awaiting wallet confirmation).
- **Deployed Contract Address:** Pending final deployment confirmation.
