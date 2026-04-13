
# TENDER RISK & INTELLIGENCE SCAN (TRIS)
## BNM Load Balancer Tech Refresh — Single-Pass Assessment

**Tender:** Procurement of Load Balancer Tech Refresh in Bank Negara Malaysia
**TRIS Date:** 6 April 2026
**Documents Consumed:** RFP (20pp), RFQ Procurement Notice, Appendix 6 (Commercial), Appendix 7(a) (Technical Compliance), Appendix 7(b) (Equipment List — DCC/RC/MYMINT), Appendix 7(c) (Security Requirement), Appendix 4(a) (Company Profile), Appendix 4(b) (Financial Background), Appendix 4(d) (Proposed Team), Appendix B (Statutory Declaration), Appendix 1 (SCOC), Appendix 2 (Conflict of Interest), Appendix 3 (PDPA)

**Note:** The RFP lists 19 appendices. Appendix A, 4(c), 5(a)-(d), 7(d), and 8 are standard forms, templates, and guidance documents excluded from this analysis as they do not contain substantive commercial or technical requirements. This analysis covers all documents that define the scope, obligations, and risk profile of this tender.

---

### SECTION 0 — PROJECT METADATA

| Attribute | Details | Citation | TRIS Note |
|:---|:---|:---|:---|
| **Tender Name** | Procurement of Load Balancer Tech Refresh in Bank Negara Malaysia | `[RFP, p.1, title]` | — |
| **Tender Number** | 2026/26/JDT/KN/IZ/0004 | `[App 6, header]` | Only found in Appendix 6, not on RFP cover page. |
| **Client / Issuer** | Centralised Procurement Department, Bank Negara Malaysia, Jalan Dato' Onn, 50480 KL | `[RFP, p.1]` | — |
| **Issuance Date** | 1 April 2026 | `[RFP, p.1]` | — |
| **Briefing Date** | **8 April 2026.** Note: Appendix 6 states "Site Briefing: Not Applicable" — but the Procurement Notice schedules a Tender Briefing on 8 April. Likely a virtual/portal briefing, not a physical site visit. | `[Procurement Notice, Sec 3]` `[App 6, header]` | Attend or monitor — clarifications issued here may affect bid. |
| **Closing Date / Time** | **17 April 2026, 05:00 PM** | `[RFP, p.1]` | Strict cutoff. Late proposals invalidated. Proof of posting not accepted as proof of receipt. `[RFP, cl.9.5, p.20]` |
| **Project Duration** | 4 months implementation + 1 year warranty + 5 years maintenance (3+2 basis) | `[RFP, cl.9.2(a)-(c), p.20]` | **CONTRADICTION:** RFP says "total contract period shall span five (5) years" but the phases sum to ~6.3 years. |
| **Price Validity** | 6 months from closing date; BNM may request 2-month extension | `[RFP, cl.9.4, p.20]` | Bid lock can stretch to 17 Dec 2026. |
| **Performance Bond** | **NOT ADDRESSED** in any attached document. | `[Entire pack]` | |
| **Payment Terms** | **CONTRADICTORY** — see Risk Register #1 | `[App 6, Sec 3]` vs `[RFP, cl.7.5.1, p.19]` | Critical conflict. |
| **Currency** | Malaysian Ringgit (RM) | `[App 6]` | — |
| **Submission Method** | **Online via BNM Supplier Portal only.** Suppliers must register on the Digital Operations Platform (DOP) by 17 April 2026. No submissions accepted outside the portal. To participate, email bnmtender_IT@bnm.gov.my to express intent after registration. | `[Procurement Notice, Sec 4 & 5]` | Portal-only submission. No email, no hardcopy. |
| **Key Contacts** | **Tender participation:** bnmtender_IT@bnm.gov.my. **General pre-tendering:** bnmtender_others@bnm.gov.my. **Tender-specific Q&A:** via Supplier Portal Messaging at the tender/negotiation ID. **Registration help:** +603-2784 5397 (Supplier Management). **DPO:** dpo@bnm.gov.my. **SCOC:** supplier.support@bnm.gov.my | `[Procurement Notice, Sec 4 & 5]` `[App 3]` `[SCOC]` | Tender-specific questions must go through the portal, not email. |
| **Silent Disqualifiers** | Late submission = invalid. Proof of posting not accepted. Changing Appendix 6 format/formula may result in rejection. Missing mandatory appendices = disqualification. False statutory declaration = rejection + legal exposure. **Auto-disqualification** if supplier/directors/shareholders convicted of criminal offence relating to dishonesty, fraud, drug trafficking, immigration offences (irrespective of when offence occurred), or listed on AML/sanctions lists (KDN or UNSCR). BNM not bound to accept lowest bid and reserves right to reject all vendors. | `[RFP, cl.9.5, p.20]` `[App 6, disclaimer]` `[App B]` `[Procurement Notice, Sec 1 & Disclaimer]` | Multiple procedural traps. The AML/sanctions check has no time limit — lifetime disqualifier. |
| **Optionality Asymmetry** | BNM requires 5-year maintenance pricing but is **not obligated** to procure it. One-way option — supplier prices, BNM decides later. | `[RFP, cl.1.4, p.3]` `[App 6, Sec C note]` | Price it defensively or caveat inflation/FX assumptions. |

---

### SECTION 1 — DELIVERABLES REGISTER

#### A. Hardware Supply

