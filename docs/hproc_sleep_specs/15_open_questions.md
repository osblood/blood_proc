# Open questions

Each has a proposal, and the work can begin with it.

| | Question | Proposal | Needed for |
|---|---|---|---|
| 1 | Are `hproc` and `hrouter` the whole core? | Yes. Network and front door stay up too, but by their own reason, as not every Hero has them | Step 3 |
| 2 | 5 minutes for all? | Yes, and a service or you can say another time | Step 3 |
| 3 | May `hcommunicator` look for new mail less often when nobody is there, such as every 10 minutes? | Yes, if nobody has it open. Messages from other Heroes still come at once | Step 5 |
| 4 | Should a Hero with Telegram keep `hcommunicator` up? | Yes, for now | Step 5 |
| 5 | The picture of the machine in `hsal` has gaps while it sleeps. Is that good? | Yes. Who needs it without gaps sets `hsal` to Always up | Step 4 |
| 6 | Should `hproc` start services early, when you usually begin to work? | No. They start in milliseconds | |
| 7 | Do old Rust services take part? | No. They go away | |
