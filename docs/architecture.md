Integration Lab Architecture



Overview



This project simulates an ITOM-to-ITSM integration workflow. Monitoring events from OpsBridge and NNMi are received by a FastAPI integration engine, normalized, processed, correlated, and converted into incidents. The integration engine then attempts to synchronize eligible incidents with a simulated SMAX API.



Architecture Diagram



flowchart TD

    A["OpsBridge Simulator"] --> C["FastAPI Integration Engine"]

    B["NNMi Simulator"] --> C



    C --> D["Event API"]

    D --> E["Event Normalizer"]

    E --> F["Event Processor"]



    F --> G["Event Correlation"]

    G --> H[("SQLite Database")]



    F --> I["Incident Management"]

    I --> H



    I --> J["SMAX Sync Service"]

    J --> K["SMAX API Client"]

    K --> L["Local SMAX Simulator"]



    F --> M["Audit Logging"]

    J --> M

    M --> H



Main Components



Component



Responsibility



OpsBridge Simulator



Generates server availability and performance events.



NNMi Simulator



Generates network availability events.



FastAPI Integration Engine



Receives and exposes integration endpoints.



Event Normalizer



Validates and standardizes incoming events.



Event Processor



Processes events and manages their lifecycle.



Event Correlation



Groups related monitoring events into incidents.



Incident Management



Creates, updates, escalates, and resolves incidents.



SQLite Database



Stores events, incidents, synchronization states, and audit records.



SMAX Sync Service



Manages outbound incident synchronization and retries.



SMAX API Client



Sends incident payloads to the configured API endpoint.



Local SMAX Simulator



Emulates a simplified SMAX incident API for testing.



Audit Logging



Records integration actions and outcomes.



Important Scope



This is an educational integration simulation, not a production OpenText deployment.



The OpsBridge and NNMi components are local simulators. The SMAX component is also a local simulator; its API contract and incident payload have not been verified against a real OpenText SMAX 26.2 environment.
