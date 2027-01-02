# Updates and restarts

| What happens | What is done |
|---|---|
| **A new version of a service that sleeps** | It is put in place, started, and looked at, as for one that is up. If it is well it may sleep again after 5 minutes. If it is not, the old one is put back. An update is never found to be broken only when somebody calls |
| **A new version of `hproc`** | It hands the doors to its next version, as it hands over the processes. Nobody finds a closed door |
| **`hproc` is killed** | Doors close with it. Its next start opens them again from its rows, as after a start of the computer. In between, callers get "does not answer", as for all of `hproc` today |
| **A new version of `hrouter`** | It asks all services what they can do. `hproc` answers for those that sleep, so nobody wakes |
| **You restart a service that sleeps** | It starts |
| **You change how a service is started, while it sleeps** | The next wake uses the new way |
| **You remove a service that sleeps** | The door is closed and the socket removed |
| **The app is replaced by an older one that cannot take the door** | The start with the door fails. `hproc` then closes the door, starts it in the plain way, and it stays up. Who waited gets an error that says to ask again |
| **The computer goes off** | Who sleeps is not touched. `hproc` stops the rest as today |
