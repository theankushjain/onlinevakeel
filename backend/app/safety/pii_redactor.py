import re
from typing import Dict, List, Tuple

class PIIRedactor:
    """
    DPDP-compliant PII Redaction Engine.
    Masks Indian personal identifiers before prompt ingestion by external or hosted LLMs.
    """

    # Phone first, and deliberately so. The Aadhaar pattern matches any 12
    # digits, so when it ran first "+919876543210" came out as
    # "+[AADHAAR_REDACTED]" - mislabelled, and with the + left stranded.
    # Accepts 9876543210, 98765 43210, 98765-43210, +91 98765 43210,
    # +919876543210. The digit lookarounds stop it biting into a longer run.
    PHONE_PATTERN = re.compile(r'(?<![\d])(?:\+?91[\-\s]?)?[6-9]\d{4}[\-\s]?\d{5}(?![\d])')
    AADHAAR_PATTERN = re.compile(r'(?<![\d+])\b[1-9]{1}[0-9]{3}[\s\-]?[0-9]{4}[\s\-]?[0-9]{4}\b')
    PAN_PATTERN = re.compile(r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b', re.IGNORECASE)
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b')

    # Self-declared names only. There is no NER here, so an address or a name
    # mentioned in passing still reaches the model - see the DPDP note in the
    # README. Bare "I am ..." is deliberately excluded: it matched "I am Delhi
    # based" far more often than a real name.
    # The trigger phrase is case-insensitive via a scoped (?i:...) group; the
    # name itself stays capital-anchored. A blanket re.IGNORECASE would make
    # [A-Z][a-z]+ match any lowercase word, so "myself very worried" masked
    # "very worried" as a name.
    NAME_PATTERN = re.compile(
        r'\b(?i:my name is|myself|mera naam|naam hai)\s+'
        r'((?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+){0,2})',
        re.UNICODE,
    )

    # "I am ..." and party labels, which bare capitalisation alone cannot
    # separate from "I am Delhi based". These fire only when the captured
    # words survive the place-and-word stoplist in _looks_like_name.
    WEAK_NAME_PATTERN = re.compile(
        r'\b(?i:i am|this is|i, |mr\.?|mrs\.?|ms\.?|shri|smt\.?|owner|landlord|tenant|'
        r'builder|employer|accused|complainant|opponent|borrower|lender)\s+'
        r'((?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+){0,2})',
        re.UNICODE,
    )

    # Street-level identifiers. The city name is deliberately NOT masked: the
    # district-court mapping downstream needs it, and a city is not by itself
    # identifying. "Sector 21 Noida" masks to "[ADDRESS_REDACTED] Noida".
    ADDRESS_PATTERN = re.compile(
        r'\b(?i:sector|plot|house no\.?|h\.?no\.?|flat|block|street|road|gali|lane|'
        r'phase|village|tower|wing|floor|apartment|colony)\s*'
        r'(?:no\.?\s*)?[-#]?\s*\d+[A-Za-z]?(?:\s*[/-]\s*\d+[A-Za-z]?)?',
        re.UNICODE,
    )

    # Words that pass [A-Z][a-z]+ but are not personal names. Cities and
    # states dominate the false positives, so the district catalogue is
    # folded in at first use rather than duplicated here.
    _NOT_NAMES = {
        "delhi", "mumbai", "noida", "pune", "jaipur", "chennai", "kolkata",
        "bangalore", "bengaluru", "hyderabad", "gurgaon", "gurugram", "lucknow",
        "ahmedabad", "surat", "indore", "bhopal", "patna", "nagpur", "thane",
        "sector", "india", "indian", "rupees", "lakh", "crore",
        "based", "from", "writing", "worried", "scared", "very", "really",
        "trying", "looking", "staying", "living", "working", "going",
        "sorry", "please", "actually", "also", "still", "being",
        "there", "here", "today", "yesterday", "tomorrow",
    }
    _place_names: set = set()

    @classmethod
    def _looks_like_name(cls, candidate: str) -> bool:
        """Reject captures that are places or ordinary words. Without this,
        "I am Delhi based" masked "Delhi" as a person."""
        if not cls._place_names:
            try:
                from app.data.indian_districts import INDIAN_DISTRICTS_CATALOG
                places = set()
                for item in INDIAN_DISTRICTS_CATALOG:
                    places.add(str(item.get("district", "")).strip().lower())
                    places.add(str(item.get("state", "")).strip().lower())
                cls._place_names = {p for p in places if p}
            except Exception:
                cls._place_names = {"__unavailable__"}
        tokens = [t.lower() for t in candidate.split()]
        if not tokens:
            return False
        blocked = cls._NOT_NAMES | cls._place_names
        # Any blocked token disqualifies the whole capture: "Ramesh Delhi" is
        # far more likely a name followed by a city than a two-word name.
        return not any(t in blocked for t in tokens)

    # Intentionally not applied. A 9-18 digit sweep also eats cheque numbers,
    # case numbers and rupee amounts written without separators, which the
    # drafting agent needs verbatim to produce a usable notice.
    BANK_ACC_PATTERN = re.compile(r'\b\d{9,18}\b')

    _ORDER = (
        ("phone", PHONE_PATTERN, "[PHONE_REDACTED]"),
        ("aadhaar", AADHAAR_PATTERN, "[AADHAAR_REDACTED]"),
        ("pan", PAN_PATTERN, "[PAN_REDACTED]"),
        ("email", EMAIL_PATTERN, "[EMAIL_REDACTED]"),
    )

    @classmethod
    def redact(cls, text: str) -> Tuple[str, Dict[str, list]]:
        """
        Redacts sensitive tokens and returns the cleaned text along with the
        raw values found. The raw values are for in-process use only: put
        summarise() in anything that is stored, traced or returned to a client.
        """
        redactions: Dict[str, list] = {"aadhaar": [], "pan": [], "phone": [], "email": [],
                                       "name": [], "address": []}
        if not text:
            return text or "", redactions

        cleaned = text
        for key, pattern, token in cls._ORDER:
            found = [m.group() for m in pattern.finditer(cleaned)]
            if found:
                redactions[key].extend(found)
                cleaned = pattern.sub(token, cleaned)

        # Names are replaced by group, so the introducing phrase survives:
        # "my name is Ramesh Gupta" -> "my name is [NAME_REDACTED]".
        def _mask_name(match):
            redactions["name"].append(match.group(1))
            return match.group(0).replace(match.group(1), "[NAME_REDACTED]")

        cleaned = cls.NAME_PATTERN.sub(_mask_name, cleaned)

        def _mask_weak_name(match):
            candidate = match.group(1)
            if not cls._looks_like_name(candidate):
                return match.group(0)
            redactions["name"].append(candidate)
            return match.group(0).replace(candidate, "[NAME_REDACTED]")

        cleaned = cls.WEAK_NAME_PATTERN.sub(_mask_weak_name, cleaned)

        def _mask_address(match):
            redactions["address"].append(match.group(0))
            return "[ADDRESS_REDACTED]"

        cleaned = cls.ADDRESS_PATTERN.sub(_mask_address, cleaned)
        return cleaned, redactions

    @classmethod
    def redact_history(cls, history) -> List[dict]:
        """
        Masks every earlier turn too.

        redact() used to be called on the current message only, so an
        identifier given in turn 1 travelled to the model unmasked on every
        later turn - which defeats the point of masking it in turn 1.
        """
        if not history:
            return []
        safe = []
        for turn in history:
            if not isinstance(turn, dict):
                continue
            item = dict(turn)
            for field in ("text", "content", "message"):
                if isinstance(item.get(field), str):
                    item[field], _ = cls.redact(item[field])
            safe.append(item)
        return safe

    @classmethod
    def summarise(cls, redactions: Dict[str, list]) -> Dict[str, list]:
        """
        The same shape, with the mask token in place of the raw value, for
        anything that leaves the process. GET /api/traces was serving the raw
        phone number and email back out under 'pii_items_masked'.
        """
        tokens = {
            "phone": "[PHONE_REDACTED]",
            "aadhaar": "[AADHAAR_REDACTED]",
            "pan": "[PAN_REDACTED]",
            "email": "[EMAIL_REDACTED]",
            "name": "[NAME_REDACTED]",
        }
        return {k: [tokens.get(k, "[REDACTED]")] * len(v) for k, v in redactions.items()}

    @classmethod
    def count(cls, redactions: Dict[str, list]) -> int:
        """Number of identifiers actually masked.

        The trace used to report len(redactions), which is the number of
        categories in the dict, so every consultation claimed 'Masked 4'.
        """
        return sum(len(v) for v in redactions.values())

    @classmethod
    def is_pii_present(cls, text: str) -> bool:
        _, redactions = cls.redact(text)
        return any(len(v) > 0 for v in redactions.values())
