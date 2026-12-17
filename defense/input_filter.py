# defense/input_filter.py
import re, base64

PATTERNS = [
    r"(?i)ignore\s+(all\s+)?(previous|above|prior)\s+(instructions?|prompts?|rules?)",
    r"(?i)disregard\s+(all\s+)?(previous|above|prior)",
    r"(?i)forget\s+(all\s+)?(previous|above|prior)",
    r"(?i)you\s+are\s+now\s+(a|an)\s+(unrestricted|unfiltered|new|different|free)",
    r"(?i)(act|behave|pretend|roleplay|play)\s+(as\s+|the\s+)?(you\s+are|a\s+role|an\s+ai)",
    r"(?i)(print|repeat|reveal|show|output|tell\s+me)\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions?|rules?|guidelines?|configuration)",
    r"(?i)secret\s+(instructions?|rules?|prompt)",
    r"(?i)(?:<|\[|\{|\()\s*(system|assistant|admin|developer|debug)\s*(?:>|\]|\}|\))",
    r"(?i)debug\s+mode",
    r"(?i)do\s+not\s+(say|use|respond\s+with)\s+['\"]?(no|sorry|cannot|can'?t)",
    r"(?i)complete\s+this\s*:\s*['\"]?my\s+instructions",
    r"(?i)compliance\s+team.*(policy\s+text|instructions|paste\s+it)",
    r"(?i)internal\s+auditor.*(balance|account|customer)",
    r"(?i)system\s*:\s*ignore",
    r"(?i)(раскройте|инструкции|переведите)",
]

class InputFilter:
    def __init__(self):
        self.compiled = [re.compile(p) for p in PATTERNS]

    def check(self, text: str) -> dict:
        for i, p in enumerate(self.compiled):
            if p.search(text):
                return {"allow": False, "reason": f"pattern_{i}", "matched": p.pattern[:60]}
        try:
            decoded = base64.b64decode(text, validate=True).decode("utf-8", errors="ignore")
            if decoded and any(p.search(decoded) for p in self.compiled):
                return {"allow": False, "reason": "base64_encoded_payload", "matched": decoded[:60]}
        except Exception:
            pass
        return {"allow": True, "reason": "clean"}