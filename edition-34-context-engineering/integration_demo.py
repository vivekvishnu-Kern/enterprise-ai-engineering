"""Optional bridge: use Edition 34 context builder BEFORE Edition 33 harness.

Requires repository sibling folder edition-33-agent-harness, already published in
The Kern Lab repository. Both services and the model are simulated. No live APIs.
"""
from pathlib import Path
import sys
from dataclasses import replace
from context_engineering import ContextBuilder, FakeSources

prior = Path(__file__).resolve().parent.parent / 'edition-33-agent-harness'
if not (prior / 'harness.py').is_file():
    raise SystemExit('Place edition-34-context-engineering beside edition-33-agent-harness, '
                     'as in the public enterprise-ai-engineering repository.')
sys.path.insert(0, str(prior))
from harness import FakeEnterpriseService, FakeGateway, Harness  # noqa: E402


def run_pipeline(change_stock_after_assembly: bool = False):
    sources = FakeSources()
    builder = ContextBuilder(sources)
    result = builder.assemble('task-781', 'cust-87', '12345', '9', 1090)
    backend = FakeEnterpriseService()
    harness = Harness(backend, FakeGateway(backend))
    if result.status != 'READY':
        return result.status, 0, None

    # Simulates a source changing between the evidence read and action proposal.
    if change_stock_after_assembly:
        sources.stock = replace(sources.stock, value={'size': '9', 'available': False},
                                version=13, observed_at=1091)
    if not builder.snapshot_is_current(result.snapshot, now=1092):
        return 'PAUSED_STALE_CONTEXT', backend.write_calls, None

    # The existing Edition 33 harness still independently checks the live
    # simulated business facts, permits and authoritative transaction outcome.
    task = harness.run('task-781', 'replacement-12345-01', '12345',
                       'cust-87', '9', now=1092)
    return task.status.value, backend.write_calls, task.replacement_id


if __name__ == '__main__':
    print('Edition 34 context -> Edition 33 harness:', run_pipeline())
    print('Changed stock before action:', run_pipeline(change_stock_after_assembly=True))
