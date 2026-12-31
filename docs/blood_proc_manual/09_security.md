# Security

**Whoever may call it can run any program under your account. So hardly anybody may.**

## Who may call

| Who | May |
|---|---|
| Programs of this Hero | everything |
| Admins of this Hero, through the router | everything, but terminals have rules of their own |
| Everybody else | only `system.ping` |

Who somebody is comes from the session that `hero_router` gives. An admin is somebody whose key has an admin grant there. The program opens no network port. Its socket is open to the account it runs under, and to the group of that account.

## Terminals

An admin from outside may use his own terminals and no others. This box may use all. Two secrets in the router change that:

| Secret | Says |
|---|---|
| `HERO_PROC_PTY_ACL` | who may `open`, `list`, `view`, `write`, `takeover`, `signal` or `close`, and which sessions |
| `HERO_PROC_PTY_POLICY` | which programs, folders and variables somebody from outside may use |

Without the second one that is: the login shells of the box, folders in the home, and the variables `LANG` and `LC_...`. Can the rules not be read, then nobody but this box gets in, or the last known rules hold.

## Secrets

- `hero_router` keeps them. Blood Proc asks for those that a service declares, at each start, and gives them to that process only.
- They never go to another machine.
- `run_export_prompt`, which makes a text of a run for a model, takes known secrets and what looks like one out of it. Look at the text yourself before you give it away: no filter finds everything.
- Notices never quote what a process printed.
- The logs do keep what a program prints. A program that prints its password has it in the log.

## SSH

- The first time, the key that a machine shows is written down. When it shows another one later, it is refused until you say `ssh_known_host_delete`.
- A private key never comes out of the API. A passphrase is used once, at the import.
- Private keys are **not encrypted** on the disk. They are in the database, and those in use also in `ssh/`, in files that only the account can read.

> **Open point, 30 December 2026.** The database file itself is made with the normal rights of the account, often readable for others on the machine; the Rust program makes it `0600`. Until that is changed, close the folder yourself before you store a key: `chmod 700 ~/hero/var/blood_proc`.

## Who asked

Who asks for a service to stop, start or restart is in the log, under `proc.asked`: see [When it does not work](13_trouble.md). The number of the process comes from the kernel, so a caller cannot give another one's. The command is what that process says of itself.
