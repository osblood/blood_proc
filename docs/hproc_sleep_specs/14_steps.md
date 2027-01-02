# The steps

Each step ends with something that works, its tests, and its page in the manual.

| | Step | Done when |
|---|---|---|
| **1** | **A clean stop, and the numbers.** The library takes signals first, finishes calls, and has `closing()`. `hcommunicator`, `haibroker` and `hfinder` are corrected. The start of each service is measured on copies of real data | Tests 4, 7 and 28 are good without any sleep |
| **2** | **Ask and tell.** The messages REST and QUIET, `rest.of`, `hold`, `sleep_now`, `wake_at`, in the library and in the generated clients. All services are built with it, each with its reasons | Every service answers the question, and says the right thing in test 29. Nothing sleeps yet |
| **3** | **Sleep and wake in `hproc`.** The doors, the modes, the events, the domain `rest`, the commands. It is **off**, but for services that somebody chooses | Tests 1 to 27 are good. On builder, `hdocs` and `hlab` sleep for two days |
| **4** | **For everybody.** On by default: first builder, then root a week later. The column **Sleep** in the window, and the view of `hrouter` | Test 12 on builder, and the goals for memory and processor |
| **5** | **The last ones.** Standing orders in `hrouter`; then `hfoundry`, `hreflex`, `hcommunicator`, `hbuilder`. Open documents on disk in the editors | They sleep too |

Steps 1 and 2 change every service, and each is an update on a real Hero. They go out one after another: `hproc`, `hrouter`, and then the others.

**The order cannot be changed.** A service is only put to sleep after it can say that it is busy. So step 2 is complete for all services before step 3 is switched on for any.

## The manuals

| Book | What comes in it |
|---|---|
| Manual of `hproc` | A page *Services that sleep*: what you see, how to change it, what to do when something wakes all the time |
| Main manual | A few lines: a Hero that nobody uses takes almost nothing |
| Manual of the libraries | *Ask and tell*, and *A clean stop* |
| Skills for making a service | The rules for a service, and how to choose among busy, `wake_at` and always up |
