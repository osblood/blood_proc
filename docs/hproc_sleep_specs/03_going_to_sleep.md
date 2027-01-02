# Going to sleep

![From up to asleep, without a moment in which nobody listens](svg/to_sleep.svg)

`hproc` does not guess from outside. It asks the service on its own socket: how long are you quiet, and is anything going on?

## What the service answers

| It says | What it is |
|---|---|
| `quiet_ms` | Time since the last call ended or the last stream closed. After a start: since the start |
| `calls` | Calls that run now |
| `streams` | Live streams that are open |
| `connections` | Open connections, without the one of this question |
| `busy` | Why it must not stop now, such as "2 builds run". Empty: nothing |
| `wake_at` | When it wants to be up again. Empty: only when it is called |
| `after_secs` | How long it wants to be quiet before it sleeps |

The library counts all of this. A service writes code only for `busy` and `wake_at`, and only if it has work of its own.

## Is it used?

| This | Counts as use |
|---|---|
| A call, from anybody | Yes |
| An open live stream: somebody looks | Yes, as long as it is open |
| Who are you, are you well, what can you do (INFO and META) | No |
| May you sleep | No |
| A connection that says nothing | No, but it must be closed first. The library closes one after 60 seconds |

A window that is open and asks for news every few seconds keeps its service up. That is right: somebody uses it.

## The steps

1. **Ask.** When a service can be quiet long enough, `hproc` asks. If not, it asks again when the time can have passed, so about once in 5 minutes and not all the time.
2. **Remember.** `hproc` keeps what the service says of itself, INFO and META, to answer for it.
3. **Take the door.** `hproc` makes a listening socket beside the one of the service, and renames it over the old name. This is one step for the system: a caller finds the old one or the new one, never none.
4. **Ask once more**, over the old socket, which still has a second name for this. Who came before the change is in front of this question, so the answer counts them. Nobody can come after it.
5. **Stop.** Nothing is open: `hproc` writes down that the service sleeps, and sends the stop signal. See [A clean stop](07_a_clean_stop.md).

If the second answer says that somebody came in between, `hproc` waits until that is done, and then stops it. New callers wait at the door meanwhile, and get their answer from the new start. This takes as long as that one call, and can only happen in the less than a millisecond between steps 1 and 4.

## Who removes the socket

A service removes its socket when it stops. After step 3 that name is not its socket any more. So the library looks first whether the file is still its own, and leaves it when it is not. Without this rule a service that goes to sleep would shut the door for everybody.
