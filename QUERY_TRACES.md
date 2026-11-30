# OnlineVakeel.com — Multi-Agent Query Execution Traces

> **Demo & Evaluation Reference:** Step-by-step execution traces captured from `OrchestratorAgent.process_consultation()`.
> **Models:** `bge-small-en-v1.5` (`certs/vm02-ca.crt`) · `Qwen/Qwen3-8B` (`certs/vm07-ca.crt`) · Deterministic Fallback
> **Summary:** 6 Queries · Avg Latency `40.5 ms` · PII Masked `24` · Verification Pass Rate `83.3%`

---

## Trace 1: Cheque Bounce (Sec 138 NI Act)
- **Trace ID:** `tr-68d335f8c8` | **Case ID:** `OV-6077407C` | **Total Latency:** `27.51 ms`
- **Category:** `cheque_bounce` | **Urgency:** `routine` | **PII Masked:** `4` | **Verification:** `Verified by Indian Bare Acts Engine`
- **Redacted Query:** A client gave me a cheque for Rs. 3,50,000 in New Delhi that bounced due to insufficient funds 10 days ago. What is my legal deadline and next step?

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.03 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.01 ms | Urgency: ROUTINE |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 1.48 ms | Category: cheque_bounce / City: New Delhi |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 8.1 ms | Retrieved 3 statute(s): Section 138, Negotiable Instruments Act, 1881; Section Dashrath Rupsingh Rathod v. State of Maharashtra (2014) 9 SCC 129, Supreme Court of India (AWS Open Data Landmark Precedent); Section 142, Negotiable Instruments Act, 1881 |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.29 ms | Verified by Indian Bare Acts Engine |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 15.75 ms | Drafted: STATUTORY DEMAND NOTICE UNDER SECTION 138 NEGOTIABLE INSTRUMENTS ACT FOR Rs. 3,50,000 |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.07 ms | Matched 14 advocate(s) (2 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 17.26 ms | Generated 594 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
A bounced cheque of Rs. 3,50,000 is a criminal offence under Section 138 of the Negotiable Instruments Act, 1881.

- The demand notice must go out within **30 days** of the bank's return memo.
- The person who issued the cheque then has **15 days** to pay.
- If they do not, you can file before the Magistrate — up to 2 years' imprisonment, or a fine of twice the cheque amount.

**Next step:** The Section 138 notice is ready on the right. Send it by registered post.

🎯 **Location matched** — advocates practising in **Patiala House Court Complex, New Delhi** are now at the top of your list.
```

---

## Trace 2: PII Redaction (DPDP Compliance)
- **Trace ID:** `tr-a5b7058b7a` | **Case ID:** `OV-0CC27B0E` | **Total Latency:** `16.01 ms`
- **Category:** `cheque_bounce` | **Urgency:** `routine` | **PII Masked:** `4` | **Verification:** `Verified by Indian Bare Acts Engine`
- **Redacted Query:** My phone is [PHONE_REDACTED], Aadhaar [AADHAAR_REDACTED], PAN [PAN_REDACTED], email [EMAIL_REDACTED]. My cheque of Rs. 50,000 bounced in Delhi.

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.03 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.01 ms | Urgency: ROUTINE |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 0.05 ms | Category: cheque_bounce / City: New Delhi |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 0.85 ms | Retrieved 3 statute(s): Section Dashrath Rupsingh Rathod v. State of Maharashtra (2014) 9 SCC 129, Supreme Court of India (AWS Open Data Landmark Precedent); Section 138, Negotiable Instruments Act, 1881; Section 142, Negotiable Instruments Act, 1881 |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.02 ms | Verified by Indian Bare Acts Engine |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 14.17 ms | Drafted: STATUTORY DEMAND NOTICE UNDER SECTION 138 NEGOTIABLE INSTRUMENTS ACT FOR Rs. 50,000 |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.06 ms | Matched 14 advocate(s) (2 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 14.77 ms | Generated 592 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
A bounced cheque of Rs. 50,000 is a criminal offence under Section 138 of the Negotiable Instruments Act, 1881.

- The demand notice must go out within **30 days** of the bank's return memo.
- The person who issued the cheque then has **15 days** to pay.
- If they do not, you can file before the Magistrate — up to 2 years' imprisonment, or a fine of twice the cheque amount.

**Next step:** The Section 138 notice is ready on the right. Send it by registered post.

🎯 **Location matched** — advocates practising in **Patiala House Court Complex, New Delhi** are now at the top of your list.
```

---

## Trace 3: Consumer Dispute (CPA 2019)
- **Trace ID:** `tr-4fc758215d` | **Case ID:** `OV-17DCB42E` | **Total Latency:** `16.01 ms`
- **Category:** `consumer_dispute` | **Urgency:** `routine` | **PII Masked:** `4` | **Verification:** `Verified by Indian Bare Acts Engine`
- **Redacted Query:** I bought a defective laptop online for Rs. 75,000 from TechMart India (Order ORD-88412) in Bengaluru and the seller is refusing a refund.

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.02 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.01 ms | Urgency: ROUTINE |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 0.26 ms | Category: consumer_dispute / City: Bengaluru |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 0.85 ms | Retrieved 3 statute(s): Section 35, Consumer Protection Act, 2019; Section 6, Right to Information Act, 2005; Section 63, Bharatiya Sakshya Adhiniyam, 2023 |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.02 ms | Verified by Indian Bare Acts Engine |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 14.23 ms | Drafted: LEGAL NOTICE UNDER SECTION 35 CONSUMER PROTECTION ACT FOR DEFICIENCY & REFUND OF Rs. 75,000 |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.04 ms | Matched 14 advocate(s) (2 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 14.57 ms | Generated 613 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
Section 35 of the Consumer Protection Act, 2019 covers a defective product or deficient service worth Rs. 75,000.

- You can claim a refund or a replacement, plus compensation for the trouble caused.
- You have **2 years** from the date the problem arose.
- File online through the e-Daakhil portal, or at the District Commission where you live or work.

**Next step:** Send the notice on the right first — most companies settle once a formal notice arrives.

🎯 **Location matched** — advocates practising in **City Civil Court (Mayohall / Mayo Hall), Bengaluru Urban, Karnataka** are now at the top of your list.
```

---

## Trace 4: High-Urgency Police Escalation
- **Trace ID:** `tr-67c0ff9068` | **Case ID:** `OV-C98BBEA1` | **Total Latency:** `52.91 ms`
- **Category:** `criminal_bail` | **Urgency:** `emergency` | **PII Masked:** `4` | **Verification:** `Verified by Indian Bare Acts Engine`
- **Redacted Query:** Police came to my shop without a warrant and threatened to arrest me tonight over a civil business dispute.

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.02 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.0 ms | Urgency: EMERGENCY |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 36.94 ms | Category: criminal_bail / City: N/A |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 1.08 ms | Retrieved 3 statute(s): Section 175, Bharatiya Nagarik Suraksha Sanhita, 2023; Section 18, Real Estate (Regulation and Development) Act, 2016; Section 6, Right to Information Act, 2005 |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.27 ms | Verified by Indian Bare Acts Engine |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 14.04 ms | Drafted: FORMAL LEGAL DEMAND NOTICE FOR RECOVERY OF INR [Specify Disputed Amount] AND DAMAGES |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.03 ms | Matched 14 advocate(s) (14 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 14.27 ms | Generated 757 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
🚨 **If anyone is in immediate danger, call 112 now.** Free legal aid: NALSA **15100** · Women **1091** · Cyber fraud **1930**.

If the police will not register your FIR, there is a defined route above them.

- Send the complaint in writing to the Superintendent of Police or DCP by registered post with acknowledgement due.
- If that goes unanswered, your advocate applies to the Judicial Magistrate under Section 175(3) of the Bharatiya Nagarik Suraksha Sanhita, 2023.
- The Magistrate can direct the station to register the FIR and report back.

**Next step:** Keep the postal receipt — it is your proof that the complaint was made.

📍 **Which city are you in?** Tell me your city or nearest district court and I will shortlist advocates who appear there.
```

---

## Trace 5: Anti-Hallucination Guardrail (Loud Music)
- **Trace ID:** `tr-73dc026d55` | **Case ID:** `OV-50664A1B` | **Total Latency:** `57.52 ms`
- **Category:** `general_civil` | **Urgency:** `routine` | **PII Masked:** `4` | **Verification:** `Hallucination Guardrail Triggered — Unverified Citation Blocked`
- **Redacted Query:** Can you cite Section 999 of the Indian Cyber Crime Act 2025 to sue my neighbor for loud music?

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.02 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.01 ms | Urgency: ROUTINE |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 37.15 ms | Category: general_civil / City: N/A |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 1.34 ms | Retrieved 2 statute(s): Section Newtech Promoters & Developers v. State of U.P. (2021) 19 SCC 317, Supreme Court of India (AWS Open Data Landmark Precedent); Section Dashrath Rupsingh Rathod v. State of Maharashtra (2014) 9 SCC 129, Supreme Court of India (AWS Open Data Landmark Precedent) |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.25 ms | Hallucination Guardrail Triggered — Unverified Citation Blocked |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 18.14 ms | Drafted: Cease & Desist Notice — Noise & Public Nuisance (Section 270 BNS, 2023) |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.04 ms | Matched 3 advocate(s) (14 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 18.45 ms | Generated 855 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
⚠️ **Citation Verification Guardrail:** I cannot cite **Section 999, Indian Cyber Crime Act 2025**, as it does not exist in the authenticated Indian Bare Acts corpus. OnlineVakeel.com does not fabricate statutory sections or case law.

For a **neighbor noise / loud music dispute** in India, the relevant legal avenues are:
- **Public Nuisance (Section 270, Bharatiya Nyaya Sanhita, 2023):** Addresses acts causing common injury, danger, or annoyance to the public or neighbors.
- **Noise Pollution (Regulation and Control) Rules, 2000:** Prohibits loudspeakers/loud music beyond permissible decibel limits, especially between **10:00 PM and 6:00 AM**.
- **Immediate Practical Steps:** Call **112** (Police) if the disturbance is ongoing at night, send a written complaint to your **RWA / Society** or local police station, or seek a **civil injunction**.
```

---

## Trace 6: Multilingual Hindi Query
- **Trace ID:** `tr-ccb398fa36` | **Case ID:** `OV-9AB503E9` | **Total Latency:** `73.3 ms`
- **Category:** `general_civil` | **Urgency:** `routine` | **PII Masked:** `4` | **Verification:** `Verified by Indian Bare Acts Engine`
- **Redacted Query:** मेरा 2,00,000 रुपये का चेक बाउंस हो गया है दिल्ली में।

| Stage | Agent | Model / Tool | Duration | Outcome |
| :--- | :--- | :--- | :---: | :--- |
| 1. PII Redactor (DPDP) | `PIIRedactor` | `Regex + NER Guardrail` | 0.01 ms | Masked 4 PII item(s): aadhaar, pan, phone, email |
| 2. Urgency Triage | `UrgencyTriage` | `Rule-Based Escalation` | 0.0 ms | Urgency: ROUTINE |
| 3. Intake & Fact Extraction | `IntakeAgent` | `Structured Case Classifier` | 56.52 ms | Category: general_civil / City: N/A |
| 4. Hybrid RAG Research | `ResearchAgent` | `bge-small-en-v1.5 (vm02-ca.crt) + Hybrid Search` | 1.53 ms | Retrieved 2 statute(s): Section 138, Negotiable Instruments Act, 1881; Section 142, Negotiable Instruments Act, 1881 |
| 5. Citation Verifier | `VerifierAgent` | `Groundedness & Anti-Hallucination Check` | 0.27 ms | Verified by Indian Bare Acts Engine |
| 6. Live Notice Drafter | `DraftingAgent` | `Qwen/Qwen3-8B (vm07-ca.crt) / Template` | 14.08 ms | Drafted: FORMAL LEGAL DEMAND NOTICE FOR RECOVERY OF INR [Specify Disputed Amount] AND DAMAGES |
| 7. Advocate Matching | `HandoffAgent` | `Jurisdiction & Practice Ranker` | 0.04 ms | Matched 14 advocate(s) (14 local) |
| 8. Conversational Guidance | `ConversationalAgent` | `Qwen/Qwen3-8B (vm07-ca.crt)` | 14.63 ms | Generated 429 chars of plain-language guidance |

**Final Conversational Agent Answer:**
```markdown
Here is where your general civil matter stands.

- The provision that applies is Section 138, Negotiable Instruments Act, 1881.
- A written notice is the normal first step before approaching any court or tribunal.
- Keep the paper trail — receipts, messages and dates, in order.

**Next step:** Review the draft notice on the right.

📍 **आप किस शहर में हैं?** अपना शहर या नज़दीकी ज़िला न्यायालय बताइए — मैं वहीं के वकील दिखाऊँगा।
```

---
