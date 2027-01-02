# Recipes

**Each of these was run against the app of 30 December 2026. The answers are shortened.**

They use the methods, as a program does. By hand the [commands](04_commands.md) are shorter.

## Keep a program running

First say what the service is, then start it.

```bash
hrouter call blood_proc jobs service_set '{"data":{
  "name":"weather", "status":"start", "restart":"always", "class":"user",
  "processes":[{"name":"weather", "interpreter":"bash", "is_process":true,
                "script":"while true; do echo tick; sleep 1; done"}]}}'

hrouter call blood_proc jobs service_start  '{"sid":"weather"}'
hrouter call blood_proc jobs service_status '{"sid":"weather"}'
```

```json
{"error":"","exit_code":0,"name":"weather","restarts":0,"state":"running"}
```

`is_process` says that it must not end: then every end is a fault, also with exit code 0. To have it started again, give the process a `retry_policy`; `restart` alone does not do it.

```json
"retry_policy": {"max_attempts":10, "delay_ms":1000, "backoff":true,
                 "stability_period_ms":30000, "start_timeout_ms":30000}
```

## Look at it, stop it, take it away

| You want | Method |
|---|---|
| its last lines | `service_logs` with `{"req":{"sid":"weather","lines":20}}` |
| all about it: processes, builds, what it needs | `service_status_full` |
| why it does not start | `service_why_blocked` |
| who needs it and runs | `service_running_dependents` |
| stop it, and first all that need it | `service_stop` |
| stop only this one | `service_stop_one` |
| away with it, its jobs and its logs | `service_delete` |

These take `{"sid":"weather"}`: the sid of a service is its name. After a `service_stop` it stays stopped, also when the supervisor starts anew.

## Run something once

```bash
hrouter call blood_proc jobs job_create '{"req":{
  "spec":{"name":"greet","interpreter":"bash","script":"echo hello {{who}}"},
  "inputs":"{\"who\":\"world\"}"}}'
```

The answer is the sid of the job, such as `"00j0"`. With it you wait, and read:

```bash
hrouter call blood_proc jobs job_wait '{"req":{"sid":"00j0","timeout_ms":5000}}'
hrouter call blood_proc jobs job_logs '{"req":{"sid":"00j0"}}'
```

```json
[{"line":"hello world","stream":"stdout","timestamp_ms":1798654006000}]
```

`{{who}}` is filled in from `inputs`. The script also gets each input as a variable, here `HERO_INPUT_WHO`. With `run_at` in the request the job waits until that second.

## Several jobs, in order

```bash
hrouter call blood_proc jobs run_quick_submit '{"spec":{
  "name":"release", "max_concurrency":2, "jobs":[
    {"name":"build","interpreter":"bash","script":"echo built"},
    {"name":"check","interpreter":"bash","script":"echo checked",
     "depends_on":[{"job":"build","dep_type":"requires"}]}]}}'
```

`requires` waits until the other one went well, and cancels this job when it did not. `after` only waits until it is over. `run_status`, `run_logs` and `run_retry_failed` take the sid that comes back.

## Every night at three

```bash
hrouter call blood_proc jobs schedule_set '{"data":{
  "name":"nightly", "enabled":true, "policy":{"cron":"0 3 * * *"},
  "job":{"name":"nightly","interpreter":"bash","script":"echo night"}}}'

hrouter call blood_proc jobs schedule_next '{"req":{"sid":"nightly","count":2}}'
```

The answer is the next two times, in seconds since 1970. `cron_check` says whether a line is right before you save it. A time that passed while the supervisor was down is not caught up.

## Find a line in the logs

```bash
hrouter call blood_proc logs log_find_content '{"filter":{
  "service":"weather", "contains":"error", "limit":20}}'
```

`log_find` gives the same lines with their time, level and job. The levels go from `debug` over `info`, `notice`, `warning` and `critical` to `error`.

## A terminal that stays

```bash
hrouter call blood_proc terminal terminal_create '{"req":{"name":"work"}}'
hrouter call blood_proc terminal terminal_write  '{"req":{"name":"work","text":"echo $((6*7))","enter":true}}'
hrouter call blood_proc terminal terminal_wait   '{"req":{"name":"work","pattern":"42"}}'
hrouter call blood_proc terminal terminal_kill   '{"req":{"name":"work"}}'
```

`terminal_wait` comes back as soon as the text stands on the screen, or after its time. That makes a terminal usable for a program or an agent.

## A service without a shell

A script that is nothing but `exec /path/app 'an argument'` is started directly, without bash. Our services are registered that way, so they also run in a container that has no shell. Anything that a shell has to understand, such as `$HOME`, `>` or `;`, still goes to the shell.
