# Local lab inventory review

Priority reflects declared lab metadata. Confirm service identity and actual reachability.

| Priority | Endpoint | Status | Next validation |
| --- | --- | --- | --- |
| high | 10.10.5.2 / tcp / 8443 | configuration_changed | Reconcile declared settings with trusted owner evidence and the intended lab boundary. |
| high | 10.10.5.3 / tcp / 8000 | unexpected | Confirm ownership and remove or restrict an unapproved listener. |
| low | 127.0.0.1 / tcp / 8000 | missing | Check snapshot completeness and verify whether the approved service should be present. |
