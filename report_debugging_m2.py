import subprocess
import json

data = {
  "events": [
    {
      "module": 2,
      "step": "reflect",
      "event_type": "module_evaluation",
      "data": {
        "narrative": "Student demonstrated exceptional log literacy by identifying a subtle log injection vulnerability and correctly diagnosing a UTC/Local timezone mismatch.",
        "overall": 5,
        "dimension_scores": [
          {"key": "hypothesis_quality", "score": 4, "observation": "Predicted timezone logic failure correctly.", "evidence": "Explained how midnight IST vs UTC affects expiry."},
          {"key": "log_literacy", "score": 5, "observation": "Identified malformed JSON fragment in injected log.", "evidence": "Pointed out the trailing '\"}' as proof of injection."},
          {"key": "reproduction_skill", "score": 4, "observation": "Understood the variables needed to trigger the injection.", "evidence": "Correctly identified the newline character as the vector."},
          {"key": "communication_under_pressure", "score": 4, "observation": "Clear and structured technical explanations.", "evidence": "Detailed answers to reflection questions."},
          {"key": "root_cause_depth", "score": 5, "observation": "Traced injection to lack of sanitization at the boundary.", "evidence": "Identified the specific logic gap in the logger."},
          {"key": "postmortem_quality", "score": 4, "observation": "Strong reasoning about preventing classes of bugs.", "evidence": "Suggested watchdog logs to prevent future mismatches."}
        ],
        "strengths": ["Forensic analysis of structured logs", "Root cause identification"],
        "growth_areas": [],
        "recommendation": "Advance to Module 3: Reproduction Science.",
        "public_evidence": [
          {
            "artifact": "Link Shortener API",
            "student_action": "Implemented Request ID traceability and log sanitization.",
            "technical_detail": "Middleware for UUID tagging and newline escaping in log output.",
            "proof": "Verified Request ID consistency across events and blocked/sanitized injection attempts.",
            "ability": "Log Literacy & Observability",
            "reviewer_value": "Demonstrates ability to implement forensic-ready logging and secure against log injection attacks.",
            "confidence": "demonstrated"
          }
        ],
        "student_knowledge": {
          "terminology_gaps": [],
          "concepts_demonstrated": [{"concept": "Log Injection", "evidence": "Diagnosed and fixed."}, {"concept": "Request Traceability", "evidence": "Implemented with Middleware."}],
          "teaching_approaches": [],
          "effective_level": "intermediate",
          "learning_style_signals": ["learns-by-doing"],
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
