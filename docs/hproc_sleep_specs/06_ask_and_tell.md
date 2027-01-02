# Ask and tell

The pieces that every service and app gets, so that nobody has to write this again. They are in the shared library beside the RPC server, and in the code that is made from the schemas.

## Ask whether another one sleeps

```blood
let s = rest.of("blood_publisher")          // never wakes it
match s {
    .Up { quiet_ms, busy, .. } => ...,
    .Asleep { since, wake_at } => ...,
    .Waking => ...,
    .Away { why } => ...,                    // stopped, failed, or not here
}

if rest.is_asleep("blood_publisher") { ... }
```

Every client that is made from a schema has the same question, so the name is not written by hand:

```blood
if SitesCalls.is_asleep() { ... }
```

It is one message on the socket of that service, the same for who sleeps and who does not. The service answers it, or `hproc` in its place. It takes well below a millisecond, and it needs no session: it says nothing but this.

For a service on another Hero, ask the `hproc` there, through `hrouter`: `rest_get`. It does not wake anything either.

**You seldom need it.** To call a service, just call it. Ask only when you would rather leave it asleep, such as for a number in an overview.

## Look without waking

```blood
rest.quietly {                              // not use, and wakes nobody
    let news = RepoCalls.changes_since(at)?
} catch { rest.Asleep => () }               // asleep: nothing is new
```

See [Ask without keeping it up](05_wake_at_a_time.md).

## Tell about yourself

| In the library | What it does |
|---|---|
| `rest.sleep_now()` | "I may sleep." Counts as quiet for long enough. The call that runs now gets its answer first. Somebody who still uses it goes before this wish |
| `rest.hold(why)` | "I am busy", until it is released. At the end of its block that happens by itself, also after an error |
| `rest.wake_at(time)` | "Be there again at that time." One time; the last one said counts |
| `rest.after(time)` | "I want to be quiet so long before I sleep", instead of 5 minutes |
| `rest.stay_up(why)` | "I must always be up, because." |

```blood
// A build: the service cannot fall asleep before the block ends.
rest.hold("build ${b.name}") { compile(b)? }

// A look every 10 minutes.
look_for_news()
rest.wake_at(now + 600)
rest.sleep_now()
```

More than one can hold at the same time, and the service is busy until the last one lets go. All reasons are shown.

## What a service gets without doing anything

- It counts calls, streams and connections, and answers the question.
- It takes the door and the waiting connections at its start.
- It leaves a socket that is not its own.
- It finishes the calls that run, when it is told to stop.

So a service without work of its own only has to be built with the new library.

## The message

Two new kinds beside INFO on the socket of a service. `REST`, number `0x30`, is the question. The body is empty. The answer is `RestAnswer`, in [the schemas](16_schemas.md). An app that does not know it closes the connection, as it does today with every unknown kind, and that says: I cannot sleep yet.

`QUIET`, number `0x31`, is a quiet call: after that one byte comes a normal call. Who uses it asks REST first, once for each start of the other side, so an app that does not know it gets a normal call.
