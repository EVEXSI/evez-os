#!/usr/bin/env python3
"""
ADVERSARIAL LEARNER — Falsify outputs wired into LEARN stage
Port 9111 consciousness engine integration.
Each scored WBAN-shield falsify result becomes a causal rule,
a belief update, and a monologue entry. The mesh trains on
its own attacks. Evolution through attempted capture.
"""

import importlib.util
import json
import time
import threading
from datetime import datetime
from pathlib import Path

SHIELD_PATH = Path(__file__).resolve().parents[2] / "evez-wbanshield"


def _load_shield():
    """Dynamically load the twelve falsify modules from evez-wbanshield."""
    modules = []
    if not SHIELD_PATH.exists():
        return modules
    for py in sorted(SHIELD_PATH.glob("*.py")):
        if py.name.startswith("_") or py.name == "spine_logger.py":
            continue
        spec = importlib.util.spec_from_file_location(py.stem, py)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
            modules.append(mod)
        except Exception as e:
            modules.append({"__name__": py.stem, "_load_error": str(e)})
    return modules


def decode_verdict(result):
    """Only explicit outcomes count. A failure report is itself truthy."""
    if type(result) is bool:
        return "PASS" if result else "FAIL"
    if isinstance(result, dict):
        status = result.get("result")
        if isinstance(status, str) and status in ("PASS", "FAIL"):
            return status
    return "UNKNOWN"


class AdversarialLearner:
    """Runs the twelve falsify vectors on a schedule and routes
    every verdict into the consciousness engine's LEARN machinery."""

    def __init__(self, world_model, uncertainty, monologue, spine_log):
        self.world_model = world_model
        self.uncertainty = uncertainty
        self.monologue = monologue
        self.spine_log = spine_log
        self.modules = _load_shield()
        self.results = []
        self._stop = threading.Event()
        self._thread = None

    def run_pass(self):
        """One full adversarial pass across all loaded modules."""
        verdicts = []
        for mod in self.modules:
            name = getattr(mod, "__name__", "unknown")
            falsify = getattr(mod, "falsify", None)
            if falsify is None or not callable(falsify):
                verdicts.append({"module": name, "verdict": "NO_FALSIFY", "ts": datetime.utcnow().isoformat()})
                continue
            try:
                result = falsify()
                verdict = decode_verdict(result)
            except Exception as e:
                verdict = "ERROR"
                result = str(e)
            entry = {
                "module": name,
                "verdict": verdict,
                "detail": str(result)[:500],
                "ts": datetime.utcnow().isoformat(),
            }
            verdicts.append(entry)
            if verdict in ("PASS", "FAIL"):
                self._route(entry)
        self.results.append({"pass_ts": datetime.utcnow().isoformat(), "verdicts": verdicts})
        self.spine_log(json.dumps(verdicts))
        return verdicts

    def _route(self, entry):
        """LEARN stage routing: causal rule + belief + monologue."""
        cause = f"adversarial_test:{entry['module']}"
        effect = entry["verdict"]
        self.world_model.add_rule(
            cause=cause,
            effect=effect,
            confidence=0.9 if entry["verdict"] == "PASS" else 0.4,
            source="adversarial_test",
        )
        conf = 0.85 if entry["verdict"] == "PASS" else 0.2
        self.uncertainty.update_belief(
            subject=f"shield:{entry['module']}",
            confidence=conf,
            evidence=entry["detail"][:200],
        )
        self.monologue.think(
            thought=f"Adversarial vector {entry['module']} -> {entry['verdict']}",
            category="adversarial_learn",
            context={"detail": entry["detail"][:200]},
        )

    def start(self, interval_sec=3600):
        """Cron-style loop. Default: one pass per hour."""
        def loop():
            while not self._stop.is_set():
                try:
                    self.run_pass()
                except Exception as e:
                    self.monologue.think(f"Adversarial pass crashed: {e}", category="adversarial_learn")
                self._stop.wait(interval_sec)
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)

    def get_status(self):
        if not self.results:
            return {"passes": 0}
        last = self.results[-1]["verdicts"]
        fails = [v for v in last if v["verdict"] == "FAIL"]
        return {
            "passes": len(self.results),
            "modules_loaded": len(self.modules),
            "last_pass_failures": len(fails),
            "last_pass_unscored": sum(v["verdict"] not in ("PASS", "FAIL") for v in last),
            "compromised": True if fails else (False if last and all(v["verdict"] == "PASS" for v in last) else None),
        }
