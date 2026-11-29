import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness import FakeEnterpriseService, FakeGateway, Harness, Status

class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.backend = FakeEnterpriseService()
        self.gateway = FakeGateway(self.backend)
        self.harness = Harness(self.backend, self.gateway)

    def run_task(self, op='op-1', now=100):
        return self.harness.run('task-1', op, '12345', 'cust-87', '9', now)

    def test_happy_path(self):
        task = self.run_task()
        self.assertEqual(task.status, Status.CONFIRMED)
        self.assertEqual(self.backend.get_operation_result('op-1'), task.replacement_id)

    def test_lost_response_after_commit_does_not_duplicate(self):
        self.backend.lose_response = 'after_commit'
        task = self.run_task()
        self.assertEqual(task.status, Status.CONFIRMED)
        self.assertEqual(len(self.backend.operations), 1)
        before = self.backend.write_calls
        self.run_task()
        self.assertEqual(self.backend.write_calls, before)

    def test_unknown_outcome_before_commit_pauses_without_retry(self):
        self.backend.lose_response = 'before_commit'
        task = self.run_task()
        self.assertEqual(task.status, Status.PAUSED)
        self.assertEqual(self.backend.write_calls, 1)
        self.assertEqual(len(self.backend.operations), 0)

    def test_expired_permission_is_blocked(self):
        self.gateway.valid_until = 100
        task = self.run_task(now=100)
        self.assertEqual(task.status, Status.BLOCKED)
        self.assertEqual(self.backend.write_calls, 0)

    def test_revoked_permission_is_blocked(self):
        self.gateway.revoked = True
        self.assertEqual(self.run_task().status, Status.BLOCKED)

    def test_wrong_customer_cannot_execute(self):
        task = self.harness.run('task-x', 'op-x', '12345', 'somebody-else', '9', 100)
        self.assertEqual(task.status, Status.BLOCKED)

    def test_step_budget_stops_before_write(self):
        self.harness.max_steps = 3
        self.assertEqual(self.run_task().status, Status.PAUSED)
        self.assertEqual(self.backend.write_calls, 0)

    def test_unavailable_stock_pauses(self):
        self.backend.stock['9'] = False
        self.assertEqual(self.run_task().status, Status.PAUSED)
        self.assertEqual(self.backend.write_calls, 0)

if __name__ == '__main__':
    unittest.main()
