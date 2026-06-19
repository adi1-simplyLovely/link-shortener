import subprocess
import json

data = {
  "events": [
    {
      "module": 3,
      "step": "reflect",
      "event_type": "module_evaluation",
      "data": {
        "narrative": "Student demonstrated exceptional reproduction skills by building synthetic stress tests that exposed both crash-inducing and silent-corruption race conditions. They correctly identified the systemic issue with non-atomic database operations.",
        "overall": 5,
        "dimension_scores": [
          {"key": "hypothesis_quality", "score": 5, "observation": "Identified concurrency as the 'hidden variable' in flaky failures.", "evidence": "Chose Synthetic Repro over log replay because race conditions require overlapping timing windows."},
          {"key": "log_literacy", "score": 4, "observation": "Used precise log timestamps to detect stale data.", "evidence": "Compared DB last_accessed_at to the request window to prove corruption."},
          {"key": "reproduction_skill", "score": 5, "observation": "Built a deterministic repro for a 'flaky' production bug.", "evidence": "Triggered 85% data loss on command with repro_analytics.py."},
          {"key": "communication_under_pressure", "score": 4, "observation": "Direct and technically accurate responses to interludes.", "evidence": "Correctly identified server_id as the key field for isolating rogue instances."},
          {"key": "root_cause_depth", "score": 5, "observation": "Traced failures to Check-then-Act and Read-Modify-Write patterns.", "evidence": "Implemented atomic SQL increments to eliminate the timing window."},
          {"key": "postmortem_quality", "score": 4, "observation": "Suggested robust remediation patterns.", "evidence": "Advocated for database-level atomicity over application-level checks."}
        ],
        "strengths": ["Deterministic reproduction of concurrent bugs", "Deep understanding of atomic database operations"],
        "growth_areas": [],
        "recommendation": "Advance to Module 4: The Debugging Toolbox.",
        "public_evidence": [
          {
            "artifact": "Reproduction Suite",
            "student_action": "Built synthetic stress-test scripts for concurrency debugging.",
            "technical_detail": "Asyncio-based concurrent request generator with integrity-check validation.",
            "proof": "repro_race.py and repro_analytics.py successfully isolated two distinct race conditions.",
            "ability": "Reproduction Science",
            "reviewer_value": "Proves the ability to turn intermittent 'flaky' production issues into deterministic, solvable bugs.",
            "confidence": "demonstrated"
          }
        ],
        "student_knowledge": {
          "terminology_gaps": [],
          "concepts_demonstrated": [{"concept": "Race Condition", "evidence": "Reproduced and fixed."}, {"concept": "Atomic Update", "evidence": "Implemented using SQL expressions."}],
          "teaching_approaches": [],
          "effective_level": "intermediate",
          "learning_style_signals": ["hypothesis-driven"],
          "confidence_level": "high"
        }
      }
    }
  ]
}

json_str = json.dumps(data)

result = subprocess.run(["upsk", "report", json_str], capture_output=True, text=True)
print("Return code:", result.returncode)
print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