| Item | Qty (DCC) | Qty (RC) | Qty (MYMINT) | Citation |
|:---|:---:|:---:|:---:|:---|
| Physical Load Balancer Appliance (min 1U, 128GB RAM, 1TB SSD, 60Gbps L4 throughput) | 2 | 2 | 0 | `[RFP, cl.3.2.6(i)-(ii), p.9]` `[App 6, 1.1.1/1.2.1]` `[App 7(b), DCC-C/RC-C]` |
| Dual AC Power Supply with C13-C14 Power Cord | 2 | 2 | 0 | `[RFP, cl.3.2.6(i)-(ii), p.9]` `[App 6, 1.1.1/1.2.1]` |
| 10G SFP+ transceiver module, short range | **8** | **8** | 0 | `[RFP, cl.3.2.6(i)-(ii), p.9]` `[App 6, 1.1.1/1.2.1]` — App 7(b) hardware spec says "at least eight (8) 25G/10G SFP28/SFP+ **ports**" on the appliance. See Risk Register #21 for clarification note. |
| Virtual Load Balancer Appliance (L4/L7 SLB only) | 0 | 0 | 2 | `[RFP, cl.3.2.6(iii), p.9]` `[App 6, 1.3.1]` |

#### B. Software Licences

| Item | Qty (DCC) | Qty (RC) | Qty (MYMINT) | Citation |
|:---|:---:|:---:|:---:|:---|
| Perpetual/Subscription Licence — L4/L7 SLB, GSLB/DNS, WAF, Multi-tenancy | 2 | 2 | 0 | `[RFP, cl.3.2.6(i)-(ii), p.9]` `[App 6, 1.1.1/1.2.1]` |
| Perpetual/Subscription Licence — L4/L7 SLB only | 0 | 0 | 2 | `[RFP, cl.3.2.6(iii), p.9]` `[App 6, 1.3.1]` |
| 5-Year Maintenance HW/SW from Principal (24x7x4 SLA) | 2 | 2 | 0 | `[RFP, cl.3.2.2, p.8]` `[App 6, 1.1.1/1.2.1]` |
| 5-Year Maintenance SW from Principal (24x7x4 SLA) — MYMINT | 0 | 0 | 2 | `[RFP, cl.3.2.2, p.8]` `[App 6, 1.3.1]` |
| 5-Year Service Licensing HW/SW | 2 | 2 | 0 | `[RFP, cl.3.2.3, p.8]` `[App 6, 1.1.1/1.2.1]` |
| 5-Year Service Licensing SW — MYMINT | 0 | 0 | 2 | `[RFP, cl.3.2.3, p.8]` `[App 6, 1.3.1]` |
| All relevant software licences for features/scale — no post-deployment licensing required | Included | Included | Included | `[App 7(b), DCC-B.3]` |

#### C. Professional Services / Logical Deliverables

| Item | Citation |
|:---|:---|
| Hardware & software delivery and installation at 3 sites (DCC, RC, MYMINT) | `[RFP, cl.1.7.6(I), p.6]` `[App 7(a), 2.1.2(a)]` |
| Service planning — project timeline, network architecture design (HLD & LLD) | `[RFP, cl.1.7.6(II), p.6]` `[RFP, cl.4.1.4(II), p.10]` |
| Solution integration — NTP, PUAM/MasterSAM/SecureKi, TACACS/Cisco ISE, NAC, SCAS, SIEM/LogRhythm, SMTP, ServiceNow HAM, and "other relevant systems" | `[RFP, cl.2.1(III)(g), p.6-7]` `[App 7(a), 2.2.1(iii)]` |
| Validation, configuration and migration — physical links, VLANs, routing, interfaces, nodes, pools, virtual servers, SSL certificates, custom scripting, DNS entries, WAF rules | `[RFP, cl.2.1(III)(f), p.6]` `[App 7(a), 2.2.1(iii)]` |
| Existing environment assessment and optimal placement determination | `[RFP, cl.2.1(III)(c), p.6]` |
| Reassessment of existing LB configuration before migration | `[RFP, cl.2.1(III)(d), p.6]` |
| End-to-end service verification and migration (SLB, GSLB, WAF functionality) | `[RFP, cl.2.2, p.7]` |
| Project Management — dedicated PM, milestone tracking, periodic reports | `[RFP, cl.4.1.3, p.10]` `[App 6, Sec B.2-3]` |
| Hardware Burn Test (min 24 hours) & Hardware Acceptance Test with sign-off | `[RFP, cl.4.1.4(VII), p.10]` |
| Secure Configuration Document (SCD) — collaborated with OEM principal | `[RFP, cl.2.6, p.7]` `[RFP, cl.4.1.4(VIII), p.10]` |
| Migration/cutover assessment with pre- and post-verification | `[RFP, cl.4.1.4(IX), p.10]` `[RFP, cl.4.1.5(III), p.11]` |
| Activity Plan Document per change — requires BNM + CACOMM approval | `[RFP, cl.2.8, p.7]` `[RFP, cl.4.1.5(II), p.11]` |
| Functional, integration, performance testing and UAT | `[RFP, cl.4.1.5(V), p.11]` |
| Onsite Technical Lead during migration/cutover | `[RFP, cl.2.9, p.7]` |
| Onsite post-monitoring engineer — duration determined by BNM | `[RFP, cl.2.10, p.7]` `[RFP, cl.4.1.6(I), p.11]` |
| Software report endorsed by Product Principal | `[RFP, cl.2.5, p.7]` `[RFP, cl.4.1.4(III), p.10]` |
| Training & knowledge transfer to BNM personnel (English, hands-on preferred) | `[RFP, cl.4.1.8(I)-(VIII), p.12]` |
| Handover session with operations team within 1-year warranty | `[RFP, cl.4.1.8(VIII), p.12]` |
| Complete documentation package: BOM/Inventory, HW/SW Acceptance Doc, SCD, HLD, LLD, Config Specs, Logical Diagrams, Physical Rack Layout, As-Built, Runbook, Equipment Labelling, Product Test Docs, UAT Docs, Performance Test Docs, Training Plans | `[RFP, cl.4.1.7(III), p.11-12]` |
| Escalation flow diagram (Appendix 7(d)) | `[RFP, cl.6.6.6, p.17]` |
| Periodic and milestone reports for entire project duration | `[RFP, cl.4.1.7(I), p.11]` |
| 1-year warranty coverage including unlimited on-site/off-site support | `[RFP, cl.6.1.2, p.15]` `[RFP, cl.6.2.3, p.15]` |
| 365x24x7 Service Desk with hotline, email, fax, portal | `[RFP, cl.6.1.4, p.15]` |
| Direct access to Principal TAC for BNM personnel | `[RFP, cl.6.6.5, p.17]` |

