# Benchmark fixes

- Protocol-aware conversation aggregation: INFORM and QUERY completion, grouped CFP completion through delivered decisions (all-refuse is valid); historical per-recipient CFP IDs cannot establish complete auctions. Message matching uses sender, receiver, performative, message ID and conversation ID; negative durations excluded. Throughput window starts at first send and ends at last observed send/receive, not first receive. This changes comparability with old reports.
- SPADE: per-agent RNG, one START per agent, receive timeout, explicit conversation IDs on replies, isolated CFP state and shared auction ID. Unfinished auctions are retained until shutdown; no per-auction expiration yet.
- Shared run-local readiness directory for SPADE containers on one Docker host. Startup retries bounded and asynchronous; coordinator waits for every marker before dispatching START. Does not support a multi-host filesystem without shared storage.
- PROSODY/Tigase and SPADE nofile=65536; balanced partition includes remainder. Run timeout configurable with MAS_RUN_TIMEOUT (1800s default). Initialization barrier default 600s. Run status QUIESCENT_UNVERIFIED explicitly does not certify completion; the idle-log shutdown heuristic remains. Full drain/STOP protocol not yet implemented.
- Experiment Git metadata captured before build; analysis Git commit remains separate in report. Unknown Git metadata when archive has no .git. CSV seeds are exact decimal strings on disk; import as text in Excel (CSV cannot encode cell types).
- RTT parser retains earliest matching timestamps and skips malformed ISO timestamps. Existing RTT calculation covers response leg, not entire CFP auction.
- No version pins or module changes made without validated deployment versions. No Docker integration tests run (Docker unavailable in analysis environment). Other platform agent implementations not modified. Source ZIP did not include lib/jade.jar; restore original external dependency for JADE/Jason.

## Validation
28 process_res tests passed, including a new regression for complete/incomplete QUERY and out-of-order logs. Python compilation and bash syntax checks passed. Compose generator smoke test for PROSODY with 10 agents/3 containers performed. Run new small-scale integration tests before production benchmarks.
