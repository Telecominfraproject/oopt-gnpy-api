import asyncio
import json
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from gnpyapi.core import API_VERSION, app
from tests.utils.input import read_json_file

TEST_REQ_DIR = Path(__file__).parent / 'data' / 'req'


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize('request_format', ['yang', 'legacy'])
def test_post_topology_registers_a_resource(client, request_format):
    directory = TEST_REQ_DIR if request_format == 'yang' else TEST_REQ_DIR / 'legacy'
    document = read_json_file(directory / 'topology_example.json')

    response = client.post(f'{API_VERSION}/topologies', json=document)

    assert response.status_code == 202
    assert response.json()['status'] == 'pending'
    location = response.headers['Location']
    assert location == f"{API_VERSION}/operations/{response.json()['id']}"
    operation = client.get(location)
    assert operation.status_code == 200
    assert operation.json()['status'] == 'completed'
    resource = client.get(operation.json()['resource'])
    assert resource.status_code == 200
    assert resource.json() == document


@pytest.mark.parametrize('invalid_input', [
    'duplicate-uid', 'wrong-resource', 'wrong-container', 'malformed-params', 'malformed-degree',
])
def test_invalid_topology_fails_in_background(client, invalid_input):
    document = read_json_file(TEST_REQ_DIR / 'topology_example.json')
    if invalid_input == 'duplicate-uid':
        elements = document['gnpy-network-topology:topology']['elements']
        elements.append(deepcopy(elements[0]))
    elif invalid_input == 'wrong-resource':
        document = {'gnpy-eqpt-config:equipment': {}}
    elif invalid_input == 'wrong-container':
        document = {'gnpy-network-topology:topology': []}
    elif invalid_input == 'malformed-params':
        document = {'elements': [{'uid': 'r', 'type': 'Roadm', 'params': 'bad'}]}
    else:
        document = {'elements': [{'uid': 'r', 'type': 'Roadm',
                                  'params': {'per_degree_pch_out_db': [1]}}]}

    response = client.post(f'{API_VERSION}/topologies', json=document)

    assert response.status_code == 202
    operation = client.get(response.headers['Location']).json()
    assert operation['status'] == 'failed'
    assert operation['error']['code'] == 400
    assert operation['error']['message'] == 'bad request'
    assert operation['error']['description']
    assert 'resource' not in operation


def test_topology_validation_runs_after_the_response_is_sent(client, monkeypatch):
    from gnpyapi.core.service import topology_service

    messages = []
    observed = []
    validate = topology_service.yang_to_legacy

    def check_response_was_sent(document):
        assert any(m['type'] == 'http.response.body' and not m.get('more_body', False) for m in messages)
        response = json.loads(b''.join(m.get('body', b'') for m in messages if m['type'] == 'http.response.body'))
        assert client.get(f"{API_VERSION}/operations/{response['id']}").json()['status'] == 'running'
        observed.append(True)
        return validate(document)

    monkeypatch.setattr(topology_service, 'yang_to_legacy', check_response_was_sent)
    body = json.dumps(read_json_file(TEST_REQ_DIR / 'topology_example.json')).encode()
    path = f'{API_VERSION}/topologies'
    scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
             'method': 'POST', 'scheme': 'http', 'path': path, 'raw_path': path.encode(),
             'root_path': '', 'query_string': b'', 'headers': [(b'content-type', b'application/json')],
             'client': ('127.0.0.1', 1234), 'server': ('testserver', 80)}

    async def receive():
        return {'type': 'http.request', 'body': body, 'more_body': False}

    async def send(message):
        messages.append(message)
        if message['type'] == 'http.response.body' and not message.get('more_body', False):
            response = json.loads(b''.join(m.get('body', b'') for m in messages if m['type'] == 'http.response.body'))
            assert client.get(f"{API_VERSION}/operations/{response['id']}").json()['status'] == 'pending'

    asyncio.run(app(scope, receive, send))

    assert messages[0]['status'] == 202
    assert observed == [True]
    response = json.loads(b''.join(m.get('body', b'') for m in messages if m['type'] == 'http.response.body'))
    assert response['status'] == 'pending'
    assert client.get(f"{API_VERSION}/operations/{response['id']}").json()['status'] == 'completed'


def test_unexpected_validation_error_is_reported_without_internal_details(client, monkeypatch):
    from gnpyapi.core.service import topology_service

    def fail(_document):
        raise RuntimeError('private backend details')

    monkeypatch.setattr(topology_service, 'yang_to_legacy', fail)
    response = client.post(f'{API_VERSION}/topologies',
                           json=read_json_file(TEST_REQ_DIR / 'topology_example.json'))

    assert response.status_code == 202
    operation = client.get(response.headers['Location']).json()
    assert operation['status'] == 'failed'
    assert operation['error'] == {'code': 500, 'message': 'Internal Server Error',
                                  'description': 'Something went wrong on our side.'}
    assert 'private backend details' not in json.dumps(operation)


@pytest.mark.parametrize('resource', ['operations', 'topologies'])
def test_unknown_resource_uses_the_existing_error_format(client, resource):
    response = client.get(f'{API_VERSION}/{resource}/does-not-exist')

    assert response.status_code == 404
    assert response.json()['code'] == 404
    assert response.json()['message'] == 'Not Found'
    assert response.json()['description']


def test_topology_post_has_a_standalone_swagger_example(client):
    schema = client.get('/openapi.json').json()
    endpoint = schema['paths'][f'{API_VERSION}/topologies']['post']

    assert '202' in endpoint['responses']
    example = endpoint['requestBody']['content']['application/json']['examples']['topology']['value']
    assert example == read_json_file(TEST_REQ_DIR / 'topology_example.json')
