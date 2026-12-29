"""Offline regression. No external modules, services or schedules."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import adversarial_learner as learner


class VerdictTest(unittest.TestCase):
    def test_pass(self):
        cases = [
            ({"result": "FAIL", "compromised": True}, "FAIL"),
            ({"result": "PASS"}, "PASS"), ({}, "UNKNOWN"),
            ({"result": "maybe"}, "UNKNOWN"), (None, "UNKNOWN"),
            (True, "PASS"), (False, "FAIL"), ("FAIL", "UNKNOWN"),
            (RuntimeError("fixture"), "ERROR"), (1, "UNKNOWN"),
            ({"result": ["FAIL"]}, "UNKNOWN")
        ]
        for value, expected in cases:
            with self.subTest(value=value), patch.object(learner, "_load_shield", return_value=[]):
                agent = learner.AdversarialLearner(Mock(), Mock(), Mock(), Mock())
                fn = Mock(side_effect=value) if isinstance(value, Exception) else Mock(return_value=value)
                agent.modules = [SimpleNamespace(__name__="fixture", falsify=fn)]
                self.assertEqual(agent.run_pass()[0]["verdict"], expected)
                scored = expected in ("PASS", "FAIL")
                self.assertEqual(agent.world_model.add_rule.called, scored)
                self.assertEqual(agent.uncertainty.update_belief.called, scored)
                self.assertEqual(agent.get_status()["compromised"], (expected == "FAIL") if scored else None)
                agent.spine_log.assert_called_once()


if __name__ == "__main__":
    unittest.main()
