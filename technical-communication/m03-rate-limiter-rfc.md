# RFC: API Rate Limiting Infrastructure

**Author:** Aditya Chauhan
**Status:** Draft — Request for Comments
**Date:** 2026-05-13

---

## Problem Statement

Our public API has no automated throttle. Last week, a single customer accidentally fired 50,000 requests/minute, degrading service for all other users. An on-call engineer mitigated it at 2 AM by manually editing a config file and redeploying — a process that took 23 minutes and required production access.

This is not an isolated risk. As we move toward a paid tier with rate-limit guarantees, we cannot promise SLA tiers we have no infrastructure to enforce. Every day without automated throttling is a day one customer can take down everyone else.

---

## Proposed Approach

Sliding window rate limiting implemented as FastAPI middleware, with counters stored in Redis.

**How it works:** every incoming request passes through middleware that constructs a key from the API key and current time window. The middleware increments an atomic counter in Redis and checks it against the configured limit. Requests over the limit receive `429 Too Many Requests` immediately, before hitting any route handler.

**Three technical decisions:**

- **Where it sits:** App middleware. We have no API gateway today. Middleware ships in days without new infrastructure, and we can add gateway-level limiting later when the paid tier architecture is decided. Belt-and-suspenders is the right long-term posture, but not the right first step.
- **Algorithm:** Sliding window. Fixed window allows boundary doubling — a customer can exhaust their quota in the last second of one window and the first second of the next, effectively doubling their burst. Sliding window prevents this. Token bucket is more precise but harder to reason about during a 2 AM incident.
- **Counter storage:** Redis. Per-server memory breaks under horizontal scaling — each instance tracks its own count, multiplying effective limits by server count. Redis gives us shared atomic counters that are correct regardless of instance count.

---

## Alternatives Considered

**A: API Gateway rate limiting (Kong, AWS API Gateway)**
Correct long-term architecture. Gateway-level limiting protects the app even if app code has bugs. Rejected for now because we have no gateway in place and introducing one is a separate infrastructure decision with its own timeline, cost, and migration risk. This RFC solves the immediate incident risk. Gateway limiting should be the follow-up.

**B: Fixed window with per-server memory**
Simplest possible implementation — no Redis dependency, no new infrastructure. Rejected because it fails under horizontal scaling and the boundary-doubling attack is real. Acceptable only for single-instance deployments with low abuse risk. We are neither.

**C: Token bucket + Redis** *(gap noted in review — adding for completeness)*
More precise burst handling than sliding window — clients accumulate tokens that refill at a steady rate, preventing sustained abuse while allowing legitimate short bursts. Used in production by Stripe and others. Rejected here because token bucket state is harder to inspect during incidents: "why did this customer get throttled?" requires reasoning about token balance at the time of the request, not just a counter value. Sliding window counters are directly readable and map intuitively to "requests in the last N seconds."

---

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Redis outage takes down the limiter | Define explicit fail-open or fail-closed behavior before shipping. Fail-open keeps the API up but removes protection. Fail-closed is safe but risks a Redis blip becoming a full outage. Decision needed. |
| Middleware bug bypasses limiting silently | Add an integration test that verifies 429 is returned on the 11th request when the limit is 10. No test, no deploy. |
| Legitimate traffic miscounted as abuse | Expose current limit and remaining count in response headers (`X-RateLimit-Limit`, `X-RateLimit-Remaining`). Customers can see their own usage. |
| Doing nothing | The next 50,000 req/min incident may not be accidental. Without automated throttling, mitigation requires a human with production access, at any hour. |

---

## Open Questions

1. **Fail-open or fail-closed on Redis outage?** This is a paid tier SLA question as much as a technical one. The team owning the SLA guarantees needs to weigh in before we pick a default.
2. **What are the actual limit tiers?** Free vs paid limits need to be defined before middleware config is written. Engineering can ship the infrastructure without this, but it cannot be turned on in production.
3. **Do we need per-endpoint limits or global per-key limits?** A customer hammering one expensive endpoint is a different problem from one hammering all endpoints equally.
4. **Who owns the Redis instance?** Does one already exist in our infrastructure, or does this RFC also require provisioning one?
