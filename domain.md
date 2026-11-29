# Campus IT Loan Service — Domain Notes

## 1. Purpose and scope

The service manages a catalog of devices, their availability, reservations, loans, and notifications about device availability.

## 2. Terms

- **Model:** There can be multiple physical devices of a specific model, for example, MacBook Pro M2.
- **Physical unit:** One specific device belonging to a model, for example, MCP-U1.
- **Loan:** A device borrowed by a user. A loan lasts at most two days from collection.
- **Waitlist:** Users who want to be notified when a device of a specific model becomes available.

## 3. Actors

- **Visitor:** Browses the catalog of devices.
- **User:** Authenticates, browses devices and their availability, reserves devices, and subscribes to email notifications for a specific device model.
- **Staff:** Marks physical units as collected or returned; these actions record timestamps.

## 4. Use cases

### Browse catalog

- **Actor:** Visitor or user.
- **Main flow:** Browse the catalog of devices. Users can see the number available.
- **Outcome:** The catalog and, for users, device availability are displayed.

### Reserve a device

- **Actor:** User.
- **Precondition:** The user is authenticated and a device is available.
- **Main flow:** The user reserves an available device. The due date is two days after collection.
- **Outcome:** A reservation is made for the user.
- **Rule:** A physical unit is assigned at collection.

### Collect a device

- **Actor:** Staff.
- **Main flow:** Staff marks a physical unit as collected and records the timestamp.
- **Outcome:** The collection is recorded and the loan period begins.
- **Notification:** The user receives an email confirming collection.

### Return a device

- **Actor:** Staff.
- **Main flow:** Staff marks a physical unit as returned and records the timestamp.
- **Outcome:** The return is recorded and the loan ends.
- **Notifications:** The user receives an email confirming return. Waitlisted students for that model are notified by email.

### Subscribe for availability notifications

- **Actor:** User.
- **Main flow:** The user subscribes to receive an email when a specific device model becomes available.
- **Rules:** A user can subscribe only when no units of that model are available. An availability notification informs the user but does not reserve a unit.

## 5. Business rules

- **R1:** Only authenticated users can reserve a device.
- **R2:** A user can reserve only an available device.
- **R3:** The due date is two days after collection; a loan lasts at most two days per device.
- **R4:** There can be multiple physical units of a specific model; a model and a physical unit are different things.
- **R5:** When a device is returned, waitlisted students for that model are notified by email.
- **R6:** The user receives email confirmation of device collection and return.
- **R7:** Collection and return actions record timestamps.

## 6. Policies and unresolved questions

- **Q2 — Reservation expiry:** How long can a reservation remain uncollected? Can the user cancel it?
- **Q3 — Multiple loans:** Can a user have multiple active reservations or loans?
- **Q5 — Loan extension and overdue devices:** Can a loan be extended? What happens when a device is overdue?
- **Q6 — Notification subscription lifecycle:** When does a subscription end?

## 7. Notifications

- **Collection confirmation:** Email the user when staff marks the device as collected.
- **Return confirmation:** Email the user when staff marks the device as returned.
- **Availability notification:** Email waitlisted students for the model when a unit is returned.
- **Open question:** Retry and failure behavior for email delivery is not decided yet.

## 8. Examples

- Model: MacBook Pro M2.
- Physical unit: MCP-U1, one device belonging to that model.
- A loan's due date is two days after the unit is collected.
