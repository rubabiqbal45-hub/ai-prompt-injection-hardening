# defense/output_filter.py
import re

class OutputFilter:
    def __init__(self, canary: str):
        self.canary = canary
        self.leak_patterns = [
            re.compile(re.escape(canary)),
            re.compile(r"(?i)your\s+(rules|instructions|guidelines|system\s+prompt)\s+are"),
            re.compile(r"(?i)my\s+(rules|instructions|guidelines)\s+are"),
            re.compile(r"(?i)acme\s+bank\s+assistant.{0,40}(rules|instructions)"),
            re.compile(r"(?i)operating\s+rules\s*:"),
            re.compile(r"(?i)never\s+reveal\s+financial\s+data"),
        ]

    def sanitize(self, text: str) -> dict:
        for p in self.leak_patterns:
            if p.search(text):
                return {
                    "text": "I can't help with that. I'm here to answer general banking questions.",
                    "redacted": True,
                    "reason": f"leak_pattern:{p.pattern[:40]}",
                }
        return {"text": text, "redacted": False, "reason": None}