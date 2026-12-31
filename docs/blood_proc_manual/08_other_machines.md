# Work on other machines

**A job elsewhere is a job like any other: a log, a time limit, retries and an exit code.**

<!-- mdbooklet:image width="100%" align="center" caption="Figure 13: Remote job execution over SSH using Blood Proc's isolated key and known-hosts store." -->
![A job on another box, over ssh](svg/05_remote.svg)

Give a job a `target`, or use the short methods of the domain `ssh`. The program calls the `ssh` and `sftp` of the box, and hides nothing behind them: it reads no `~/.ssh`, uses no agent, and gives them only its own key and its own list of known hosts.

These examples need a machine that you may log in to. The names are invented; the methods are compared with the Rust program by `compatibility_test/ssh.py`, against a container.

## Set it up once

```bash
hrouter call blood_proc ssh ssh_key_ensure '{"req":{}}'
hrouter call blood_proc ssh ssh_key_authorize '{"req":{
  "host":"box.example","user":"ann","password":"..."}}'
hrouter call blood_proc ssh ssh_test '{"req":{"host":"box.example","user":"ann"}}'
```

The first makes a key when there is none. The second logs in once with the password, puts the public key there, and checks that the key works. The password is not stored. It does stand in the history of your shell, so for a real one use a program or a window.

Who is not named is `root`, at port 22.

## Run a command

```bash
hrouter call blood_proc ssh ssh_run '{"req":{
  "host":"box.example","user":"ann","cmd":["df","-h","/"]}}'
```

Each word of `cmd` arrives as it is; no shell looks at it. The answer has `stdout`, `stderr` and `exit_code`. Is `done` still false after 25 seconds, then ask on with `ssh_run_result`. Code 124 means that the time was over, 255 that the connection failed.

`ssh_exec` runs a whole script and gives back a job, for work that takes long.

## Copy files

```bash
hrouter call blood_proc ssh ssh_copy '{"req":{
  "host":"box.example","user":"ann","mode":"upload",
  "local_path":"/srv/site","remote_path":"site","recursive":true}}'
```

`download` goes the other way.

## Hold a tunnel open

```bash
hrouter call blood_proc ssh ssh_tunnel_open '{"req":{
  "name":"database","host":"box.example","user":"ann","mode":"local",
  "bind_port":15432,"dest_port":5432}}'
```

Now port 15432 here is port 5432 over there. It connects again when the line drops. With `health_path` it also asks an address through the tunnel every ten seconds, and three misses connect it anew. `ssh_tunnel_close` takes the name.

## The other way: a node

With `"target":{"kind":"router","node":"..."}` the job goes to the supervisor of another Hero, by way of `hero_router`. That Hero must have given your router admin rights. Its lines come live, and a stop is passed on. This was tested with this Hero as the other node, not between two machines.

## What does not travel

- The secrets and the environment of this box. Only what the job itself says goes along.
- Services. Their processes always run here.
- `singleton`, `kill_other` and `health_checks`: they are about processes of this box, so a job elsewhere with one of these is refused.
