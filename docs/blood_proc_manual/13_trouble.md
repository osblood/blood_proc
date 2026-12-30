# When it does not work

**Ask the service first why it does not start: it mostly knows.**

| What you see | What it is | What to do |
|---|---|---|
| `service 'x' not found` | no service of that name. Blood Proc and `hero_proc` each have their own list | `service_list`; look at which of the two you ask |
| `declares secret 'KEY', which is not set` | the router does not have it | `lab secrets set KEY`, then start again |
| `unknown dependency_names` | it needs a service that is not there | save that one first |
| `service processes run locally` | a service with a `target` | make it a job or a run |
| `is one-shot (is_process = false)` | a service runs only what stays | set `is_process`, or make it a job |
| A service is `failed` and stays so | its attempts are used up | `service_logs`, repair it, `service_start` |
| It is never started again | it has no `retry_policy` | give its process one |
| A job stays `pending` | it waits for a time or another job | `job_why_waiting` |
| `unfinished job limit reached` | 2,000 jobs wait or run | stop or delete some |
| `only this box itself and the administrators ... may call` | you come from outside, without an admin grant | ask an admin of that Hero for one |
| `host key for ... changed` | the machine was made anew, or it is another one | find out which. Then `ssh_known_host_delete` |
| `ssh is not installed on this box` | | install `openssh-client` |
| The socket is there as a file, and nobody answers | the program ended hard | start it: it clears its own old socket |

## Where to look

```bash
hrouter call blood_proc jobs service_why_blocked '{"sid":"weather"}'
hrouter call blood_proc jobs service_status_full '{"sid":"weather"}'
hrouter call blood_proc jobs service_logs '{"req":{"sid":"weather","lines":50}}'
hrouter call blood_proc system state '{}'
```

What the supervisor itself says goes to its error output: in the terminal with `hproc --server`, and with `hproc --logs` when it was started with `--start`.

## After a crash of the supervisor

Services that ran on are ended and started anew, because nobody hears them any more. A job that is done once is not run twice: it is watched until it ends, and its row says that its exit code is not known.

## What not to do

`system.wipe_all` ends every job and deletes services, jobs, runs, schedules and logs. Only the router stays. There is no way back.