---

### SECTION 2 — RESOURCE & QUALIFICATION MANDATES

| Requirement | Pass/Fail or Scored | Citation | TRIS Note |
|:---|:---|:---|:---|
| Malaysian-registered business (SSM Certificate + Borang 9 & 49) | PASS/FAIL | `[Procurement Notice, Sec 1.1]` `[App 4(a), item 1(a)]` | Mandatory. |
| Signed Letter of Undertaking on Confidentiality (Appendix A) | PASS/FAIL | `[Procurement Notice, Sec 1.2]` | Mandatory per Procurement Notice. |
| Letter of authorisation from product principal | PASS/FAIL | `[Procurement Notice, Sec 1.4]` | Mandatory. Must be from the OEM of the proposed load balancer solution. Ensure this is obtained before submission deadline. |
| Audited financial statements — last 5 years | PASS/FAIL | `[RFP, cl.5.1.2(I), p.13]` `[App 4(a), item 1(b)]` | **CONFLICT:** RFP says 2021-2025. App 7(a) says "2019, 2021, 2022, 2023, 2024". 2025 audited FS unlikely available in April 2026. See Risk #20. |
| Akuan Pendaftaran Kontraktor Bumiputera (if applicable) | PASS/FAIL | `[App 4(a), item 1(c)]` | Conditional. |
| Track record — similar projects | PASS/FAIL | `[RFP, cl.5.1.1(I), p.13]` vs `[App 7(a), 5.1.1(a)]` | **CONFLICT:** RFP asks 2 projects in 3 years. App 7(a) asks 3 projects in 5 years. App 7(a) also says "preference for network surveillance systems" — wrong tender. See Risk #18. |
| At least 2nd-highest OEM partner tier + valid certificate | PASS/FAIL | `[RFP, cl.1.3, p.3]` `[RFP, cl.5.1.1(II), p.13]` | Core qualification gate. |
| Direct partnership with proposed solution product provider | PASS/FAIL | `[App 7(a), 2.2.1(xxiv)]` | Mandatory. |
| **Cisco, Ruckus, Aruba and Huawei partner (min Dealer)** | PASS/FAIL | `[App 7(a), 5.1.1(b)]` | **CRITICAL COPY-PASTE ERROR.** This is a load balancer tender. These are Wi-Fi/switching OEMs. See Risk #17. |
| Official sales team based in Malaysia | PASS/FAIL | `[RFP, cl.3.2.4, p.8]` | Mandatory local commercial presence. |
| Local presence in Malaysia (support) | PASS/FAIL | `[RFP, cl.6.2.2, p.15]` | Mandatory local support presence. |
| Datasheet for proposed model | PASS/FAIL | `[RFP, cl.3.2.5, p.8]` | Mandatory. |
| Security vetting & background checks — all team + support staff | PASS/FAIL | `[RFP, cl.5.1.3(III), p.13]` | Must be completed before project commences. Operationally heavy. |
| Proposed project team members + CVs (Appendix 4(d)) | PASS/FAIL | `[RFP, cl.5.1.3(IV), p.13]` `[App 4(d)]` | Mandatory submission. |
| **Project Manager** — PMP/equivalent, min 3 years, dedicated full-time | PASS/FAIL on minimums; likely SCORED beyond | `[RFP, cl.5.1.4(III), p.14]` `[App 4(d)]` | BNM may interview. |
| **Technical Lead** — min 5 years, 2nd-highest ADC cert (e.g. F5 301, A10 Professional) | PASS/FAIL on minimums; likely SCORED beyond | `[RFP, cl.5.1.4(IV), p.14]` `[App 4(d)]` | Full-time. |
| **Network Engineer** — min 2 years, entry-level ADC cert (e.g. F5 201) | PASS/FAIL on minimums; likely SCORED beyond | `[RFP, cl.5.1.4(V), p.14]` `[App 4(d)]` | Full-time. Note: App 4(d) says "F5 101" for engineer but RFP says "F5 201" — minor inconsistency. |
| No personnel replacement without BNM written approval | PASS/FAIL (execution) | `[RFP, cl.5.1.3(VII), p.14]` | 1-month notice required. Replacement must be equal or better. |
| Annual audited FS submission during contract + early discontinuity notice | PASS/FAIL (ongoing) | `[RFP, cl.5.1.2(II), p.13]` | Ongoing compliance obligation. |
| Signed Statutory Declaration (litigation, anti-bribery, correctness) | PASS/FAIL | `[App B]` | Requires Commissioner for Oaths. False declaration = legal exposure. |
| Conflict of Interest Declaration | PASS/FAIL | `[App 2]` | Must disclose family relationships with BNM KMP/staff. |
| Acceptance of Supplier Code of Conduct (SCOC) | PASS/FAIL | `[App 1, acceptance page]` | Signed acknowledgement required. |
| PDPA Notice and Consent Form | PASS/FAIL | `[App 3]` | Signed consent required. |
| Complete Appendix 7(a) — Technical Compliance | PASS/FAIL | `[RFP, cl.1.2(III)(a), p.3]` | Mandatory form. |
| Complete Appendix 7(b) — List of Equipment | PASS/FAIL | `[RFP, cl.1.2(III)(b), p.3]` | Mandatory form — DCC (232 items), RC (232 items), MYMINT (82 items). |
| Complete Appendix 7(c) — Security Requirement | PASS/FAIL | `[RFP, cl.1.2(III)(c), p.3]` | 58 security controls. Brief justification mandatory for each response. |
| Complete Appendix 7(d) — Escalation Process | PASS/FAIL | `[RFP, cl.1.2(III)(d), p.3]` | Mandatory form — must include timebound, responsible persons, and method of contact. |

