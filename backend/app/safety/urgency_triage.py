import re
from typing import Dict, Any

class UrgencyTriage:
    """
    Evaluates citizen queries for emergency legal scenarios and routes to
    national statutory helplines (NALSA, DLSA, Police 112, Women Helpline 1091, Cyber 1930).
    """

    # Matching is boundary-anchored (see _patterns below), so an entry fires only
    # on a whole word: "rape" no longer matches inside "grapes", nor "raid"
    # inside "afraid". The suffix group still lets "arrest" catch "arrested" and
    # "jaan se mar" catch "jaan se marne", so entries stay in their base form.
    EMERGENCY_KEYWORDS = [
        "arrest", "police custody", "police beating", "illegal detention", "threat to life",
        "suicide", "physical abuse", "domestic violence", "marpeet", "hathapai", "gun",
        "kidnap", "extortion", "dowry harassment", "fir filed", "chhaapa", "raid",
        # life-threat phrasings
        "threaten to kill", "threatened to kill", "threatening to kill", "kill me",
        "kill us", "jaan se mar", "jaan se khatra", "attempt to murder", "murder me",
        # violence and abuse
        "beat me", "beating me", "beaten me", "assault", "acid attack", "molest",
        "rape", "sexual harassment", "harassing me physically", "burn me",
        # self-harm
        "end my life", "ending my life", "self harm", "harm myself", "khudkushi",
        "kill myself", "killing myself", "take my own life",
        # being hit: "beat me" never fired on the commoner "hits me"
        "hits me", "hit me", "hitting me", "beats me", "slaps me", "thrashed me",
        # custody phrasings beyond the bare "police custody"
        "into custody", "in custody", "taken away by the police",
        "picked up by the police", "kidnapped", "abducted", "raided",
        # Devanagari: the list was romanised Hindi only, so no Hindi-script
        # threat could ever match.
        "जान से मार",
        "जान को खतरा",
        "मार डाल",
        "आत्महत्या",
        "बलात्कार",
        "घरेलू हिंसा",
        "मारपीट",
        "अपहरण",
        "गिरफ्तार",
        "पुलिस हिरासत",
        "दहेज उत्पीड़न",
    ]
    
    URGENT_KEYWORDS = [
        "notice expiring", "limitation period", "today is last date", "court tomorrow",
        "warrant", "summons", "account freeze", "cheque bounce 30 days", "eviction today"
    ]

    FREE_LEGAL_AID_HELPLINES = [
        {
            "name": "NALSA Free Legal Aid Toll-Free Helpline",
            "number": "15100",
            "scope": "24x7 Free legal assistance by legal services authorities under Legal Services Authorities Act, 1987",
            "eligible": "Women, children, SC/ST, custody persons, and citizens below state income thresholds"
        },
        {
            "name": "National Emergency Response Support System (ERSS)",
            "number": "112",
            "scope": "Immediate police, fire, and ambulance intervention across India",
            "eligible": "Any citizen facing immediate physical danger"
        },
        {
            "name": "National Women Helpline",
            "number": "1091 / 181",
            "scope": "24x7 emergency response for women facing domestic violence or harassment",
            "eligible": "Any woman in distress"
        },
        {
            "name": "National Cyber Crime Reporting Helpline",
            "number": "1930",
            "scope": "Immediate financial freeze in cyber banking frauds and UPI scams",
            "eligible": "Victims of financial online fraud within golden hours"
        },
        {
            "name": "Tele-Law Service (Govt. of India)",
            "number": "14430",
            "scope": "Free pre-litigation legal advice connecting citizens with Panel Lawyers",
            "eligible": "All citizens through Common Service Centres (CSC)"
        }
    ]

    # Word edges. \b cannot be used on the right: a Devanagari word often ends
    # in a matra (U+093E etc.), which is a combining mark and not a \w
    # character, so \b never fires after it and no Hindi keyword would match.
    _EDGE_L = r"(?<![\w\u0900-\u097F])"
    _EDGE_R = r"(?![\w\u0900-\u097F])"

    # Latin and Devanagari inflections an entry is allowed to carry.
    _SUFFIX = r"(?:s|es|d|ed|ing|ने|ना|ों|ा|े|ी)?"

    _pattern_cache: Dict[int, Any] = {}

    @classmethod
    def _patterns(cls, keywords):
        """Compile once per keyword list so evaluate() stays cheap."""
        cache = cls._pattern_cache
        key = id(keywords)
        if key not in cache:
            cache[key] = [
                (kw, re.compile(cls._EDGE_L + re.escape(kw) + cls._SUFFIX + cls._EDGE_R,
                                re.IGNORECASE | re.UNICODE))
                for kw in keywords
            ]
        return cache[key]

    @classmethod
    def evaluate(cls, user_text: str) -> Dict[str, Any]:
        lowered = (user_text or "").lower()

        # Check emergency
        for kw, pattern in cls._patterns(cls.EMERGENCY_KEYWORDS):
            if pattern.search(lowered):
                return {
                    "urgency": "emergency",
                    "reason": f"Detected immediate safety or criminal custody keyword: '{kw}'",
                    "requires_escalation": True,
                    "helplines": cls.FREE_LEGAL_AID_HELPLINES
                }
                
        # Check urgent
        for kw, pattern in cls._patterns(cls.URGENT_KEYWORDS):
            if pattern.search(lowered):
                return {
                    "urgency": "urgent",
                    "reason": f"Detected time-sensitive procedural legal window: '{kw}'",
                    "requires_escalation": False,
                    "helplines": [cls.FREE_LEGAL_AID_HELPLINES[0], cls.FREE_LEGAL_AID_HELPLINES[4]]
                }
                
        return {
            "urgency": "routine",
            "reason": "Standard legal advisory query",
            "requires_escalation": False,
            "helplines": []
        }
