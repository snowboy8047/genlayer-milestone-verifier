# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import json
import genlayer as gl
from genlayer.types import *


class MilestoneVerifier(gl.contract.Contract):
    milestone_count: u256
    milestones: gl.storage.TreeMap[u256, str]
    clients: gl.storage.TreeMap[u256, Address]
    builders: gl.storage.TreeMap[u256, Address]

    def __init__(self) -> None:
        self.milestone_count = u256(0)

    def _fetch_proof_urls(self, urls_csv: str) -> str:
        urls = [u.strip() for u in urls_csv.split(",") if u.strip().startswith(("http://", "https://"))]
        if not urls:
            return "No external proof URLs provided."
        chunks = []
        for url in urls[:3]:
            try:
                content = gl.nondet.web.render(url, mode="text")
                snippet = content[:1500].replace("\n", " ").strip()
                chunks.append(f"[FETCHED {url}]: {snippet}")
            except Exception as e:
                chunks.append(f"[FETCH_FAILED {url}]: {str(e)}")
        return "\n".join(chunks)

    def _parse_json(self, raw: str) -> dict:
        cleaned = raw.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)

    @gl.public.write
    def create_milestone(self, builder_address: str, title: str, deliverables: str, rubric_criteria: str) -> u256:
        assert len(title.strip()) > 0, "Title cannot be empty"
        assert len(deliverables.strip()) > 0, "Deliverables cannot be empty"
        assert len(rubric_criteria.strip()) > 0, "Rubric criteria cannot be empty"

        mid = self.milestone_count
        self.clients[mid] = gl.message.sender_address
        self.builders[mid] = Address(builder_address.strip())

        record = {
            "id": int(mid),
            "title": title.strip(),
            "deliverables": deliverables.strip(),
            "rubric_criteria": rubric_criteria.strip(),
            "status": "PENDING",
            "deliverable_proof": "",
            "proof_urls": "",
            "fetched_evidence_summary": "",
            "rubric_breakdown": [],
            "overall_score": 0,
            "verdict_note": "",
            "challenge_reason": "",
            "counter_evidence_urls": "",
            "adjudication_note": "",
        }
        self.milestones[mid] = json.dumps(record)
        self.milestone_count = u256(int(mid) + 1)
        return mid

    @gl.public.write
    def submit_deliverable(self, milestone_id: u256, deliverable_proof: str, proof_urls: str) -> str:
        assert milestone_id in self.milestones, "Milestone not found"
        assert gl.message.sender_address == self.builders[milestone_id], "Only assigned builder can submit deliverable"
        record = json.loads(self.milestones[milestone_id])
        assert record["status"] in ("PENDING", "REJECTED"), f"Cannot submit in status {record['status']}"
        assert len(deliverable_proof.strip()) > 0 or len(proof_urls.strip()) > 0, "Proof or URLs required"

        title = record["title"]
        deliverables = record["deliverables"]
        rubric = record["rubric_criteria"]
        proof = deliverable_proof.strip()
        urls = proof_urls.strip()

        def verify_against_rubric() -> str:
            fetched = self._fetch_proof_urls(urls)
            prompt = (
                f"You are an objective technical milestone auditor.\n"
                f"Milestone Title: {title}\n"
                f"Expected Deliverables: {deliverables}\n"
                f"Rubric Criteria: {rubric}\n"
                f"Builder Proof Notes: {proof}\n"
                f"Live Fetched Proof URLs:\n{fetched}\n\n"
                f"Evaluate each rubric criterion against the live fetched URL content and proof notes. "
                f"Return ONLY valid JSON with keys: "
                f'"passed" (boolean), '
                f'"overall_score" (integer 0-100), '
                f'"fetched_evidence_summary" (concise summary of what was verified at the URLs), '
                f'"rubric_breakdown" (list of objects with "criterion", "met" boolean, "evidence" string), '
                f'"verdict_note" (clear summary of audit result).'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_comparative(
            verify_against_rubric,
            "Passed boolean must match; overall_score within 15 points; rubric_breakdown and verdict_note must agree on key findings.",
        )
        data = self._parse_json(raw)
        passed = bool(data.get("passed", False))
        score = max(0, min(100, int(data.get("overall_score", 0))))

        record["deliverable_proof"] = proof
        record["proof_urls"] = urls
        record["fetched_evidence_summary"] = str(data.get("fetched_evidence_summary", ""))[:600]
        record["rubric_breakdown"] = data.get("rubric_breakdown", [])
        record["overall_score"] = score
        record["verdict_note"] = str(data.get("verdict_note", ""))[:1000]
        record["status"] = "VERIFIED" if passed else "REJECTED"
        self.milestones[milestone_id] = json.dumps(record)
        return record["status"]

    @gl.public.write
    def challenge_verdict(self, milestone_id: u256, challenge_reason: str, counter_evidence_urls: str) -> str:
        assert milestone_id in self.milestones, "Milestone not found"
        record = json.loads(self.milestones[milestone_id])
        assert record["status"] in ("VERIFIED", "REJECTED"), f"Cannot challenge in status {record['status']}"
        reason = challenge_reason.strip()
        assert len(reason) > 0, "Challenge reason cannot be empty"
        counter_urls = counter_evidence_urls.strip()

        def adjudicate() -> str:
            counter_fetched = self._fetch_proof_urls(counter_urls)
            prompt = (
                f"You are an appellate milestone adjudicator.\n"
                f"Milestone: {record['title']}\n"
                f"Rubric Criteria: {record['rubric_criteria']}\n"
                f"Previous Status: {record['status']} (Score: {record['overall_score']})\n"
                f"Previous Evidence Summary: {record['fetched_evidence_summary']}\n"
                f"Previous Verdict Note: {record['verdict_note']}\n"
                f"Challenge Reason: {reason}\n"
                f"Live Counter-Evidence URLs:\n{counter_fetched}\n\n"
                f"Weigh the original rubric audit against the challenge and live counter-evidence. "
                f"Return ONLY valid JSON with keys: "
                f'"decision" ("ADJUDICATED_VERIFIED", "ADJUDICATED_REJECTED", or "NEEDS_REVIEW"), '
                f'"overall_score" (integer 0-100), '
                f'"adjudication_note" (comparative explanation).'
            )
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_comparative(
            adjudicate,
            "Decision must match; overall_score within 15 points; adjudication_note must agree.",
        )
        data = self._parse_json(raw)
        decision = str(data.get("decision", "NEEDS_REVIEW")).upper()
        if decision not in ("ADJUDICATED_VERIFIED", "ADJUDICATED_REJECTED", "NEEDS_REVIEW"):
            decision = "NEEDS_REVIEW"

        record["challenge_reason"] = reason
        record["counter_evidence_urls"] = counter_urls
        record["overall_score"] = max(0, min(100, int(data.get("overall_score", record["overall_score"]))))
        record["adjudication_note"] = str(data.get("adjudication_note", ""))[:1000]
        record["status"] = decision
        self.milestones[milestone_id] = json.dumps(record)
        return decision

    @gl.public.view
    def get_milestone(self, milestone_id: u256) -> str:
        assert milestone_id in self.milestones, "Milestone not found"
        return self.milestones[milestone_id]

    @gl.public.view
    def get_milestone_count(self) -> u256:
        return self.milestone_count
