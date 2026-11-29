from harness import FakeEnterpriseService, FakeGateway, Harness

backend = FakeEnterpriseService()
gateway = FakeGateway(backend)
harness = Harness(backend, gateway)

print('CASE 1: successful order')
result = harness.run('task-781', 'replacement-12345-01', '12345', 'cust-87', '9', 100)
print(result.status.value, result.replacement_id)
for event in result.events:
    print(' ', event)

print('\nCASE 2: business system accepts request but response is lost')
backend.lose_response = 'after_commit'
result2 = harness.run('task-782', 'replacement-12345-02', '12345', 'cust-87', '9', 100)
print(result2.status.value, result2.replacement_id)
for event in result2.events:
    print(' ', event)
print('\nNumber of distinct replacement operations:', len(backend.operations))
