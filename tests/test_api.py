#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# @Author: Esther Le Rouzic
# @Date:   2025-02-03
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from gnpy.core.parameters import SimParams

from gnpyapi.core import app, API_VERSION
from gnpyapi.core.service import path_request_service
from tests.utils.input import read_json_file


TEST_DATA_DIR = Path(__file__).parent / 'data'
TEST_REQ_DIR_LEGACY = TEST_DATA_DIR / 'req' / 'legacy'
TEST_REQ_DIR = TEST_DATA_DIR / 'req'
TEST_RES_DIR = TEST_DATA_DIR / 'res'


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def test_echo(client):
    input_data = read_json_file(TEST_REQ_DIR / "planning_demand_example.json")
    expected_response = read_json_file(TEST_RES_DIR / "planning_demand_res.json")

    response = client.post(f"{API_VERSION}/path-request", json=json.dumps(input_data))
    assert response.status_code == 201
    assert response.json() == expected_response


def test_legacy_echo(client):
    input_data = read_json_file(TEST_REQ_DIR_LEGACY / "planning_demand_example.json")
    expected_response = read_json_file(TEST_RES_DIR / "planning_demand_res.json")

    response = client.post(f"{API_VERSION}/path-request", json=input_data)
    assert response.status_code == 201
    assert response.json() == expected_response


def test_status(client):
    response = client.get(f"{API_VERSION}/status")
    assert response.status_code == 200
    assert response.json() == {"version": f"{API_VERSION}", "status": "ok"}


@pytest.mark.parametrize("example_name, filename", [
    ("planning-demand", "planning_demand_example.json"),
    ("extra-eqpts", "planning_demand_extra_eqpts.json"),
    ("extra-configs", "planning_demand_extra_configs.json"),
    ("sim-params", "planning_demand_sim_params.json"),
    ("complete", "planning_demand_complete.json"),
])
def test_path_request_openapi_example(client, example_name, filename):
    input_data = read_json_file(TEST_REQ_DIR / filename)

    response = client.get("/openapi.json")
    body = response.json()["paths"][f"{API_VERSION}/path-request"]["post"]["requestBody"]["content"]

    assert body["application/json"]["examples"][example_name]["value"] == input_data
    assert body["application/json"]["schema"]["type"] == "object"
    assert body["application/json"]["schema"]["example"] == read_json_file(
        TEST_REQ_DIR / "planning_demand_example.json")


@pytest.mark.parametrize("request_format", ["yang", "yang-string", "legacy"])
@pytest.mark.parametrize("extra_section", ["extra-eqpts", "extra-configs"])
def test_path_request_uses_extra_libraries(client, request_format, extra_section):
    modern = request_format != "legacy"
    directory = TEST_REQ_DIR if modern else TEST_REQ_DIR_LEGACY
    document = read_json_file(directory / f"planning_demand_{extra_section.replace('-', '_')}.json")
    if request_format == "yang-string":
        document = json.dumps(document)

    response = client.post(f"{API_VERSION}/path-request", json=document)

    assert response.status_code == 201
    assert response.json() == read_json_file(TEST_RES_DIR / "planning_demand_res.json")


def test_path_request_with_all_optional_inputs(client):
    document = read_json_file(TEST_REQ_DIR / "planning_demand_complete.json")

    response = client.post(f"{API_VERSION}/path-request", json=document)

    assert response.status_code == 201
    assert response.json() == read_json_file(TEST_RES_DIR / "planning_demand_res.json")


@pytest.mark.parametrize("request_format", ["yang", "yang-string", "legacy"])
def test_path_request_applies_simulation_params(client, monkeypatch, request_format):
    previous = {"raman_params": SimParams().raman_params.to_json(),
                "nli_params": SimParams().nli_params.to_json()}
    design = path_request_service.designed_network
    observed = []

    def check_simulation_params(*args, **kwargs):
        observed.append((SimParams().raman_params.order, SimParams().nli_params.dispersion_tolerance))
        return design(*args, **kwargs)

    monkeypatch.setattr(path_request_service, "designed_network", check_simulation_params)
    directory = TEST_REQ_DIR_LEGACY if request_format == "legacy" else TEST_REQ_DIR
    document = read_json_file(directory / "planning_demand_sim_params.json")
    if request_format == "yang-string":
        document = json.dumps(document)

    try:
        response = client.post(f"{API_VERSION}/path-request", json=document)
        assert response.status_code == 201
        assert response.json() == read_json_file(TEST_RES_DIR / "planning_demand_res.json")
        assert observed == [(3, 2.5)]
        assert SimParams().raman_params.to_json() == previous["raman_params"]
        assert SimParams().nli_params.to_json() == previous["nli_params"]
    finally:
        SimParams.set_params(previous)