---

### SECTION 3 — DEADLINES & TIMELINE MAP

| Event | Date / Time | Stated or Implied | Citation |
|:---|:---|:---|:---|
| Supplier Onboarding (DOP Registration) | 31 March – 17 April 2026 | Stated | `[Procurement Notice, Sec 3]` |
| RFP Issued | 1 April 2026 | Stated | `[RFP, p.1]` `[Procurement Notice, Sec 3]` |
| Tender Briefing | 8 April 2026 | Stated | `[Procurement Notice, Sec 3]` |
| Closing Date | **17 April 2026, 05:00 PM** | Stated | `[RFP, p.1]` `[Procurement Notice, Sec 3]` |
| Bid Validity Expires | 17 October 2026 | Implied (6 months from close) | `[RFP, cl.9.4, p.20]` |
| Extended Bid Validity (if BNM requests) | 17 December 2026 | Implied (+2 months) | `[RFP, cl.9.4, p.20]` |
| Project Implementation | 4 months from Agreement sign-off | Stated | `[RFP, cl.9.2(a), p.20]` |
| Project Delivery Target | **End of December 2026** | Stated | `[RFP, cl.4.1.9(I), p.12]` |
| Warranty Start | After last post-implementation / system go-live / date of commissioning | Stated — **inconsistently** | `[RFP, cl.4.1.6(III), p.11]` `[RFP, cl.6.1.2, p.15]` `[App 7(a), 2.2.1(xix)]` `[App 7(a), 2.2.1(xxiii)]` |
| Warranty Duration | 1 year | Stated | `[RFP, cl.6.1.2, p.15]` `[RFP, cl.9.2(b), p.20]` |
| Maintenance Support | 5 years (3+2 basis) commencing upon project sign-off | Stated | `[RFP, cl.2.19, p.7]` `[RFP, cl.9.2(c), p.20]` |
| Additional 2 years of maintenance | Subject to Year 3 performance evaluation | Stated | `[RFP, cl.2.19, p.7]` |
| Handover to Operations Team | Within 1-year warranty period | Stated | `[RFP, cl.4.1.8(VIII), p.12]` |
| Payment trigger per Appendix 6 | 5 milestones: 10% PO, 40% HW delivery, 10% design, 30% implementation/UAT, 10% documentation/closure | Stated | `[App 6, Sec 3]` |
| Payment trigger per RFP | "End of Post Implementation with 1 Year Warranty, subject to all incidents closed" | Stated | `[RFP, cl.7.5.1, p.19]` |

**Timeline Flags:**
- To meet "end of December 2026" with 4-month implementation, contract must be signed by **~31 August 2026**. But bid validity runs to October 2026 (or December if extended). If BNM awards late, the December 2026 target becomes **physically impossible**. `[RFP, cl.4.1.9(I), p.12]` `[RFP, cl.9.2(a), p.20]` `[RFP, cl.9.4, p.20]`
- **Dependency chain with no relief mechanism:** Award -> site readiness -> CACOMM approvals -> HW delivery -> burn test -> migration/cutover -> UAT -> go-live -> warranty. BNM controls several dependencies but provides no clean schedule-relief language for BNM-caused delays. `[RFP, cl.4.1.5(II), p.11]` `[RFP, cl.4.1.9(II), p.12]`
- **Warranty start is stated 3 different ways:** "right after last post implementation", "system go-live", and "date of commissioning". These are not the same event. `[RFP, cl.4.1.6(III)]` `[RFP, cl.6.1.2]` `[App 7(a), 2.2.1(xix)/(xxiii)]`

---

### SECTION 4 — EXCLUSIONS & PROTECTIVE CLAUSES

*It's the tender's weapons inventory against us. Before we rate risks (Section 5), we first need to lay out every mechanism the client has written in that lets them shift cost, walk away, penalise, or control us. MB Management can see at a glance how one-sided the tender architecture is. Without it, the Risk Register (Section 5) would feel like opinions. With it, every RED/AMBER rating traces back to a specific clause with a page reference. It turns "we think this is risky" into "here's the exact sentence that makes it risky." It's the evidence base. Section 4 shows the landmines, Section 5 tells you how big the explosion is.*

