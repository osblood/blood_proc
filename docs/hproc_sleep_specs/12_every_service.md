# Every service

What each one does when nobody calls, read in its code on 2 January 2027. It says what each must do before it may sleep.

![What each service needs before it can sleep](svg/groups.svg)

## Always up

| Service | Its reason |
|---|---|
| `hproc`, `hrouter` | Core |
| `hproxy` | Front door for the web, and its certificates |
| `hmycelium`, `hmycelium_edge`, `hmycelium_supernode` | Network: others come in through it |
| `hledger`, and its apps | Members need its votes, and the apps follow each block. Its own keeper would start it again |
| `hvideoconf` | Others call in over the network |
| The door for Redis of `hdb` | It listens on a port |

## Sleeps as it is

These need only the new library.

| Service | |
|---|---|
| `hlab`, `hdb`, `hindex`, `hcode`, `hdocs` | No work of their own. Their jobs run in `hproc`, and go on |
| `hindex` | Brings its last documents to the disk at a stop, and may need more than 10 seconds for that |
| `hbiz` | Sends its last rows first: see *Rows in Foundry* |

On the Heroes of the ledger, `hdb` and `hindex` are set to **Always up** by hand, before this comes there. The old programs there must not find them gone.

## Sleeps when its work is done

They say `busy` while this is so.

| Service | Busy when |
|---|---|
| `hagent` | A task, a command or a trial waits or runs, a clock that it keeps itself is set, or a shadow mailbox is on |
| `haibroker` | An answer streams, or its log is not written |
| `hembed` | A model is being fetched, or use is not counted yet |
| `hpub` | A book is made or waits. For the next refresh it says `wake_at` |
| `hsal` | An operation runs, somebody watches a folder, or it keeps tunnels. Its picture of the machine every 2 seconds then has gaps, and the window says so |
| `hboard` | A timer on a board runs |
| `hplanner` | Something for another Hero is not sent. For the next try it says `wake_at` |
| `hoffice`, `hfinder`, `hvector`, `hcad`, `hphoto`, `hfilm`, the video director | A document is open. Until open work is on disk, this is the only safe answer |
| `hvoice` | A recording is being written out |
| `hfreeflow` | A session is open |
| `hacp` | An agent runs, or waits for an answer |
| `hmusic` | Always, until it stores its songs |

## Sleeps after a change

| Service | Why not now | The change |
|---|---|---|
| `hfoundry` | Waits for letters from other Heroes, and is asked every 5 seconds by others | The standing order at `hrouter`, and quiet calls |
| `hcommunicator` | Fetches mail every minute and Telegram every 15 seconds, and sends to other Heroes | `wake_at` for the next mail, try or meeting. With Telegram it stays up. Without accounts and groups it sleeps |
| `hreflex` | Fires schedules, and takes the log lines of others on a second socket | `wake_at` for the next schedule. `hproc` holds a door for the second socket too |
| `hbuilder` | Queue, and a look for updates | `busy` for the queue, `wake_at` for the looks. As a builder for others it stays up |
| `hbuildmaster` | Looks at the Forge every minute | The Forge calls it at a push. Until then it stays up |

## Rows in Foundry

`hplanner`, `hbiz`, `hpub`, `hcommunicator` and `haibroker` keep their rows also in Foundry, with one shared library. That library gets this, once for all:

- It says `busy` while rows wait to be sent, for 1 minute at most. After that it says `wake_at` for the next try, so a Foundry that is away keeps nobody up.
- It looks for news with quiet calls.
- After a wake it looks for news **before** the first answer, half a second at most. Today the first answer after a start can be old.

## Who calls by itself

`hrouter` asks `hproc` every few seconds, and no other service on its own. So it wakes nobody. It also tells the administrators when a service is down. A service that sleeps counts as running there, so nobody gets a false alarm.
