# 08 — Compliance baseline: Australia and India

An initial architecture checklist, **not a legal determination**. Applicability depends on the platform's role, products, data, customers and regulated-entity relationships. Obtain qualified Australian and Indian legal/compliance review before launch or processing customer data.

| Area | Australia | India | Architecture guideline |
|---|---|---|---|
| Privacy, consent, deletion | Privacy Act 1988 / APPs (incl. APP 8 cross-border) and Notifiable Data Breaches scheme, where applicable | DPDP Act and applicable rules/commencement provisions | Record consent and purpose; purpose limitation, retention schedules, access/correction, deletion workflows, auditable consent history |
| Residency / regulated sector | APP 8; APRA CPS 230/234 where in scope | RBI data-localisation directions for covered data/services; SEBI cybersecurity requirements for entities in scope | Regional placement and tenant/data-class separation (e.g. `ap-southeast-2`, `ap-south-1`) where law, contract or risk policy requires. Make region routing, keys, backups, cross-border transfers explicit; don't treat all financial data as one localization class |
| Open banking / aggregation | Consumer Data Right, when accessing CDR data, via an accredited/approved arrangement | RBI Account Aggregator framework and broker/API requirements, when applicable | Integrate via authorized providers and consent flows. Assess (don't assume): Basiq/Yodlee (AU); Finvu/OneMoney or broker APIs (IN). Verify authorization, coverage, terms |
| Security / incident response | ASD Essential Eight baseline; ISO 27001/SOC 2; APRA where applicable | CERT-In directions (incl. six-hour reporting) and SEBI CSCRF for entities in scope | Central logging/alerting, incident playbooks, evidence preservation, access reviews, vulnerability management, tested escalation. Configure reporting for the shortest applicable deadline |

## Implementation controls

Classify data by jurisdiction and sensitivity; attach residency/retention policy to each data class; region-aware storage/backups; encryption with controlled key access; least-privilege IAM; consent and deletion audit trails; redaction before telemetry export. **Do not send raw PII, account details, holdings or secrets to LLM providers or observability systems unless approved under policy and contract** (see ADR-0004 and decision D3).

This baseline does not establish that the platform is licensed, accredited or compliant. Validate current legislation, regulatory directions, provider status and reporting obligations with qualified advisers.