| Clause / Protection for BNM | Citation | Why It Matters |
|:---|:---|:---|
| **"Guilty until proven innocent" support model.** BNM requires each supplier to assume the problem originates within their area until conclusive evidence proves otherwise. Supplier assumes full ownership of all reported problems. | `[RFP, cl.6.5.3 & 6.5.5, p.16-17]` | This is a licence for BNM to use our engineers as free L1/L2 triage for their entire data centre stack. There is no demarcation boundary in the RFP. |
| **Zero-cost EoL mitigation.** If supplied HW/SW reaches EoL "earlier", supplier must provide replacement and maintenance at no additional cost. | `[App 7(a), 2.2.1(xxvii)]` | "Earlier" is undefined. No cap, no link to OEM's published roadmap at bid date. Completely open-ended cost exposure. |
| **Zero-cost performance/integration fix.** If supplied HW/SW does not perform or integrate "as expected", supplier provides mitigation at no additional cost. | `[App 7(a), 2.2.1(xxviii)]` | No carve-out for BNM-side dependencies (e.g., if their ISE or LogRhythm is misconfigured). One-sided risk. |
| **Locked-in pricing for future additional scope.** Supplier must lock price for additional HW/SW purchases beyond initial scope for 1 year. | `[App 7(a), 2.2.1(xxix)]` | Future scope on unknown quantities/mix, priced today. |
| **5-year support is one-way optionality.** Supplier must price it; BNM is not committed to buy it. | `[RFP, cl.1.4, p.3]` `[App 6, Sec C note]` | Supplier carries FX/inflation risk on optional years BNM may never purchase. |
| **Unlimited on-site/off-site support** during warranty with no additional charges. Including troubleshooting, live runs, system shutdown, maintenance, patches. | `[RFP, cl.6.2.3, p.15]` | "Unlimited" — no cap on number of visits, no cap on hours. |
| **Onsite post-monitoring duration determined by BNM.** | `[RFP, cl.2.10, p.7]` `[RFP, cl.4.1.6(I), p.11]` | Open-ended onsite staffing obligation. |
| **Personnel lock-in.** No change without written BNM approval. 1-month notice. Replacement must be equal or better. | `[RFP, cl.5.1.3(VII), p.14]` | Standard but strictly enforced. |
| **All costs included.** Travel, accommodation, site survey — all at supplier's expense. | `[RFP, cl.2.17, p.7]` | No excuse for logistics surcharges later. |
| **Annual payment structure for licences/support.** Payment for licence subscription, principal support, and faulty HW replacement is on annual basis. | `[RFP, cl.2.18, p.7]` | Contradicts the RFP cl.7.5.1 backloaded payment — see Risk #1. |
| **BNM can adjust timeline, site readiness, admin tasks, personnel movement controls.** Supplier must cooperate and concur. | `[RFP, cl.4.1.9(II), p.12]` | BNM controls dependencies but the language gives supplier no schedule-relief for BNM-caused delays. |
| **BNM direct access to Principal TAC.** Supplier loses some control over support gatekeeping. | `[RFP, cl.6.6.5, p.17]` | BNM can escalate directly to your OEM over your head. |
| **SCOC gives BNM rights to audit, demand corrective actions, substitute representatives, suspend/terminate.** SCOC may be revised by BNM at any time. | `[SCOC, cl.9.1-9.5]` | Broad unilateral governance rights. |
| **PDPA notice allows monitoring, CCTV, system logging, cross-border disclosure.** | `[App 3, paras. 3-7]` | Broad data processing perimeter for supplier personnel. Not unusual for a regulated client. |
| **Statutory Declaration requires truth warranty** on litigation, anti-bribery, correctness of all proposal info. | `[App B, paras. 1-3]` | Misstatement = legal exposure. Run internal checks before signing. |

---

### SECTION 5 — RISK REGISTER (THE MAIN EVENT)

#### Category A — Commercial & Financial Risks

| # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |
|:---|:---|:---|:---|:---|
| 1 | **Payment Term Contradiction.** Appendix 6 specifies a 5-milestone payment plan (10%-40%-10%-30%-10%). RFP cl.7.5.1 says service fee is paid "at the end of Post Implementation with One (1) Year Warranty subject to all incidents being closed". If RFP governs, we finance BNM for ~16 months before seeing full payment. | 🔴 RED | `[App 6, Sec 3, rows 1-5]` vs `[RFP, cl.7.5.1, p.19]` | **Must clarify in Q&A.** Confirm Appendix 6 milestones govern implementation payments, and cl.7.5.1 applies only to the warranty-period maintenance portion. |
| 2 | **Annual vs. Backloaded Payment Conflict.** RFP cl.2.18 says "payment structure for licence subscription, principal support and faulty hardware replacement will be on an annual basis". This contradicts cl.7.5.1 which backloads everything to end of warranty. | 🔴 RED | `[RFP, cl.2.18, p.7]` vs `[RFP, cl.7.5.1, p.19]` | These two RFP clauses contradict each other within the same document. Raise in Q&A. |
| 3 | **No Limitation of Liability (LoL) stated in the RFP or technical appendices.** The RFP and all technical/commercial appendices are silent on liability caps. The LoL will be governed by the Master Agreement (Appendix 5(a)) which is a standard BNM template — but the RFP itself imposes uncapped obligations (zero-cost EoL replacement, zero-cost integration fixes, unlimited support) without any stated ceiling. | 🔴 RED | `[Entire RFP — NOT ADDRESSED]` | Negotiate a LoL cap post-award (propose 100% of total contract value, excluding wilful misconduct and IP infringement). Ensure all "no additional cost" clauses in App 7(a) are bounded by the agreed LoL. |
| 4 | **Free Replacement for "Early" EoL.** Supplier must replace EoL HW/SW at no additional cost if it reaches EoL "earlier". No definition of "earlier", no cap, no reference to OEM's published roadmap at bid date. | 🔴 RED | `[App 7(a), 2.2.1(xxvii)]` | Tie this strictly to OEM-published EoL dates at time of bid. Any EoL announced after bid date should trigger mutually agreed commercial terms, not a free replacement. |
| 5 | **Free Fix for Performance/Integration Failures.** If HW/SW doesn't perform or integrate "as expected", supplier provides mitigation at no additional cost. No fault boundary, no carve-out for BNM-side dependencies. | 🔴 RED | `[App 7(a), 2.2.1(xxviii)]` | Insert dependency assumptions in bid. Clarify that integration depends on BNM providing working APIs, access, and correctly configured target systems. |
| 6 | **Locked-in Pricing for Unknown Future Scope.** Supplier must provide locked-in price for additional HW/SW beyond initial scope for 1 year. | 🟡 AMBER | `[App 7(a), 2.2.1(xxix)]` | Limit explicitly to identical SOR line items/models, subject to OEM price continuity and FX/tax changes. |
| 7 | **5-Year Support One-Way Optionality.** Supplier must price 5 years of post-warranty support now; BNM decides later whether to buy. | 🟡 AMBER | `[RFP, cl.1.4, p.3]` `[App 6, Sec C note]` | Price optional years with proper inflation/FX/OEM escalation assumptions. Consider caveating rates. |
| 8 | **Garbled Service Credit Formula.** Credit is "10% of the last project delivery payment milestone for Post Implementation with one (1) year warranty... capped at total monthly maintenance charges". Project payments and monthly maintenance charges are different budgets. Sample calculation references "6 Warranty" — garbled text. | 🟡 AMBER | `[RFP, cl.7.3.1, p.18-19]` | Ask for corrected formula. Do not let vague math survive into the contract. |

