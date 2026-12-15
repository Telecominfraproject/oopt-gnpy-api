import json
import logging
from copy import deepcopy
from threading import Lock
from uuid import uuid4

from gnpy.tools.convert_legacy_yang import yang_to_legacy
from oopt_gnpy_libyang import Error as YangError

from gnpyapi.core.exception.exception_handler import bad_request_handler, common_error_handler
from gnpyapi.core.exception.topology_error import TopologyError

_logger = logging.getLogger(__name__)


class TopologyService:
    def __init__(self):
        self._operations = {}
        self._topologies = {}
        self._lock = Lock()

    def create_operation(self):
        operation = {'id': str(uuid4()), 'status': 'pending'}
        with self._lock:
            self._operations[operation['id']] = operation
        return operation.copy()

    def store_topology(self, operation_id, document):
        with self._lock:
            self._operations[operation_id] = {'id': operation_id, 'status': 'running'}
        try:
            if not isinstance(document, dict) or not any(
                    key in document for key in ('gnpy-network-topology:topology', 'elements')):
                raise TopologyError('No topology found in request')
            yang_to_legacy(deepcopy(document))
        # Legacy conversion can raise Python errors before YANG validation.
        except (YangError, ValueError, TypeError, KeyError, AttributeError, TopologyError) as exception:
            error = bad_request_handler(None, exception)
        except Exception as exception:
            _logger.exception('Unexpected error while registering topology')
            error = common_error_handler(None, exception)
        else:
            topology_id = str(uuid4())
            with self._lock:
                self._topologies[topology_id] = deepcopy(document)
                self._operations[operation_id] = {
                    'id': operation_id, 'status': 'completed', 'topology_id': topology_id}
            return
        with self._lock:
            self._operations[operation_id] = {
                'id': operation_id, 'status': 'failed', 'error': json.loads(error.body)}

    def get_operation(self, operation_id):
        with self._lock:
            return deepcopy(self._operations.get(operation_id))

    def get_topology(self, topology_id):
        with self._lock:
            return deepcopy(self._topologies.get(topology_id))
