# coding: utf-8
import json
from pathlib import Path
from typing import Any

from fastapi import Body

from gnpyapi.core import app
from gnpyapi.core.exception.equipment_error import EquipmentError
from gnpyapi.core.exception.topology_error import TopologyError
from gnpyapi.core.service.path_request_service import PathRequestService
from gnpy.tools.convert_legacy_yang import yang_to_legacy
from gnpyapi.core import API_VERSION

PATH_REQUEST_BASE_PATH = '/path-request'
_EXAMPLE_DIR = Path(__file__).parents[2] / 'exampledata'
_EXAMPLE_FILES = {
    'planning-demand': ('Planning demand request', 'planning_demand_example.json'),
    'extra-eqpts': ('Additional equipment library', 'planning_demand_extra_eqpts.json'),
    'extra-configs': ('Additional EDFA configuration', 'planning_demand_extra_configs.json'),
    'sim-params': ('Simulation parameters', 'planning_demand_sim_params.json'),
    'complete': ('Complete request with all supported inputs', 'planning_demand_complete.json'),
}
_EXAMPLES = {
    name: {'summary': summary, 'value': json.loads((_EXAMPLE_DIR / filename).read_text(encoding='utf-8'))}
    for name, (summary, filename) in _EXAMPLE_FILES.items()
}
_SCHEMA = {'type': 'object', 'example': _EXAMPLES['planning-demand']['value']}


@app.post(API_VERSION + PATH_REQUEST_BASE_PATH, status_code=201)
def path_request(
    data: Any = Body(..., openapi_examples=_EXAMPLES, json_schema_extra=_SCHEMA)
):
    is_legacy = 'gnpy-api:api' not in data
    if not is_legacy:
        api_data = json.loads(data) if isinstance(data, str) else data
        legacy_data = yang_to_legacy(api_data)
        service = legacy_data['gnpy-path-computation:services']
        topology = legacy_data['gnpy-network-topology:topology']
        equipment = legacy_data['gnpy-eqpt-config:equipment']
    else:
        legacy_data = data
        service = data['gnpy-api:service']
        if 'gnpy-api:topology' in data:
            topology = data['gnpy-api:topology']
        else:
            raise TopologyError('No topology found in request')
        if 'gnpy-api:equipment' in data:
            equipment = data['gnpy-api:equipment']
        else:
            raise EquipmentError('No equipment found in request')

    extra_equipments = {item['name']: item['gnpy-eqpt-config:equipment']
                        for item in legacy_data.get('extra-eqpts', [])}
    extra_configs = {item['name']: item['gnpy-edfa-config:edfa-config']
                     for item in legacy_data.get('extra-configs', [])}
    return PathRequestService.path_request(
        topology, equipment, service, extra_equipments=extra_equipments, extra_configs=extra_configs,
        sim_params=legacy_data.get('gnpy-sim-params:sim-params'))