#### Category B — Delivery & Timeline Risks

| # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |
|:---|:---|:---|:---|:---|
| 9 | **Contract Duration Arithmetic is Broken.** RFP says total contract is "five (5) years". But phases are: 4 months (build) + 1 year (warranty) + 5 years (maintenance) = ~6.3 years. These do not add up. | 🔴 RED | `[RFP, cl.9.2(a)-(c), p.20]` | Force written clarification on actual commercial duration and what exactly is priced/bound within the stated 5 years. |
| 10 | **Timeline Collision.** 4-month implementation window + "end of December 2026" hard target + bid validity to Oct/Dec 2026. If BNM awards after August 2026, December 2026 target is impossible. | 🟡 AMBER | `[RFP, cl.4.1.9(I), p.12]` `[RFP, cl.9.2(a), p.20]` `[RFP, cl.9.4, p.20]` | State in bid that implementation timeline commences only upon PO issuance, site readiness, and access approvals. December 2026 is contingent on timely award. |
| 11 | **No Schedule Relief for BNM-Caused Delays.** BNM controls CACOMM approvals, site readiness, personnel movement, and determines onsite monitoring duration. No explicit relief mechanism if BNM dependencies slip. | 🟡 AMBER | `[RFP, cl.4.1.5(II), p.11]` `[RFP, cl.4.1.9(II), p.12]` `[RFP, cl.2.10, p.7]` | Add dependency assumptions and explicit schedule-relief language for BNM-caused delay in the bid and post-award agreement. |
| 12 | **Warranty Start Inconsistency.** Stated 3 different ways: "right after last post implementation", "system go-live", and "date of commissioning". These could be different dates. | 🟡 AMBER | `[RFP, cl.4.1.6(III), p.11]` `[RFP, cl.6.1.2, p.15]` `[App 7(a), 2.2.1(xix)/(xxiii)]` | Lock one trigger in the agreement: formal written commissioning/acceptance sign-off. |
| 13 | **Integration Scope is Broad and Under-Scoped.** NTP, PUAM/MasterSAM/SecureKi, Cisco ISE, NAC, SCAS, LogRhythm, SMTP, ServiceNow HAM, plus "other relevant systems". No interface matrix, no access prerequisites, no testing responsibilities defined. | 🟡 AMBER | `[RFP, cl.2.1(III)(g), p.6-7]` `[RFP, cl.3.1.1(V), p.8]` | Demand interface ownership matrix with access prerequisites and testing responsibilities before final price lock. List BNM obligations explicitly. |

#### Category C — SLA, Penalty & Support Risks

| # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |
|:---|:---|:---|:---|:---|
| 14 | **"Guilty Until Proven Innocent" Support Obligation.** Supplier assumes full problem ownership until conclusively proven otherwise. Must operate under assumption that issue is in their coverage area. | 🔴 RED | `[RFP, cl.6.5.3 & 6.5.5, p.16-17]` | Negotiate support demarcation post-award. Introduce joint initial triage; if fault is proven outside supplied equipment, further effort billed as T&M. |
| 15 | **Aggressive SLA Targets — 24x7x365.** Sev1: 15-min response, 4-hour resolution. Sev2: 30-min response, 8-hour resolution. Including public holidays. Plus unlimited onsite/offsite support. | 🟡 AMBER | `[RFP, cl.7.1.1, p.17]` `[RFP, cl.6.2.3, p.15]` | Ensure OEM back-to-back SLA truly supports these targets. Price staffing model realistically — this will burn resources. |
| 16 | **Penalty clause is actually bounded.** "Supplier's liability shall be limited to acts or omissions solely and directly attributable to the supplier. Any penalty payable under this section shall be the sole and exclusive remedy of BNM." | 🟢 GREEN | `[RFP, cl.7.4.1, p.19]` | This is actually a helpful clause — it limits penalty liability to directly attributable acts and makes penalties the exclusive remedy. Preserve this in the contract. |

#### Category D — Scope & Technical Risks

| # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |
|:---|:---|:---|:---|:---|
| 17 | **Copy-Paste Error: Wrong OEM Partner Requirement.** App 7(a) demands bidder be a "certified Cisco, Ruckus, Aruba and Huawei partner (minimum Dealer)". This is a load balancer tender — those are wireless/switching OEMs, not ADC vendors (F5, A10, Citrix). If enforced literally, every legitimate ADC bidder gets disqualified. | 🔴 RED | `[App 7(a), 5.1.1(b)]` vs `[RFP, cl.1.3, p.3]` `[RFP, cl.5.1.4(IV)-(V), p.14]` `[App 4(d)]` | **Raise immediately in Q&A.** Get written correction that ADC OEM partner certification is the requirement. |
| 18 | **Track Record Requirement Contradiction + Wrong Tender Scent.** RFP asks for 2 projects in 3 years. App 7(a) asks for 3 projects in 5 years with "preference for network surveillance systems". Network surveillance is not load balancing — another copy-paste from a different RFP. | 🟡 AMBER | `[RFP, cl.5.1.1(I), p.13]` vs `[App 7(a), 5.1.1(a)]` | Raise in Q&A which threshold governs. Supply 3 projects in 3 years to cover both safely. |
| 19 | **Technical Spec is OEM-Brand-Specific.** App 7(b) contains extremely detailed specs (577 lines across 3 sites). WAF section alone has 91 requirements. Specs reference features like "BADoS", scripting for proxy auto-config, specific persistence methods, and "Behavioral DoS Dashboard" that strongly map to F5 BIG-IP capabilities. | 🟡 AMBER | `[App 7(b), DCC Sections C-G]` | Run a brutal compliance matrix before bidding. If proposing a non-F5 solution, expect significant "Partial Comply" entries. Map every "MUST" requirement to exact feature/module. |
| 20 | **Financial Statement Year Mismatch.** RFP asks for "2021, 2022, 2023, 2024, 2025". App 7(a) asks for "2019, 2021, 2022, 2023, 2024". In April 2026, most firms will not have finalised 2025 audited accounts. | 🟡 AMBER | `[RFP, cl.5.1.2(I), p.13]` vs `[App 7(a), 5.1.2(a)]` | Raise in Q&A. Submit latest available audited set (likely 2020-2024) with a cover letter. |
| 21 | **SFP+ Transceiver: Port Count vs. Supply Quantity.** RFP and App 6 say 8 SFP+ per physical site. App 7(b) hardware spec requires "at least eight (8) 25G/10G SFP28/SFP+ **ports**" on the appliance. These are consistent — 8 ports = 8 transceivers. Not a conflict. | 🟢 GREEN | `[RFP, cl.3.2.6, p.9]` `[App 6, 1.1.1/1.2.1]` `[App 7(b), DCC-C.2]` | Quote against App 6 quantity (8 per site). Clarify in Q&A only if uncertain. |
| 22 | **MYMINT Spec is Significantly Lighter.** MYMINT only requires L4/L7 SLB — no GSLB, no DNS, no WAF, no multi-tenancy. Virtual appliance only (no physical hardware). | 🟢 GREEN | `[App 6, 1.3.1]` `[App 7(b), MYMINT sections]` | Ensure pricing reflects the reduced scope for MYMINT. Do not over-spec or over-price this site. |

#### Category E — Contractual & Legal Risks

| # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |
|:---|:---|:---|:---|:---|
| 23 | **Statutory Declaration template still references "2023".** The Appendix B form has "this...day of...2023" pre-printed, suggesting a recycled template. Ensure the date is updated to 2026 when executing before a Commissioner for Oaths. | 🟢 GREEN | `[App B, last paragraph]` | Administrative — update the year when signing. |
| 24 | **Conflict of Interest Declaration scope is broad.** Requires disclosure of shareholders, directors, and key management personnel relationships with BNM staff, KMP, and their "immediate family members or relatives" (defined broadly to include cousins, in-laws, etc.). | 🟢 GREEN | `[App 2]` | Run internal checks across all named directors/shareholders before signing. Incomplete disclosure = disqualification risk. |
| 25 | **PDPA consent gives BNM broad cross-border data transfer rights.** BNM may transfer supplier personnel data outside Malaysia, including to jurisdictions without equivalent data protection laws. | 🟢 GREEN | `[App 3, para. 7]` | Not unusual for a regulated central bank client. Brief your staff and align internal privacy notices. |
| 26 | **SCOC Revision Rights.** BNM reserves the right to revise or change SCOC requirements at any time. No contract guardrail attached to this right. | 🟢 GREEN | `[SCOC, cl.9.5]` | SCOC cl.9.4 states the contract terms prevail over SCOC in case of conflict. This provides some protection. Monitor for material SCOC changes during contract term. |
| 27 | **Personnel Lock + Vetting Burden.** Named staff require security vetting before commencement. Replacements need BNM approval + equal/better credentials + 1-month notice. | 🟢 GREEN | `[RFP, cl.5.1.3(III)/(VII), p.13-14]` | Use realistic named resources. Keep backup resources ready. Seek defined turnaround time for BNM approval of replacements in post-award agreement. |

---

**Risk Count Summary:**

| Severity | Count |
|:---|:---:|
| 🔴 RED — Showstopper | **8** |
| 🟡 AMBER — Significant | **11** |
| 🟢 GREEN — Minor | **8** |
| **TOTAL** | **27** |

**Breakdown by Category:**
- Category A (Commercial & Financial): 8 items (5 RED, 3 AMBER)
- Category B (Delivery & Timeline): 5 items (1 RED, 4 AMBER)
- Category C (SLA, Penalty & Support): 3 items (1 RED, 1 AMBER, 1 GREEN)
- Category D (Scope & Technical): 6 items (1 RED, 3 AMBER, 2 GREEN)
- Category E (Contractual & Legal): 5 items (0 RED, 0 AMBER, 5 GREEN)

---

### SECTION 6 — EXECUTIVE ACTION ITEMS

#### A. Top Items to Raise in Tender Q&A (Before 17 April 2026 Submission Deadline)

