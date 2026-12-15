# Mainboard bench evidence

Captured during the November 19-20, 2026 mainboard session. See the
[results and limitations](../mainboard_network_test/BENCH_RESULTS.md) and the
[team test guide](../TEAM_TEST_GUIDE.md) before interpreting these files.

The files in `session-mainboard/` and `v4-unlocked/` are byte-for-byte copies
of the local captures. `.log` suffixes were renamed to `.txt` so the repository's
general log ignore rule does not hide the evidence. No failed test was edited
into a pass. `SHA256SUMS.txt` records file hashes for these copies.

| Evidence | Meaning |
| --- | --- |
| [Initial serial capture](session-mainboard/serial-after-button.txt) | Minimal firmware startup, bidirectional commands, software restart |
| [Initial programming log](session-mainboard/flash.txt) | Four image writes and hash verification |
| [v2 network tests](session-mainboard/network-results.json) | Wi-Fi-only data tests and 90.56-second soak passed |
| [v2 BLE failure](session-mainboard/ble-enable.txt) | Recorded coexistence abort, fixed before the v3 BLE tests |
| [v3 network tests](session-mainboard/network-v3-results.json) | All payload tests passed; soak FAILED after a POWER_ON event |
| [v3 BLE tests](session-mainboard/ble-v3-results.json) | 40 exact BLE echoes and 10 concurrent Wi-Fi queries passed |
| [Follow-up stability](session-mainboard/stability-v3-results.json) | No-touch 180.234-second observation passed, 288 samples |
| [Serial stability](session-mainboard/serial-stability-v3.txt) | Continuous serial heartbeat observation |
| [USB/power snapshots](session-mainboard/board-events.jsonl) | USB removal, readback changes, and reset snapshots |
| [Raw hotspot recovery](session-mainboard/hotspot-recovery-results.json) | Serial rejoin captured; host checker timed out at old DHCP address |
| [Recovery follow-up](session-mainboard/hotspot-recovery-verified.json) | Separate successful verification at the new DHCP address |
| [Lifecycle](session-mainboard/lifecycle-v3-results.json) | Serial reconnect and software reset/rejoin passed |
| [v4 programming](v4-unlocked/flash.txt) | Unlocked firmware application write and hash verification |
| [v4 status](v4-unlocked/status.json) | `bssid_locked: false`, Wi-Fi connected, motor commands low |

The `backup*.txt` files document failed/interrupted backup attempts. They are
not backup images. No complete original Flash backup was obtained; the user
confirmed that this was a new board with no firmware to preserve.

Build logs contain original machine paths, which are historical provenance,
not setup instructions for a teammate. JSON MAC/IP values identify the tested
board and network at that time; they must not be hard-coded for another board.
Passwords, credential headers, compiled firmware, dependency installations,
and machine-specific scripts containing credentials are excluded.

Current checked-in source is v4 plus portable host-runner options added for
handoff. Historical v2/v3 measurements are not claimed to be full v4 reruns.
