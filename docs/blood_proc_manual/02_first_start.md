# First start

**It is safe to try beside the Rust one: it has another name, another socket and another folder.**

## Build it

You need Linux or macOS, `git`, and a checkout of the shared libraries `blood_lib` next to this one. Blood itself must have version 0.0.28; `make setup` installs what is missing.

```bash
make setup        # looks for Blood, the libraries and the tools, and installs what is missing
make build        # target/hproc, for debug
make test         # the unit tests: they need no running service
```

`make install` builds it optimized and puts it in `~/hero/bin`. For work on other machines the box also needs `ssh`, `sftp` and `ssh-keygen` (package `openssh-client`).

## Start it

```bash
target/hproc --server      # here, in the foreground. Ctrl-C ends it, and all that it runs
```

It says one line when it is ready:

```text
blood_proc: serving on /home/you/hero/var/sockets/local/blood_proc/rpc_bin.sock (199 methods)
```

After `make install`, `hproc --start` gives it to the `hero_proc` that runs on the box, and `hproc --stop` ends it. So the Rust program keeps the Blood one running, as it does any service.

> Never give the program file the name `hero_proc` to try something. Under that name it takes the socket, the database and the logs of the Rust program. See [In the place of the Rust one](10_in_place_of_rust.md).

## Is it there?

```bash
hproc system ping
```

```text
blood_proc daemon is running
```

There are [commands](04_commands.md) for the daily work. Programs call its methods. The examples in this book do that with `hrouter call`, from the router in Blood: service, domain, method, and the parameters as JSON.

```bash
hrouter call blood_proc system ping '{}'
```

```text
true
```

```bash
hrouter call blood_proc system info '{}'
```

This gives the version, the commit, the pid, the start time and the path of the program.

## Where its things are

| What | Where |
|---|---|
| Socket | `~/hero/var/sockets/local/blood_proc/rpc_bin.sock` |
| The same calls as JSON over HTTP | `rpc.sock` beside it, for older programs |
| Services, jobs, runs, schedules, keys | `~/hero/var/blood_proc/blood_proc.sqlite` |
| Logs | `~/hero/var/blood_proc/logs/`, a folder for each source, a file for each day |
| Files with pids of `singleton` processes | `~/hero/var/blood_proc/proc/` |
| Keys and known hosts, for `ssh` | `~/hero/var/blood_proc/ssh/` |

`PATH_VAR` in its environment moves `~/hero/var`.
