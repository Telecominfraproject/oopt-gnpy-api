# GNPy API
[![Install via pip](https://img.shields.io/pypi/v/gnpy-api)](https://pypi.org/project/gnpy-api/)
[![Python versions](https://img.shields.io/pypi/pyversions/gnpy-api)](https://pypi.org/project/gnpy-api/)
[![Gerrit](https://img.shields.io/badge/patches-via%20Gerrit-blue)](https://review.gerrithub.io/q/project:Telecominfraproject/oopt-gnpy-api)

FastAPI service
---------------
This repository extends GNPy with a FastAPI-based HTTP service, allowing more flexible control and interaction with its simulation engine. The service can be used to integrate GNPy into software-defined networking (SDN) architectures or other external applications.

[GNPy](https://github.com/Telecominfraproject/oopt-gnpy) is an open-source Python-based library that models and evaluates the performance of optical networks. It is widely used for path computation, QoT (Quality of Transmission) estimation, and network planning.

## 🚀 Installation
Requires Python 3.11 or 3.12 and GNPy 3.0.1.

### Build from Source - Option 1
Clone the repository and install the package:
```bash
python3 setup.py install
```
or if you want to install it in a docker container:
```bash
docker build ./ -t gnpy-api
```

### PyPI - Option 2
```bash
pip install gnpy-api
```

## Quick Start

## 🧪 Usage - CLI
Start the FastAPI server:
```bash
python ./samples/rest_example.py
```
OpenAPI docs are available at `http://localhost:8080/docs`.

Send example data to the API:
```bash
curl --location 'http://localhost:8080/api/v1.0/path-request' --header 'Content-Type: application/json' --data @gnpyapi/exampledata/planning_demand_example.json
```
The example server runs over HTTP. Use a reverse proxy or uvicorn TLS settings for HTTPS.

### Asynchronous topology registration

Submit a standalone YANG or legacy topology with `POST /api/v1.0/topologies`:

```bash
curl -i 'http://localhost:8080/api/v1.0/topologies' \
  --header 'Content-Type: application/json' \
  --data @gnpyapi/exampledata/topology_example.json
```

The response is `202 Accepted` with an operation `id`, status `pending`, and a
`Location` header pointing to `GET /api/v1.0/operations/{id}`. Validation runs
after the response is sent. Poll that URL to observe `pending`, `running`,
`completed` or `failed`. A completed operation contains a `resource` URL for
`GET /api/v1.0/topologies/{id}`, which returns the submitted JSON. A failed
operation contains an `error` with the existing `code`, `message` and
`description` fields; no topology is created.

Registration validates the topology format without equipment libraries or
network design. Swagger includes standalone YANG and legacy examples.

Topologies and operations are held in memory in one server process. Use a
single Uvicorn worker; restarting the process loses all registered data.

## 🧪 Usage - Docker
```bash
docker run --rm -p 8080:8080 gnpy-api
```

## 🔄 Compatibility

Different versions of this interface extension are compatible with specific versions of [GNPy](https://github.com/Telecominfraproject/oopt-gnpy). Please refer to the table below to ensure that you are using a supported version combination.



| Interface Version | Compatible GNPy Version | Notes                             |
|-------------------|-------------------------|-----------------------------------|
| Unreleased        | `3.0.1`                 | Python 3.11 and 3.12              |
| `v1.0.x`          | `2.14`                  | FastAPI service, OpenAPI support  |
| `v0.2.x`          | `2.14`                  | YANG model validation             |
| `v0.1.x`          | `>=2.12.1`              | Initial release                   |

With GNPy 3, unevaluated PDL, CD and PMD penalties are returned as JSON `null`
instead of the string `"not evaluated"`. Computed metrics are returned directly
from GNPy and may differ from results obtained with GNPy 2.14.

⚠️ If you use an incompatible combination, some features may not work correctly or may produce unexpected errors.

To check your GNPy version, run:

```bash
pip show gnpy
```

## 📚 Documentation
Refer to the official [GNPy documentation](https://github.com/Telecominfraproject/oopt-gnpy/tree/master/docs) for information about network modeling and simulation capabilities.

API documentation is available in the docs folder.
