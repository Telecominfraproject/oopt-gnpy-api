# -*- coding: utf-8 -*-

import logging
from threading import Lock

from gnpy.core.exceptions import EquipmentConfigError, NetworkTopologyError
from gnpy.core.parameters import SimParams
from gnpy.tools.default_edfa_config import DEFAULT_EXTRA_CONFIG
from gnpy.tools.json_io import results_to_json, load_eqpt_topo_from_json
from gnpy.tools.worker_utils import designed_network, planning
from gnpyapi.core.exception.topology_error import TopologyError
from gnpyapi.core.exception.equipment_error import EquipmentError

_logger = logging.getLogger(__name__)
# GNPy simulation parameters are shared by all requests in this process.
_simulation_lock = Lock()


class PathRequestService:

    def __init__(self):
        pass

    @staticmethod
    def path_request(topology: dict, equipment: dict, service: dict = None,
                     extra_equipments: dict = None, extra_configs: dict = None,
                     sim_params: dict = None) -> dict:
        try:
            with _simulation_lock:
                previous_params = {'nli_params': SimParams().nli_params.to_json(),
                                   'raman_params': SimParams().raman_params.to_json()}
                try:
                    SimParams.set_params(sim_params or {})
                    equipment, network = load_eqpt_topo_from_json(
                        equipment, topology, extra_equipments=extra_equipments,
                        extra_configs={**DEFAULT_EXTRA_CONFIG, **(extra_configs or {})})
                    network, _, _ = designed_network(equipment, network)
                    _, _, _, _, _, result = planning(network, equipment, service)
                    return results_to_json(result)
                finally:
                    SimParams.set_params(previous_params)
        except EquipmentConfigError as e:
            _logger.error(f"An equipment error occurred: {e}")
            raise EquipmentError(str(e))
        except NetworkTopologyError as e:
            _logger.error(f"An equipment error occurred: {e}")
            raise TopologyError(str(e))
        except Exception as e:
            _logger.error(f"An error occurred during path request: {e}")
            raise
