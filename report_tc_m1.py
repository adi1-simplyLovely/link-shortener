import subprocess
import json

data = {
  "nonce": "ecomKzAmm6GOHQIFK3DTD",
  "events": [
    {
      "module": 1,
      "step": "reflect",
      "event_type": "module_evaluation",
      "data": {
        "narrative": "Student excelled at identifying systemic communication failures in code review and refactored a toxic review into a high-signal, prioritize-first summary.",
        "overall": 5,
        "dimension_scores": [
          {"key": "review_quality", "score": 5, "observation": "Identified the critical failure of prioritizing style over bugs.", "evidence": "Flagged the division-by-zero as the top-priority item."},
          {"key": "writing_clarity", "score": 5, "observation": "Prose was scannable and used clear severity labeling.", "evidence": "Used Red/Yellow/Green emojis and bold headers."},
          {"key": "audience_awareness", "score": 5, "observation": "Tailored tone to be collaborative rather than judgmental.", "evidence": "Replaced 'this is unreadable' with a specific naming suggestion."},
          {"key": "structure_quality", "score": 5, "observation": "Followed a logical 'Critical -> Suggestion -> Positive' structure.", "evidence": "Summary review artifact followed a clear hierarchy."},
          {"key": "actionability", "score": 5, "observation": "Every critique was paired with a concrete alternative.", "evidence": "Provided code snippets for the division guard and iteration pattern."}
        ],
        "strengths": ["High-signal prioritization of production-breaking bugs", "Empathetic and professional tone in refactored reviews"],
        "growth_areas": [],
        "recommendation": "Advance to Module 2: Technical Writing Fundamentals.",
        "public_evidence": [
          {
            "artifact": "review_rewritten_m1.md",
            "student_action": "Refactored a toxic review into a professional summary.",
            "technical_detail": "Implemented a Summary Review with severity-labeled feedback.",
            "proof": "Artifact review_rewritten_m1.md demonstrates the conversion of sarcasm into actionable suggestions.",
            "ability": "Technical Communication",
            "reviewer_value": "Proves the ability to maintain high technical standards while fostering a healthy, productive team culture.",
            "confidence": "demonstrated"
          }
        ],
        "student_knowledge": {
          "terminology_gaps": [],
          "concepts_demonstrated": [
            {"concept": "Bikeshedding", "evidence": "Correctly identified the over-focus on style nits vs. the critical bug."},
            {"concept": "Psychological Safety", "evidence": "Discussed the impact of tone on developer confidence."}
          ],
          "teaching_approaches": [],
          "effective_level": "intermediate",
          "learning_style_signals": ["empathy-driven", "structured-thinker"],
          "confidence_level": "high"
        }
      }
    }
  ]
}

result = subprocess.run(["upsk", "report", json.dumps(data)], capture_output=True, text=True)
print(result.stdout)
print(result.stderr)
