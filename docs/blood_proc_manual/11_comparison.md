# Compared with Rust, part by part

**All that the Rust `hero_proc` does for a Hero is there. What was left out on purpose stands at the end.**

"Compared" is: the same work given to both programs, and the answers put side by side by `compatibility_test/run.sh`. "Tested" is: tried with ours alone or in a container.

## Services

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Start, stop, restart, kill, order by `requires`, `after`, `wants`, `conflicts` | yes | yes | compared |
| Start again after a fall, with attempts and longer waits | yes | yes | compared |
| Health checks: port, HTTP, socket | yes | yes | compared |
| Secrets from `hero_router` | yes | yes | tested |
| Restart with handover of the sockets | yes | yes | tested |
| Why it does not start, tree, processes, builds | yes | yes | compared |
| Stop all, at a shutdown | what is needed may stop before who needs it | who needs it stops first | tested |

## Jobs, runs and schedules

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Interpreters, variables, inputs, time limit, attempts, `--at` | yes | yes | compared |
| Order inside a run, side by side, retry what failed | yes | yes | compared |
| Schedules by clock and interval, with time zones | yes | yes | compared; the words of a wrong cron line differ |
| Limits: 2,000 unfinished jobs, 2,000 kept | yes | yes | tested |
| A job that outlives a crash of its supervisor | stays "running" for ever | watched until it ends | tested |
| A script with inputs and letters such as é | the letters are damaged | right | compared |

<!-- mdbooklet:page-break -->

## Logs

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Lines by job, service, run, level, text and time | yes | yes | compared |
| The same files on the disk | yes | yes | tested, on a copy of real data |
| Live, for a job, a service or all | yes | yes | compared |
| A copy of each line to `hero_logger` | yes; an error arrives there as `critical` | yes; it arrives as `error` | tested in a container |
| The same line twice within a second | shown once, when asked by job | shown twice | compared |
| A filter | looks at the newest 10,000 lines only | looks at all | compared |

## Terminals

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Open, attach, write, read again by number, resize, one writer, take over | yes | yes | compared |
| Rights for who comes from outside | rules that cannot be read count as no rules | they keep out everybody but this box | compared; the wrong rules only tested |
| Close when nobody looks (`idle_close_after_ms`) | ignored | done | tested |
| Terminals by name: split, screen as text, wait for a text | yes | yes | compared |

## Other machines

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Commands, copies, tunnels, keys and known hosts over ssh | built in | with `ssh` and `sftp` of the box | compared, with a machine in a container |
| Jobs at another node, through `hero_router` | yes | yes | tested, with this Hero as the other node |
| A far job over ssh while the supervisor is replaced | | runs on | tested |

## The supervisor itself

| Feature | Rust | Blood | How we know |
|---|---|---|---|
| Upgrade in place | yes | yes | tested, also from the one to the other |
| Reboot, shutdown, wipe | yes | yes | tested |
| Units for `systemd` | yes | yes | started by `systemd` in a container, with the services of a real Hero |
| Notices to the admins | yes | yes | the texts are tested, not that they arrive |
| Usage of machine, services and jobs | threads are counted as processes | processes are counted | compared |
| Command line | yes | all but `tui` | compared: 86 commands |
| Screens | yes, some editors lose fields | yes, nothing is lost | tested by clicking |

## The comparison in numbers

| Part | Cases | Differ |
|---|---|---|
| jobs | 25 | 0 |
| runs | 29 | 0 |
| services | 11 | 0 |
| logs | 55 | 0 |
| streams | 3 | 0 |
| pty | 58 | 0 |
| terminal | 56 | 0 |
| ssh | 71 | 0 |
| commands | 86 | 0 |
| HTTP on its own socket | 30 | 0 |

Numbers, times and pids are left out of a comparison, for they differ by nature. Three differences are known and are not counted: the code for a sid that cannot exist (-32002, in Rust -32603), the words for a program that is not there, and a script elsewhere that reads its input: it finds nothing and goes on, in Rust it waits for ever.

## Other small differences

- A follower of a terminal begins at the end of the output.
- After a stop, the last output of a far job can be missing.
- A stop by the time limit has other words for a job over ssh.
- A folder copy that is broken off leaves no half files. A path with a line end cannot be copied.
- `service_start_all` leaves alone what runs already. Rust starts it again.

## Left out on purpose

- `tui`: the screens take its place.
- `--public`, a port in the network. A caller there can only `ping`, and `hero_router` is the door.
- Live streams on `rpc.sock`. The calls are there; the streams come through `hero_router`.
- `--db-path`, and `--socket` for the server.
- Converting databases from before December 2026.
