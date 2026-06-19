# Delegation Strategy

## Decision
**Strategy**: Task-by-Task

## Reasoning
Working with an unfamiliar codebase and a feature as complex as team invitations (which involves auth, users, email, and expiry logic) requires tight control. A "Full Autopilot" approach would likely lead to cascading errors where a single wrong assumption about the data model or system boundaries propagates through the entire feature.

By using a Task-by-Task approach, I can:
- Catch mismatches with the existing schema early.
- Review smaller, more manageable diffs (30 lines vs 500 lines).
- Ensure each piece of the implementation is defensive and aligned with the project's standards before moving to the next.

I intend to move toward a **Hybrid** approach once I've gained enough familiarity with the codebase to identify isolated, well-scoped tasks that can be safely delegated via autopilot.
