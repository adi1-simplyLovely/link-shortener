# SkillSwap - Booking Feature Decomposition

## 1. Horizontal Layers (The "What")
To build the booking feature, we have to touch every layer of the stack:

*   **Data Layer (Persistence):**
    *   `bookings` table: `id`, `user_id`, `provider_id`, `status` (PENDING, CONFIRMED), `timestamp`.
*   **Logic Layer (API/Backend):**
    *   `POST /bookings` endpoint: Validates input, checks if provider exists, saves to DB.
*   **Interface Layer (UI):**
    *   "Book Service" button on the provider profile.
    *   Success/Error notification after the action.

## 2. Minimal Vertical Slice (The "How First")
The goal is to prove the end-to-end connection without getting bogged down in complexity.

**Thinnest Wedge:**
*   **UI:** A single, hardcoded button on a mock profile page that says "Book Test Provider."
*   **API:** A simplified endpoint that accepts a `provider_id` and ignores time/date logic for now.
*   **DB:** A record is created with a `PENDING` status.
*   **Feedback:** The UI updates from "Book Now" to "Request Sent."

**Excluded (For Later Slices):**
*   Calendar/Time-slot selection.
*   Payment processing.
*   Booking cancellations/modifications.
*   Email notifications.
