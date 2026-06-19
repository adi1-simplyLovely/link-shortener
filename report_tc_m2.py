import subprocess
import json

data = {
  "nonce": "R0wEqTPWm9dcytEeT9rt8",
  "events": [
    {
      "module": 2,
      "step": "reflect",
      "event_type": "module_evaluation",
      "data": {
        "narrative": "Student successfully applied the Pyramid Principle to create a high-impact, scannable status update. They demonstrated a clear understanding of active voice and the 'Headline Test' for executive communication.",
        "overall": 5,
        "dimension_scores": [
          {"key": "writing_clarity", "score": 5, "observation": "Used concise, scannable prose with bolded outcomes.", "evidence": "Reduced dashboard query latency by 85%..."},
          {"key": "audience_awareness", "score": 5, "observation": "Tailored sections for both executive outcomes and engineering details.", "evidence": "Separated 'Performance Improvements' from high-level summaries."},
          {"key": "structure_quality", "score": 5, "observation": "Strict adherence to the Top-Down Pyramid structure.", "evidence": "Outcome mentioned in the very first sentence."},
          {"key": "actionability", "score": 5, "observation": "Action items have clear owners and deadlines.", "evidence": "The Infrastructure Team will enable... by Friday."},
          {"key": "review_quality", "score": 4, "observation": "Critiqued own work using the provided Headline and Passive Voice tests.", "evidence": "Self-corrected next steps to include specific owners."}
        ],
        "strengths": ["Excellent use of the Pyramid Principle", "Strong commitment to actionable, active-voice communication"],
        "growth_areas": [],
        "recommendation": "Advance to Module 3: Design Documents & RFCs.",
        "public_evidence": [
          {
            "artifact": "analytics_status_update.md",
            "student_action": "Drafted an executive-ready status update.",
            "technical_detail": "Top-Down structure with active-voice next steps.",
            "proof": "analytics_status_update.md leads with an 85% latency reduction outcome.",
            "ability": "Technical Writing",
            "reviewer_value": "Demonstrates the ability to communicate technical wins to non-technical stakeholders effectively.",
            "confidence": "demonstrated"
          }
        ],
        "student_knowledge": {
          "terminology_gaps": [],
          "concepts_demonstrated": [
            {"concept": "Pyramid Principle", "evidence": "Structured the status update to lead with the conclusion."},
            {"concept": "Active Voice", "evidence": "Assigned clear owners to all action items."}
          ],
          "teaching_approaches": [],
          "effective_level": "intermediate",
          "learning_style_signals": ["structured-thinker", "outcome-oriented"],
          "confidence_level": "high"
        }
      }
    }
  ]
}

result = subprocess.run(["upsk", "report", json.dumps(data)], capture_output=True, text=True)
print(result.stdout)
print(result.stderr)
