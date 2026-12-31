Blood Proc implements the full `hero_proc` contract across six OSchema domains (`services/hero_proc/oschemas/`). The pages that follow are generated directly from the `.oschema` source files at build time so every root object, shared struct, enum, and RPC method stays strictly synchronized with the binary contract.

| Domain | Scope |
|---|---|
| `jobs` | Services, processes, one-shot jobs, multi-job runs, cron/interval schedules, and lifecycle actions |
| `logs` | Centralized log query, full-text search, tailing, counting, pruning, and live SSE streams |
| `pty` | Remote multi-viewer PTY sessions with writer leases, resize synchronization, and ring buffers |
| `ssh` | Managed SSH keys, trusted known hosts, remote command execution, SFTP file copy, and tunnels |
| `terminal` | Named persistent shell sessions, pane splitting, screen scraping, and pattern waiting (legacy) |
| `system` | Supervisor health, machine CPU/memory/disk telemetry, process tree, in-place upgrade, and wipe |

!!oschemas path:../../services/hero_proc/oschemas order:jobs,logs,pty,ssh,terminal,system name:'OSchema Reference'
