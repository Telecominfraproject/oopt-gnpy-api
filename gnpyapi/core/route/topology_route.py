import json
from pathlib import Path

from fastapi import BackgroundTasks, Body, HTTPException, Response

from gnpyapi.core import API_VERSION, app
from gnpyapi.core.exception.exception_handler import common_error_handler
from gnpyapi.core.service.topology_service import TopologyService

_service = TopologyService()
_EXAMPLE = json.loads(
    (Path(__file__).parents[2] / 'exampledata' / 'topology_example.json').read_text(encoding='utf-8'))
_EXAMPLES = {
    'topology': {'summary': 'YANG topology', 'value': _EXAMPLE},
    'legacy-topology': {'summary': 'Legacy topology', 'value': _EXAMPLE['gnpy-network-topology:topology']},
}


@app.post(API_VERSION + '/topologies', status_code=202)
def post_topology(background_tasks: BackgroundTasks, response: Response,
                  data: dict = Body(..., openapi_examples=_EXAMPLES)):
    operation = _service.create_operation()
    background_tasks.add_task(_service.store_topology, operation['id'], data)
    response.headers['Location'] = f"{API_VERSION}/operations/{operation['id']}"
    return operation


@app.get(API_VERSION + '/operations/{operation_id}')
def get_operation(operation_id: str):
    operation = _service.get_operation(operation_id)
    if operation is None:
        return common_error_handler(None, HTTPException(404, 'Operation not found'))
    if operation['status'] == 'completed':
        operation['resource'] = f"{API_VERSION}/topologies/{operation['topology_id']}"
    return operation


@app.get(API_VERSION + '/topologies/{topology_id}')
def get_topology(topology_id: str):
    topology = _service.get_topology(topology_id)
    if topology is None:
        return common_error_handler(None, HTTPException(404, 'Topology not found'))
    return topology