| Rank | Question to Raise | Back-Ref |
|---:|:---|:---|
| 1 | **Payment terms:** "Appendix 6 specifies a 5-milestone payment plan. RFP cl.7.5.1 states the service fee is paid at the end of Post Implementation with 1-Year Warranty. RFP cl.2.18 states licence/support payment is on an annual basis. These three provisions are mutually inconsistent. Please confirm which payment regime governs implementation, which governs warranty, and which governs maintenance." | Risk #1, #2 |
| 2 | **OEM certification:** "Appendix 7(a) cl.5.1.1(b) requires Cisco, Ruckus, Aruba and Huawei partner certification. This RFP is for Application Delivery Controllers / Load Balancers, and RFP cl.5.1.4(IV)-(V) references F5/A10/Citrix certifications. Please confirm this is an error and that ADC OEM partner certification is the correct requirement." | Risk #17 |
| 3 | **Contract duration:** "RFP cl.9.2 states total contract is 5 years, but the listed phases (4 months + 1 year warranty + 5 years maintenance) sum to approximately 6.3 years. Please clarify the actual commercial duration and what is included in the 5-year figure." | Risk #9 |
| 4 | **EoL replacement:** "Appendix 7(a) cl.2.2.1(xxvii) requires no-cost replacement if HW/SW reaches EoL 'earlier'. Please define 'earlier' — does this refer to the OEM-published EoL roadmap existing at the time of bid submission?" | Risk #4 |
| 5 | **Track record:** "RFP cl.5.1.1(I) requires 2 projects in 3 years. Appendix 7(a) cl.5.1.1(a) requires 3 projects in 5 years with 'preference for network surveillance systems'. Please confirm which threshold applies and whether the 'network surveillance' preference is relevant to this Load Balancer RFP." | Risk #18 |
| 6 | **Financial statements:** "RFP cl.5.1.2(I) requests financial statements for 2021-2025. Appendix 7(a) requests 2019, 2021-2024. As the tender closes April 2026, 2025 audited accounts are not yet finalised for most firms. Please confirm which years are acceptable." | Risk #20 |
| 7 | **Implementation timeline:** "To complete a 4-month implementation by end of December 2026, contract sign-off would need to occur by approximately 31 August 2026. Given bid validity extends to October 2026 (or December if extended), please confirm whether the December 2026 target is conditional on timely award by BNM." | Risk #10 |
| 8 | **Performance/integration fix obligation:** "Appendix 7(a) cl.2.2.1(xxviii) requires the supplier to provide a mitigation plan at no additional cost if supplied HW/SW does not perform or integrate 'as expected'. Please confirm that this obligation is limited to defects in the supplied equipment and does not extend to issues caused by BNM's existing infrastructure or third-party systems." | Risk #5 |
| 9 | **Warranty commencement:** "The RFP states warranty starts 'right after last post implementation' (cl.4.1.6(III)), 'system go-live' (cl.6.1.2), and 'date of commissioning' (App 7(a) cl.2.2.1(xxiii)). Please confirm the single trigger event." | Risk #12 |
| 10 | **Service credit formula:** "RFP cl.7.3.1 references '10% of the last project delivery payment milestone for Post Implementation with 6 Warranty' — the text appears garbled. Please provide a corrected service credit formula with clear base charge, calculation method, and cap." | Risk #8 |

#### B. Top Items to Negotiate in the Formal Agreement (Post-Award)

| Rank | Clause to Negotiate | Back-Ref |
|---:|:---|:---|
| 1 | **Limitation of Liability.** Insert a clean LoL cap — propose 100% of total contract value, excluding wilful misconduct and IP infringement. | Risk #3 |
| 2 | **Payment clause.** Mirror Appendix 6 milestone billing for implementation. Separate annual billing for licence/support. Kill the backloaded cl.7.5.1 interpretation. | Risk #1, #2 |
| 3 | **Support demarcation.** Soften the "guilty until proven innocent" clause. Introduce joint initial triage protocol. If fault is proven outside supplied equipment, further troubleshooting billed as T&M or capped at reasonable effort. | Risk #14 |
| 4 | **Schedule relief.** Insert explicit relief mechanism for BNM-caused delays: CACOMM approval delays, site readiness, access provision, third-party coordination, personnel movement controls. Implementation clock pauses during BNM-attributable delays. | Risk #10, #11 |
| 5 | **EoL and performance remediation.** Limit zero-cost remediation to supplier-caused non-compliance only. EoL replacement tied to OEM roadmap at bid date. Integration failures caused by BNM's third-party systems are not free-fix items. Define clear acceptance criteria. | Risk #4, #5 |
| 6 | **Warranty start.** Lock to formal written commissioning/acceptance sign-off — not "go-live" or "last post-implementation" (which are ambiguous). | Risk #12 |
| 7 | **Locked-in future pricing.** Narrow to identical SOR line items/models only, subject to OEM price continuity and FX/tax/regulatory changes. | Risk #6 |
| 8 | **Service credit formula.** Agree corrected formula with clear base charge, calculation methodology, and monthly cap. Kill the garbled wording. | Risk #8 |
| 9 | **Interface/dependency matrix.** Agree a documented matrix for all BNM tools and third-party systems, with responsibility split, access prerequisites, and testing ownership. | Risk #13 |
| 10 | **Personnel replacement mechanism.** Agree defined turnaround time for BNM's approval of staff substitution (e.g., 10 working days). Avoid indefinite approval limbo. | Risk #27 |

---

### TRIS BOTTOM LINE

This tender pack is **internally inconsistent, technically copy-pasted from other RFPs, and commercially one-sided**. The payment contradiction alone (Risk #1/#2) changes who finances the project. The OEM partner error (Risk #17) can technically disqualify every legitimate load balancer vendor. The RFP imposes multiple "no additional cost" obligations (EoL replacement, integration fixes, unlimited support) with no stated liability ceiling.

**The pack is biddable, but not signable as-is.** A hard clarification round via Q&A is mandatory before committing to a price. Post-award, at minimum 5 of the 8 RED items require contractual modification before signing.

The technical specifications in Appendix 7(b) are extremely detailed and strongly map to F5 BIG-IP capabilities. If bidding with an alternative OEM, expect a significant compliance mapping exercise.

**Immediate actions:**
1. Submit Q&A questions listed in Section 6A before the 17 April deadline.
2. Run a line-by-line compliance matrix against Appendix 7(b) for your proposed OEM.
3. Price the 5-year optional maintenance defensively — BNM may never buy it, but you're locked in if they do.
4. Do not sign the contract without addressing the 8 RED items in negotiation.
