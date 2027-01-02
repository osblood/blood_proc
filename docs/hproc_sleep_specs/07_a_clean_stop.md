# A clean stop

Sleep means that every service is stopped many times a day. So a stop must be good each time, also for an update or when the computer goes off.

## On the stop signal

The same for all, in the library. A service does not write a signal handler.

1. **Take the signals** SIGTERM and SIGINT before anything else starts, also before the first task.
2. **Finish what runs.** Calls that run get up to 3 seconds to end and answer. New ones are still taken in that time. When it goes to sleep there are none, so this takes no time.
3. **Tell who listens.** Live streams end, so their callers come back.
4. **Let the service close.** One function, `closing()`, with 5 seconds: put away what is only in memory, and end its own child processes.
5. **Bring the rows to the disk**, once more.
6. **Remove the socket**, if it is its own.
7. **End with exit code 0.**

`hproc` waits as long as the service has for its stop, 10 seconds if it says nothing else. Then it kills it, and **says so**: in the log, and in the list of events as `killed`. A service that has to be killed on the way to sleep does not sleep again until it is updated. It stays up with that as its reason.

## The rules for a service

| Rule | Why |
|---|---|
| What was answered is kept. No call answers before its change is in the rows | A stop, a crash and a power cut are then the same |
| Nothing important is only in memory. If it is, `closing()` writes it, or `hold` keeps the service up | Sleep must not lose anything |
| A start does not repeat work that was done | It starts many times a day |
| A start answers first, and does the heavy things after that or when they are asked for | Somebody waits |
| A child process is a job of `hproc`, or ends with the service | Else it is left behind |
| A start writes nothing to the log but one line, and so does a stop | The log stays readable |

## What the library does wrong today

- **Calls that run lose their answer.** It closes all connections first, and then waits for the calls. So the work is done, and the caller hears nothing. It must be the other way round. This helps at every update too.
- **The signal can hit a task that began before the signals were taken.** Then the service ends at once. `hcommunicator` does so each time: the signal is held back in its main thread, and another thread of it still takes it. The cure is to take the signals first of all, in the library, before a service can do anything.
- **Some waits do not hear the stop.** A wait with the plain clock goes on to its end. In `hcode` that can be 50 minutes. All waits in a service use the one that can be broken off, and the linter says so.

## What services lose today, at any stop

Found by reading the code of all services. These are faults now, at every update, and sleep would make them happen every day.

| Service | What is lost | What must come first |
|---|---|---|
| `hcommunicator` | It has no clean stop | See above |
| `haibroker` | What was paid today, so the daily limit starts at zero | Read it from its stored days at the start |
| `hfinder` | The last second of typing in an open document | Save in `closing()` |
| `hvector`, `hcad`, `hphoto`, `hfilm`, the video director | All open documents that are not saved. And after a start, `doc_1` can be **another** document for who still has the old number | Numbers that are never used twice. Keep open work on disk |
| `hmusic` | All songs: after a start there is the example again | Store them |
| `hvideoconf` | Contacts and rooms | Store them |
| `hdocs`, `hvoice` | Old numbers of decks and jobs are not known any more | Store them, or say clearly that they are gone |
