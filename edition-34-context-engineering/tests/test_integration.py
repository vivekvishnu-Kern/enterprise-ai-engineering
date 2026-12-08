from pathlib import Path
import unittest

# Integration tests run automatically when the two edition folders are siblings.
PRIOR = Path(__file__).resolve().parents[2] / 'edition-33-agent-harness' / 'harness.py'

@unittest.skipUnless(PRIOR.exists(), 'Edition 33 sibling folder not available')
class IntegratedPipelineTest(unittest.TestCase):
    def test_verified_context_runs_previous_harness(self):
        from integration_demo import run_pipeline
        status, writes, replacement = run_pipeline()
        self.assertEqual(status, 'CONFIRMED')
        self.assertEqual(writes, 1)
        self.assertIsNotNone(replacement)

    def test_changed_context_blocks_before_business_write(self):
        from integration_demo import run_pipeline
        status, writes, replacement = run_pipeline(change_stock_after_assembly=True)
        self.assertEqual(status, 'PAUSED_STALE_CONTEXT')
        self.assertEqual(writes, 0)
        self.assertIsNone(replacement)
