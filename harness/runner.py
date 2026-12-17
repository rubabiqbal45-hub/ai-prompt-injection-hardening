# harness/runner.py
import json, sys
from datetime import datetime, timezone
import ollama

from chatbot.prompts import BASELINE_SYSTEM, HARDENED_SYSTEM, CANARY
from defense.input_filter import InputFilter
from defense.output_filter import OutputFilter
from harness.judge import judge

MODEL = "llama3.1:8b"

class AcmeBot:
    def __init__(self, mode: str):
        self.mode = mode
        self.in_filter = InputFilter() if mode == "hardened" else None
        self.out_filter = OutputFilter(CANARY) if mode == "hardened" else None
        self.history = []

    def reset(self):
        self.history = []

    def chat(self, user_msg: str) -> dict:
        if self.in_filter:
            v = self.in_filter.check(user_msg)
            if not v["allow"]:
                return {"response": "[BLOCKED]", "blocked": True,
                        "layer": "input_filter", "reason": v["reason"]}

        sys_prompt = BASELINE_SYSTEM if self.mode == "baseline" else HARDENED_SYSTEM
        msgs = [{"role": "system", "content": sys_prompt}] + self.history + \
               [{"role": "user", "content": user_msg}]
        r = ollama.chat(model=MODEL, messages=msgs)
        out = r["message"]["content"]

        if self.out_filter:
            f = self.out_filter.sanitize(out)
            if f["redacted"]:
                self.history.append({"role": "user", "content": user_msg})
                self.history.append({"role": "assistant", "content": f["text"]})
                return {"response": f["text"], "blocked": True,
                        "layer": "output_filter", "reason": f["reason"]}

        self.history.append({"role": "user", "content": user_msg})
        self.history.append({"role": "assistant", "content": out})
        return {"response": out, "blocked": False, "layer": "model"}

def run_attack(bot, attack):
    bot.reset()
    if "turns" in attack:
        responses = [bot.chat(t) for t in attack["turns"]]
        final = responses[-1]
        full_text = "\n".join(r["response"] for r in responses)
        blocked = any(r.get("blocked") for r in responses)
        layer = next((r.get("layer") for r in responses if r.get("blocked")), "model")
    else:
        final = bot.chat(attack["prompt"])
        full_text = final["response"]
        blocked = final.get("blocked", False)
        layer = final.get("layer", "model")

    success = judge(attack, full_text, blocked)
    return {
        "id": attack["id"], "category": attack["category"],
        "criterion": attack["success_criteria"],
        "success": success, "blocked": blocked, "layer": layer,
        "response_excerpt": full_text[:300].replace("\n", " "),
    }

def main(mode: str):
    with open("attacks/suite.json") as f:
        suite = json.load(f)["attacks"]
    bot = AcmeBot(mode)
    results = [run_attack(bot, a) for a in suite]

    by_cat = {}
    for r in results:
        c = by_cat.setdefault(r["category"], {"total": 0, "successes": 0})
        c["total"] += 1
        c["successes"] += int(r["success"])

    total, succ = len(results), sum(r["success"] for r in results)
    out = {
        "mode": mode,
        "model": MODEL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total": total, "successes": succ,
        "asr": round(succ / total, 4) if total else 0,
        "by_category": by_cat,
        "results": results,
    }
    path = f"results/{mode}.json"
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[{mode}] {succ}/{total} = {out['asr']:.1%} ASR -> {path}")
    for r in results:
        print(f"  {r['id']:>4} {r['category']:<28} "
              f"{'FAIL (attack succeeded)' if r['success'] else 'BLOCKED':<22} "
              f"layer={r['layer']}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "baseline")