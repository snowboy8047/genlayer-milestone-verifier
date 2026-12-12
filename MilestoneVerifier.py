# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import json
import typing
import genlayer as gl
from genlayer.types import *


class MilestoneVerifier(gl.contract.Contract):
    milestone_count: u256
    milestones: gl.storage.TreeMap[u256, str]
    clients: gl.storage.TreeMap[u256, Address]
    builders: gl.storage.TreeMap[u256, Address]

    def __init__(self):
        self.milestone_count = u256(0)

    @gl.public.write
    def create_milestone(
        self,
        builder_address: str,
        title: str,
        rubric: str,
        amount_gen: u256,
    ) -> str:
        if title.strip() == "" or rubric.strip() == "":
            raise Exception("Title and acceptance rubric must not be empty")
        if int(amount_gen) <= 0:
            raise Exception("Escrow amount must be greater than zero")

        builder = Address(builder_address)
        next_id = u256(int(self.milestone_count) + 1)
        self.milestone_count = next_id
        self.clients[next_id] = gl.message.sender_address
        self.builders[next_id] = builder

        record = {
            "id": int(next_id),
            "client": str(gl.message.sender_address),
            "builder": str(builder),
            "title": title,
            "rubric": rubric,
            "amount_gen": int(amount_gen),
            "deliverable_proof": "",
            "verdict": "PENDING",
            "confidence": 0,
            "rationale": "",
            "escrow_state": "FUNDED",
        }
        self.milestones[next_id] = json.dumps(record)
        return str(int(next_id))

    @gl.public.write
    def submit_deliverable(self, milestone_id: u256, deliverable_proof: str) -> str:
        raw = self.milestones.get(milestone_id, "")
        if raw == "":
            raise Exception("Milestone not found")
        if gl.message.sender_address != self.builders[milestone_id]:
            raise Exception("Only the assigned builder can submit deliverable proof")
        if deliverable_proof.strip() == "":
            raise Exception("Deliverable proof must not be empty")

        record = json.loads(raw)
        if record["escrow_state"] == "RELEASED":
            raise Exception("Milestone escrow has already been released")

        record["deliverable_proof"] = deliverable_proof
        record["verdict"] = "PENDING"
        record["confidence"] = 0
        record["rationale"] = ""
        record["escrow_state"] = "SUBMITTED"
        self.milestones[milestone_id] = json.dumps(record)
        return "SUBMITTED"

    @gl.public.write
    def verify_milestone(self, milestone_id: u256) -> str:
        raw = self.milestones.get(milestone_id, "")
        if raw == "":
            raise Exception("Milestone not found")

        record = json.loads(raw)
        if record["escrow_state"] != "SUBMITTED":
            raise Exception("Milestone must be in SUBMITTED state to verify")

        prompt = f"""
You are an impartial milestone escrow validator. Evaluate whether the builder's deliverable satisfies the client's objective acceptance rubric.

Milestone Title: {record["title"]}
Acceptance Rubric: {record["rubric"]}
Deliverable Proof / Summary: {record["deliverable_proof"]}

Respond ONLY with a valid JSON object (no markdown fences) containing:
- "verdict": strictly one of "APPROVED", "REJECTED", or "NEEDS_REVISION"
- "confidence": integer from 0 to 100
- "rationale": concise objective explanation referencing the rubric criteria
"""

        def non_det() -> str:
            return gl.nondet.exec_prompt(prompt)

        consensus_raw = gl.eq_principle.prompt_comparative(
            non_det,
            "Both outputs must be valid JSON objects that agree on the same verdict (APPROVED, REJECTED, or NEEDS_REVISION) and whether the deliverable satisfies the acceptance rubric.",
        )

        cleaned = consensus_raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            cleaned = "\n".join(lines).strip()

        parsed = json.loads(cleaned)
        verdict = str(parsed.get("verdict", "NEEDS_REVISION")).upper().strip()
        if verdict not in ("APPROVED", "REJECTED", "NEEDS_REVISION"):
            verdict = "NEEDS_REVISION"

        confidence = int(parsed.get("confidence", 50))
        if confidence < 0:
            confidence = 0
        if confidence > 100:
            confidence = 100

        rationale = str(parsed.get("rationale", "Evaluated against rubric."))

        if verdict == "APPROVED":
            escrow_state = "RELEASED"
        elif verdict == "REJECTED":
            escrow_state = "DISPUTED"
        else:
            escrow_state = "NEEDS_REVISION"

        record["verdict"] = verdict
        record["confidence"] = confidence
        record["rationale"] = rationale
        record["escrow_state"] = escrow_state
        self.milestones[milestone_id] = json.dumps(record)
        return json.dumps(record)

    @gl.public.write
    def dispute_milestone(self, milestone_id: u256, reason: str) -> str:
        raw = self.milestones.get(milestone_id, "")
        if raw == "":
            raise Exception("Milestone not found")
        sender = gl.message.sender_address
        if sender != self.clients[milestone_id] and sender != self.builders[milestone_id]:
            raise Exception("Only client or builder can dispute this milestone")

        record = json.loads(raw)
        if record["escrow_state"] == "RELEASED":
            raise Exception("Cannot dispute an already released milestone")

        record["escrow_state"] = "DISPUTED"
        record["rationale"] = f"Disputed: {reason}"
        self.milestones[milestone_id] = json.dumps(record)
        return "DISPUTED"

    @gl.public.view
    def get_milestone_count(self) -> u256:
        return self.milestone_count

    @gl.public.view
    def get_milestone(self, milestone_id: u256) -> str:
        return self.milestones.get(milestone_id, json.dumps({"error": "Milestone not found"}))

    @gl.public.view
    def get_milestone_parties(self, milestone_id: u256) -> dict[str, str]:
        if self.milestones.get(milestone_id, "") == "":
            return {"error": "Milestone not found"}
        return {
            "client": str(self.clients[milestone_id]),
            "builder": str(self.builders[milestone_id]),
        }
