# Mission

## Purpose

Help a Finisher see and act on child labor exposure across its product line: when a supplier is flagged, show exactly which toys are affected and why.

## Users

Finisher staff. Each user belongs to exactly one Finisher and only ever sees and acts on that Finisher's data.

## Domain in brief

- **Retailers** sell toys to the public; **Finishers** build finished toys for retailers; **Suppliers** make toy parts across multiple factories; **Basic Materials** companies sell raw materials to suppliers.
- Retailers won't sell toys made with child labor. If a Finisher's supplier is found to use child labor, the Finisher halts all orders from that supplier until the affected toys are recalled.
- We build for the Finisher's point of view only.

## In scope

Minimum (from the assignment):

1. See toys and the relation between toys, parts, and suppliers.
2. Flag a supplier as using child labor.
3. See which toys are affected, traceable from the toy back through the parts to the flagged supplier.

Extras we commit to:

- **Unflag and recall status:** unflag a supplier, and track affected toys through order halt and recall.
- **Exposure summary:** counts of affected toys, parts, and suppliers per Finisher.
- **Search and filter:** find toys and suppliers by name or flagged status.
- **Supplier directory:** a Finisher's suppliers (those reachable through its own toys), with a toggle to view all suppliers. View-all shows only supplier reference data (name, country); acting on a supplier, such as flagging it, stays limited to the Finisher's own chain.

## Out of scope

- Deployment and infrastructure
- Real-time updates, websockets, streaming (Would be a must for a real life scenario)
- Alerting, email, notifications (Would be a must for a real life scenario)
- Sign up, password reset, roles, third-party identity providers (We keep it to already existing, seeded users)
- Retailer and Basic Materials views

## Principles

- **Isolation is enforced by the API,** never by the UI. Every query is scoped to the caller's Finisher.
- **Deliberate small scope.** Do fewer things well; record what we leave out.
- **Defensible choices.** Every line, including AI-written code, must be explainable.
- **Messy data is normalized on import.** The CSVs are flat and potentially redundant; the app works on a clean relational model.
- **Spec first.** Each phase of the roadmap starts from a written spec.
