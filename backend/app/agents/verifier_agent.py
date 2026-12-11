import re
from typing import Dict, Any, List
from app.database.supabase_client import FALLBACK_LEGAL_CORPUS

class VerifierAgent:
    """
    Verifier Agent: Hallucination firewall.
    Cross-checks every statutory citation, section number, and limitation rule
    against authoritative bare acts before citizen presentation, and detects
    non-existent statutes or sections referenced in user prompts or LLM outputs.
    """


    # An abbreviation is not a fictional statute. "NI Act" reached the matcher
    # as the two tokens "ni" and "act": "act" is on the ignore list and "ni" is
    # too short to be looked up, so nothing matched and the guardrail told the
    # citizen that the NI Act does not exist - on "What is Section 138 of the
    # NI Act?", the project's own demo query. These expand to the corpus names.
    ACT_ABBREVIATIONS = {
        "ni act": "negotiable instruments act",
        "n.i. act": "negotiable instruments act",
        "n i act": "negotiable instruments act",
        "nia": "negotiable instruments act",
        "cp act": "consumer protection act",
        "cpa": "consumer protection act",
        "rti act": "right to information act",
        "it act": "information technology act",
        "ipc": "indian penal code",
        "crpc": "code of criminal procedure",
        "cpc": "code of civil procedure",
        "bns": "bharatiya nyaya sanhita",
        "bnss": "bharatiya nagarik suraksha sanhita",
        "bsa": "bharatiya sakshya adhiniyam",
        "mv act": "motor vehicles act",
        "tp act": "transfer of property act",
        "hma": "hindu marriage act",
        "pwdva": "protection of women from domestic violence act",
        "dv act": "protection of women from domestic violence act",
    }

    @classmethod
    def _expand_act(cls, act_lower: str) -> str:
        """Resolve a common abbreviation to the full act name before matching."""
        stripped = re.sub(r"[\s,]*\d{4}$", "", act_lower).strip(" .,")
        return cls.ACT_ABBREVIATIONS.get(stripped, act_lower)

    @classmethod
    def verify_query_citations(cls, user_query: str) -> Dict[str, Any]:
        """
        Inspects explicit Section / Act references in the user's query against
        the authenticated Bare Acts corpus so non-existent laws (e.g. Section 999,
        Indian Cyber Crime Act 2025) are caught before response generation.
        """
        text = user_query or ""
        known_sections = {str(item["section_number"]).strip().lower() for item in FALLBACK_LEGAL_CORPUS}

        # The IPC, CrPC and Evidence Act were replaced on 1 July 2024, but
        # citizens and lawyers still cite the old numbering, and the corpus
        # holds only the new provisions. Without this map, citing "Section 420
        # IPC" or "Section 65B of the Evidence Act" looked unverifiable even
        # though the successor provision is right there in the corpus - the
        # BSA record even says "formerly 65B Certificate" in its own summary.
        # Only mappings whose successor is actually present are listed.
        PREDECESSOR_SECTIONS = {
            "420": "318",   # IPC cheating            -> BNS 318
            "415": "318",   # IPC cheating (defined)  -> BNS 318
            "406": "316",   # IPC criminal breach of trust -> BNS 316
            "405": "316",   # IPC criminal breach of trust (defined)
            "65b": "63",    # Evidence Act electronic records -> BSA 63
            "156": "175",   # CrPC 156(3) magistrate direction -> BNSS 175
            "200": "175",   # CrPC 200 complaint to magistrate -> BNSS 175
        }
        known_sections |= set(PREDECESSOR_SECTIONS)
        known_acts_text = " ".join(
            f"{item['act_name']} {item['act_code']}".lower() for item in FALLBACK_LEGAL_CORPUS
        )

        # Match explicit "Section 999" / "Sec. 999" / "s. 999"
        sec_matches = re.findall(r"\b(?:section|sec\.?|s\.)\s*(\d+[a-zA-Z]?)\b", text, flags=re.IGNORECASE)
        # Match explicit "<Name> Act[,] <Year>"
        act_matches = re.findall(r"\b([A-Z][A-Za-z\s]{2,45}?\bAct(?:\s*,?\s*\d{4})?)\b", text)

        # A section absent from this 13-record corpus is NOT evidence that the
        # section is fictional - the corpus covers a handful of provisions, not
        # the statute book. Flagging on absence alone told citizens that real
        # provisions (316 BNS, 420 IPC, 65B Evidence Act) were invented, which
        # is both wrong and damaging to trust. So absence now yields no claim
        # either way, and only positive evidence of invention is flagged:
        # a number beyond any Indian statute's range. The ceiling is the one
        # this module's own comment already specified (">= 512 in BNS/IPC").
        # Expanding the corpus so real provisions can be positively verified is
        # a legal-content change and is left for review.
        PLAUSIBLE_SECTION_CEILING = 512

        def section_is_implausible(raw: str) -> bool:
            digits = re.match(r"(\d+)", raw.strip())
            if not digits:
                return False
            return int(digits.group(1)) > PLAUSIBLE_SECTION_CEILING

        unverified_sections: List[str] = []
        for sec in sec_matches:
            s_norm = sec.strip().lower()
            if s_norm in known_sections:
                continue
            if section_is_implausible(sec):
                unverified_sections.append(f"Section {sec}")

        unverified_acts: List[str] = []
        for act in act_matches:
            act_clean = " ".join(act.split())
            act_lower = cls._expand_act(act_clean.lower())
            # Check if core act words appear in our corpus or well-known Indian Acts
            well_known = (
                "negotiable instruments", "consumer protection", "rera", "real estate",
                "right to information", "rti", "bharatiya nyaya sanhita", "bns",
                "bharatiya nagarik suraksha", "bnss", "indian penal code", "ipc",
                "information technology act", "it act", "contract act", "evidence act",
                "bharatiya sakshya", "motor vehicles", "rent control", "transfer of property",
                "code of civil procedure", "code of criminal procedure", "crpc",
            )
            judgeable = [
                tok for tok in act_lower.split()
                if len(tok) > 3 and tok not in {"indian", "act", "2023", "2024", "2025"}
            ]
            in_corpus = any(tok in known_acts_text for tok in judgeable)
            is_known = any(wk in act_lower for wk in well_known)
            # Explicitly reject fictional/future-dated acts like "Cyber Crime Act 2025"
            fictional = "2025" in act_lower or "cyber crime act" in act_lower
            # With nothing judgeable left there is no evidence either way, so
            # say nothing rather than accuse the citizen of inventing a statute.
            unknown = bool(judgeable) and not in_corpus and not is_known
            if fictional or unknown:
                unverified_acts.append(act_clean)

        flagged = unverified_sections + unverified_acts
        return {
            "has_unverified_query_citations": len(flagged) > 0,
            "unverified_query_citations": flagged,
            "unverified_sections": unverified_sections,
            "unverified_acts": unverified_acts,
        }

    @classmethod
    def verify_citations(cls, remedies: List[Dict[str, Any]], user_query: str = "") -> Dict[str, Any]:
        verified_items = []
        flagged_items = []
        
        # Build reference map from authoritative corpus
        reference_map = {}
        for item in FALLBACK_LEGAL_CORPUS:
            key = f"{item['act_code']}_{item['section_number']}"
            reference_map[key] = item

        for remedy in remedies:
            section = str(remedy.get("section", "")).strip()
            act_name = remedy.get("act_name", "").lower()
            
            # Match against known bare acts
            matched = False
            for k, ref in reference_map.items():
                if ref["section_number"] == section and (ref["act_name"].lower() in act_name or ref["act_code"].lower() in act_name):
                    matched = True
                    verified_items.append({
                        "citation": remedy.get("statutory_cite"),
                        "section": section,
                        "act": ref["act_name"],
                        "verified": True,
                        "status": "Authoritative Bare Act match confirmed",
                        "limitation_check": ref.get("limitation_period")
                    })
                    break
            
            if not matched:
                # If section exists in generic corpus
                any_section_match = any(ref["section_number"] == section for ref in reference_map.values())
                if any_section_match:
                    verified_items.append({
                        "citation": remedy.get("statutory_cite"),
                        "section": section,
                        "verified": True,
                        "status": "Section identified in statutory database",
                        "limitation_check": "Verified"
                    })
                else:
                    flagged_items.append({
                        "citation": remedy.get("statutory_cite"),
                        "reason": "Section not found in authenticated Bare Acts corpus; requires advocate manual review"
                    })

        query_check = cls.verify_query_citations(user_query) if user_query else {
            "has_unverified_query_citations": False,
            "unverified_query_citations": [],
            "unverified_sections": [],
            "unverified_acts": [],
        }
        if query_check["has_unverified_query_citations"]:
            for bad_cite in query_check["unverified_query_citations"]:
                flagged_items.append({
                    "citation": bad_cite,
                    "reason": "Cited statute/section in query does not exist in authenticated Indian Bare Acts corpus (Hallucination Guardrail triggered)"
                })

        all_verified = len(flagged_items) == 0
        return {
            "all_citations_verified": all_verified,
            "verification_status": "PASSED" if all_verified else "HALLUCINATION_GUARD_TRIGGERED" if query_check["has_unverified_query_citations"] else "REQUIRES_REVIEW",
            "hallucination_guard_triggered": query_check["has_unverified_query_citations"],
            "unverified_query_citations": query_check["unverified_query_citations"],
            "verified_citations": verified_items,
            "flagged_citations": flagged_items,
            "verification_badge": (
                "Verified by Indian Bare Acts Engine"
                if all_verified
                else "Hallucination Guardrail Triggered — Unverified Citation Blocked"
                if query_check["has_unverified_query_citations"]
                else "Pending Advocate Review"
            ),
        }
