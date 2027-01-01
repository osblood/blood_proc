# The methods

**199 methods in 6 domains, the same as those of the Rust app: 194 give an answer, 5 are live streams.**

The contract is in `services/hero_proc/oschemas`, a copy of the one of `hero_proc`. The types, the client and the list of methods are made from it. Names, parameters and method ids are the same, so a program that can talk to one can talk to the other. Full auto-generated SVG diagrams for all six domains appear in the **OSchema Reference** chapter at the end of this manual.

| Domain | Methods | What for |
|---|---|---|
| `jobs` | 123 | services, jobs, runs, schedules |
| `ssh` | 18 | keys, known hosts, commands, copies and tunnels on other machines |
| `terminal` | 18 | terminals with a name. The contract calls this domain old; new work goes to `pty` |
| `pty` | 15 | terminals for programs far away: numbered output, one writer at a time |
| `system` | 14 | the supervisor itself, and what the machine uses |
| `logs` | 11 | find, write, count and delete lines |

## jobs

74 methods do something, and 49 are for the rows themselves.

| About | The most used |
|---|---|
| Services | `service_start`, `service_stop`, `service_restart`, `service_restart_handover`, `service_kill`, `service_wait`, `service_status`, `service_status_all`, `service_tree` |
| Jobs | `job_create`, `job_wait`, `job_logs`, `job_stop`, `job_restart`, `job_query`, `job_why_waiting`, `job_graph` |
| Runs | `run_quick_submit`, `run_status`, `run_logs`, `run_stop`, `run_retry_failed`, `run_job_add`, `run_export_prompt` |
| Schedules | `schedule_enable`, `schedule_disable`, `schedule_trigger`, `schedule_next`, `cron_check` |
| Rows | for services, jobs, their stats, runs and schedules: `_get`, `_set`, `_delete`, `_exists`, `_list`, `_list_full`, `_find`, `_page`, `_page_full` |
| All rows | `export` and `seed` write and read a folder. `plan` and `apply` always refuse, as in Rust |

Eight of the 74 are old names for the same thing, such as `services_start_all`.

## What a process can say of itself

A service, a job and a schedule all hold an `ExecSpec`:

| Field | What it does |
|---|---|
| `script`, `interpreter` | what to run, and by whom: `bash`, `sh`, `python3`, `bun`, `node`, `nushell`; `exec` is a program with its words; `ai` is a question for `hagent` |
| `dir`, `env`, `env_defaults` | the folder and the variables |
| `timeout_ms` | it is ended after this time. 0 is no limit |
| `stop_signal`, `stop_timeout_ms` | how it is asked to stop, and when it is forced |
| `retry_policy` | how often it is tried, and how long in between |
| `health_checks` | a port, an address or a socket that must answer |
| `singleton` | a new one ends the one before |
| `kill_other` | which ports, programs and sockets are cleared first |
| `depends_on` | the jobs of the same run that go first |
| `tty` | it gets a terminal |
| `target` | here, over `ssh`, or at another node by `router` |

### A job that asks an AI

With the interpreter `ai` the script is a question, and the app `hagent` (`blood_agent`) answers it. The answer is the output of the job. Keys, rights and costs stay with `hagent`.

```bash
hproc job submit greet --interpreter ai --exec "Give one friendly sentence to begin the day."
```

| Option | Field in `ai` | What it does |
|---|---|---|
| none | `mode: "chat"` | a model answers, without tools |
| `--aiconfig fast` | `aiconfig` | which model, by its name in `hero_router`. Without it `pro` |
| `--persona Kim` | `persona` | this employee of `hagent` does it, with its own model and rights |
| `--agent` | `mode: "agent"` | an employee looks in `dir`, a Git repository, and changes nothing |
| `--yolo` | `approval: "yolo"` | it also changes files there. What leaves the folder still asks a person |

Before January 2027 this was `herox`, of the Rust `hero_agent`. The names of its models and colleagues are not read any more.

## The live streams

| Stream | Tells |
|---|---|
| `log_stream` | each new line, of one service, one job or all |
| `log_stream_job` | each line of one job, and that it is over |
| `pty_subscribe` | the output of a terminal, its size, who writes |
| `terminal_tail` | the output of a terminal by name |
| `wipe_all_stream` | what a wipe does |

## The other domains, in one line each

- `system`: `ping`, `info`, `stats`, `performance`, `job_counts`, `state`, `process_tree`, `upgrade`, `prepare_restart`, `reboot`, `shutdown`. `wipe_all` ends all and deletes all but the router.
- `logs`: `log_find`, `log_find_content`, `log_tail`, `log_count`, `log_sources`, `log_insert`, `log_delete`.
- `ssh`: `ssh_key_generate`, `ssh_key_import`, `ssh_key_authorize`, `ssh_test`, `ssh_run`, `ssh_exec`, `ssh_copy`, `ssh_tunnel_open`, `ssh_known_host_list`.
- `pty`: `pty_open`, `pty_attach`, `pty_write`, `pty_read`, `pty_takeover`, `pty_close`.
