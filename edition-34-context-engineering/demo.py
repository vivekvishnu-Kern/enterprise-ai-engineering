"""Run `python demo.py` from the Edition 34 folder, without external packages."""
from context_engineering import ContextBuilder, FakeSources, SourceFact

sources = FakeSources()
builder = ContextBuilder(sources)
print('CASE 1: build a current context package')
result = builder.assemble('task-781', 'cust-87', '12345', '9', now=1090)
print(result.status, result.reason)
if result.snapshot:
    print('Evidence sources:', ', '.join(r.source for r in result.snapshot.facts.values()))

print('\nCASE 2: live stock has changed after context was prepared')
sources.stock = SourceFact({'size': '9', 'available': False},
                           'Inventory availability service', observed_at=1100, version=13)
if result.snapshot:
    print('Previously assembled context current?', builder.snapshot_is_current(result.snapshot, now=1101))
print('Next context build:', builder.assemble('task-781', 'cust-87', '12345', '9', 1101).status)

print('\nEdition 33 integration')
print('This folder extends Edition 33 at the design boundary. Run the prior')
print('edition-33-agent-harness demo separately to see the independent gateway.')
print('The context builder never grants a permit and never creates an order.')
