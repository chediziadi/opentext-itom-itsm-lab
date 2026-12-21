\# OpenText ITOM–ITSM Integration Lab

![CI](https://github.com/chediziadi/opentext-itom-itsm-lab/actions/workflows/tests.yml/badge.svg)


A Python-based integration lab demonstrating how ITOM monitoring events can be processed, correlated, audited, and synchronized with an ITSM platform.



The project simulates an integration workflow involving \*\*OpenText Operations Bridge (OpsBridge), NNMi, an integration engine, and SMAX\*\*.



> \*\*Project type:\*\* Educational integration lab / simulation

> \*\*Backend:\*\* Python, FastAPI, SQLAlchemy

> \*\*Database:\*\* SQLite

> \*\*Testing:\*\* Pytest



\## Architecture



```mermaid

flowchart TD

&#x20;   A\[OpenText OpsBridge Simulator]

&#x20;   B\[OpenText NNMi Simulator]

&#x20;   C\[FastAPI Integration Engine]

&#x20;   D\[Event Normalization]

&#x20;   E\[Deduplication and Correlation]

&#x20;   F\[Incident Processing]

&#x20;   G\[Audit Logging]

&#x20;   H\[(SQLite Database)]

&#x20;   I\[SMAX API Client]

&#x20;   J\[SMAX Simulator]



&#x20;   A --> C

&#x20;   B --> C

&#x20;   C --> D

&#x20;   D --> E

&#x20;   E --> F

&#x20;   F --> G

&#x20;   F --> H

&#x20;   F --> I

&#x20;   I --> J

```



\## Key Features



\### Monitoring Event Processing

\- Simulated OpsBridge and NNMi event sources.

\- Event normalization and validation.

\- Support for availability, network, and performance events.

\- Severity mapping and event processing.



\### Event Correlation

\- Duplicate event detection using SHA-256 fingerprints.

\- Configurable duplicate detection window.

\- Correlation of related events across monitoring sources.

\- Incident priority escalation.

\- Automatic incident resolution following recovery events.



\### Incident Management

\- Automatic incident creation.

\- Incident lifecycle and status transitions.

\- Persistent incident records.

\- Incident correlation and recovery handling.



\### SMAX Synchronization

\- Outbound incident synchronization through an API client.

\- Configurable synchronization retry attempts.

\- Duplicate synchronization handling.

\- Failure tracking and reconciliation status.

\- Local SMAX API simulator for integration testing.



\### Audit Logging

\- Event processing audit records.

\- Incident creation, correlation, escalation, and resolution history.

\- SMAX synchronization audit records.

\- Success, failure, and reconciliation outcomes.



\### Reliability and Security

\- Database transaction handling and rollback.

\- Stale event recovery.

\- API key authentication.

\- Role-based access control.

\- Structured application logging.

\- Isolated test database.



\## Technology Stack



| Technology | Purpose |

|---|---|

| Python | Application logic |

| FastAPI | REST API |

| SQLAlchemy | Database ORM |

| SQLite | Persistent local storage |

| Requests | HTTP integration client |

| Pytest | Automated testing |

| Uvicorn | ASGI server |


## API Documentation

The integration engine exposes its REST API through FastAPI and Swagger UI.

![Swagger API Documentation](docs/screenshots/swagger-api.png)




## End-to-End Integration Demo

The project includes a runnable demonstration of the complete monitoring-to-incident workflow.

### Demonstrated Workflow

1. **OpsBridge:** Simulates a critical server failure (`SERVER_DOWN`).
2. **Event Ingestion:** Sends the monitoring event to the FastAPI integration engine.
3. **Event Processing:** Normalizes and processes the event.
4. **Incident Management:** Creates a local incident with CRITICAL priority.
5. **SMAX Synchronization:** Sends the incident to the local SMAX API simulator.
6. **Verification:** Confirms that the local incident and simulated SMAX record match.
7. **Audit Logging:** Displays the integration audit history.

### Running the Demo

Start the application in a PowerShell terminal:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open a second terminal, activate the project's virtual environment, and run:

```powershell
python -m app.simulator.demo
```

The demo generates a unique monitoring node for each execution and verifies the resulting event, incident, synchronization status, and audit records.

### Successful Execution

The demonstration verifies:

- Event successfully processed.
- Local incident successfully created.
- CRITICAL incident priority.
- Incident linked to its monitoring event.
- Successful SMAX synchronization.
- Simulated SMAX record successfully verified.
- Integration audit history recorded.

All seven verification checks passed in the latest demonstration run.

![Successful end-to-end integration demo](docs/screenshots/integration-demo.png)

### Simulation Scope

This project uses a local SMAX API simulator to demonstrate outbound incident synchronization. It is an educational integration lab and is not connected to a live OpenText SMAX 26.2 environment. Native SMAX API compatibility and production deployment require separate validation.




\## Project Structure



```text

opentext-itom-itsm-lab/

│

├── app/

│   ├── api/              # REST API endpoints

│   ├── integration/      # Event processing and SMAX integration

│   ├── simulator/        # OpsBridge, NNMi and SMAX simulators

│   ├── config.py         # Application configuration

│   ├── database.py       # Database configuration

│   ├── models.py         # SQLAlchemy models

│   ├── security.py       # Authentication and authorization

│   └── main.py           # FastAPI application

│

├── .env.example

├── .gitignore

└── README.md

```



\## Getting Started



\### 1. Clone the repository



```bash

git clone https://github.com/chediziadi/opentext-itom-itsm-lab.git

cd opentext-itom-itsm-lab

```



\### 2. Create a virtual environment



Windows PowerShell:



```powershell

python -m venv venv

.\\venv\\Scripts\\Activate.ps1

```



\### 3. Install dependencies



```powershell

python -m pip install fastapi uvicorn sqlalchemy requests python-dotenv pytest

```



\### 4. Configure environment variables



Create a local `.env` file:



```powershell

Copy-Item .env.example .env

```



Edit `.env` and replace the placeholder API keys with your own secure values.



Never commit `.env` or expose API keys publicly.



\### 5. Start the application



```powershell

python -m uvicorn app.main:app --reload

```



The API should be accessible at:



\- API: http://127.0.0.1:8000

\- Swagger documentation: http://127.0.0.1:8000/docs



\## Testing



The project uses Pytest.


### Test Coverage

The project includes 27 automated tests covering:

- OpsBridge and NNMi event processing.
- Cross-source event correlation.
- Duplicate event detection.
- Incident creation, escalation, and recovery.
- SMAX synchronization and retry handling.
- Audit logging.
- Transaction rollback and failure handling.
- API integration workflows.

All 27 tests passed in the latest verified test run.



Some integration tests communicate with a separate local integration server and SMAX simulator.



Start the isolated integration server in a separate PowerShell terminal:



```powershell

$env:DATABASE\_URL = "sqlite:///./integration\_test\_itom\_itsm\_lab.db"

$env:INTEGRATION\_API\_URL = "http://127.0.0.1:8001"

$env:SMAX\_API\_URL = "http://127.0.0.1:8001/smax"



.\\venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

```



In another terminal, configure the test environment:



```powershell

$env:INTEGRATION\_API\_URL = "http://127.0.0.1:8001"

$env:SMAX\_API\_URL = "http://127.0.0.1:8001/smax"

```



Run the test suite:



```powershell

.\\venv\\Scripts\\python.exe -m pytest app\\simulator\\ -v

```



The test database is isolated from the application's normal database.



\## Important Limitations



This repository is an educational simulation, not a production OpenText integration.



\- OpsBridge and NNMi are represented by local simulators.

\- SMAX is represented by a local API simulator.

\- The SMAX payload and API contract have not been verified against a real SMAX 26.2 environment.

\- The SMAX simulator stores its incidents in memory and resets when the application restarts.

\- Real OpenText credentials, endpoints, and platform connectivity are not included.



The project demonstrates integration concepts and engineering practices without requiring access to a production OpenText environment.



\## Author



\*\*Chedi Ziadi\*\*



GitHub: \[@chediziadi](https://github.com/chediziadi)



Repository: \[opentext-itom-itsm-lab](https://github.com/chediziadi/opentext-itom-itsm-lab)
