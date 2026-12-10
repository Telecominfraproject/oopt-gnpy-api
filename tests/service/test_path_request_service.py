#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @Author: Esther Le Rouzic
# @Date:   2025-02-03
from pathlib import Path

import pytest
from gnpy.core.parameters import SimParams
from gnpy.tools.convert_legacy_yang import yang_to_legacy

from gnpyapi.core.exception.topology_error import TopologyError
from gnpyapi.core.service import path_request_service
from gnpyapi.core.service.path_request_service import PathRequestService
from tests.utils.input import read_json_file

TEST_DATA_DIR = Path(__file__).parent.parent / 'data'
TEST_REQ_DIR = TEST_DATA_DIR / 'req'
TEST_REQ_DIR_LEGACY = TEST_DATA_DIR / 'req' / 'legacy'
TEST_RES_DIR = TEST_DATA_DIR / 'res'


def test_path_request_success():
    input_data = read_json_file(TEST_REQ_DIR / "planning_demand_example.json")
    expected_response = read_json_file(TEST_RES_DIR / "planning_demand_res.json")
    input_data = input_data["gnpy-api:api"]
    topology = yang_to_legacy(input_data["gnpy-network-topology:topology"])
    equipment = yang_to_legacy(input_data["gnpy-eqpt-config:equipment"])
    service = yang_to_legacy(input_data["gnpy-path-computation:services"])

    result = PathRequestService.path_request(topology, equipment, service)
    assert result == expected_response


def test_legacy_path_request_success():
    input_data = read_json_file(TEST_REQ_DIR_LEGACY / "planning_demand_example.json")
    expected_response = read_json_file(TEST_RES_DIR / "planning_demand_res.json")
    topology = input_data["gnpy-api:topology"]
    equipment = input_data["gnpy-api:equipment"]
    service = input_data["gnpy-api:service"]

    result = PathRequestService.path_request(
        topology=topology,
        equipment=equipment,
        service=service)
    assert result == expected_response


@pytest.mark.parametrize("simulation_input", ["omitted", "empty", "custom"])
def test_simulation_params_are_scoped_to_the_request(monkeypatch, simulation_input):
    previous = {"raman_params": SimParams().raman_params.to_json(),
                "nli_params": SimParams().nli_params.to_json()}
    filename = "planning_demand_sim_params.json" if simulation_input == "custom" else "planning_demand_example.json"
    document = read_json_file(TEST_REQ_DIR_LEGACY / filename)
    design = path_request_service.designed_network
    observed = []

    def check_simulation_params(*args, **kwargs):
        observed.append(SimParams().raman_params.order)
        return design(*args, **kwargs)

    monkeypatch.setattr(path_request_service, "designed_network", check_simulation_params)
    try:
        SimParams.set_params({"raman_params": {"order": 1}})
        options = {}
        if simulation_input != "omitted":
            options["sim_params"] = document.get("gnpy-sim-params:sim-params", {})
        result = PathRequestService.path_request(document["gnpy-api:topology"],
                                                 document["gnpy-api:equipment"],
                                                 document["gnpy-api:service"], **options)
        assert result == read_json_file(TEST_RES_DIR / "planning_demand_res.json")
        assert observed == [3 if simulation_input == "custom" else 2]
        assert SimParams().raman_params.order == 1
    finally:
        SimParams.set_params(previous)


def test_simulation_params_are_restored_after_a_computation_error():
    previous = {"raman_params": SimParams().raman_params.to_json(),
                "nli_params": SimParams().nli_params.to_json()}
    document = read_json_file(TEST_REQ_DIR_LEGACY / "planning_demand_sim_params.json")
    document["gnpy-api:topology"]["connections"][0]["from_node"] = "missing node"
    try:
        SimParams.set_params({"raman_params": {"order": 1}})
        with pytest.raises(TopologyError):
            PathRequestService.path_request(document["gnpy-api:topology"],
                                            document["gnpy-api:equipment"],
                                            document["gnpy-api:service"],
                                            sim_params=document["gnpy-sim-params:sim-params"])
        assert SimParams().raman_params.order == 1
    finally:
        SimParams.set_params(previous)
