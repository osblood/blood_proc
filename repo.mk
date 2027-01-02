# blood_proc: the contract is that of hero_proc, the service has a name of its own
# The program is hproc (server/): the server and the command line. The service keeps the name blood_proc.
NAME     = hproc
CONTRACT = hero_proc

##@ blood_proc
.PHONY: contract
contract: ## Copy the contract again from ../hero_proc, not the screens: those are ours. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs --exclude=/happs2 ../hero_proc/services/hero_proc/ services/hero_proc/
	@git status --short services

clients: ## The calls that we make to hero_router and hero_communicator, from their schemas (only when they changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood proc.router_secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_query
	@python3 ../blood_lib/scripts/calls.py server/clients/notify.blood proc.communicator hero_communicator/services/hero_communicator/oschemas hero_communicator notify:notify_raise
	@python3 ../blood_lib/scripts/calls.py server/clients/users.blood proc.router_users hero_router/services/hero_router/oschemas hero_router users:user_caller_take
	@python3 ../blood_lib/scripts/calls.py server/clients/sessions.blood proc.router_sessions blood_router/services/hero_router/oschemas hero_router sessions:session_caller

RUST_KEPT = $(HOME)/hero/var/hero_proc_rust
WAS = $(BIN)/hero_proc
LIVE = $(BIN)/$(NAME)

.PHONY: take-over give-back
take-over: release ## Make it the supervisor of this Hero, or bring a new version of it, while all services run on. A Rust one and a copy of its rows are kept
	@test -x $(LIVE) -o -x $(WAS)
	@mkdir -p $(RUST_KEPT) && chmod 700 $(RUST_KEPT)
	@# Only what Rust left is kept: a later time does not write over it. The rows hold private keys, so only the owner may read them.
	@[ ! -x $(WAS) ] || $(WAS) --help 2>&1 | grep -q "written in Blood" || { \
	    cp -p $(WAS) $(RUST_KEPT)/hero_proc && \
	    python3 scripts/keep_rows.py $(HOME)/hero/var/hero_proc.db $(RUST_KEPT)/hero_proc.db; }
	@# There is no way back by itself after the change, so first: can it read these rows? The Rust one does not ask.
	@python3 scripts/keep_rows.py $(HOME)/hero/var/hero_proc.db $(RUST_KEPT)/try.db
	@target/$(NAME) --try-rows=$(RUST_KEPT)/try.db; code=$$?; rm -f $(RUST_KEPT)/try.db*; exit $$code
	@# Its file had the name hero_proc before January 2027. The server that runs follows its file when that is moved.
	@[ ! -x $(WAS) ] || [ -x $(LIVE) ] || mv $(WAS) $(LIVE)
	@cp target/$(NAME) $(LIVE).new && mv -f $(LIVE).new $(LIVE)
	@$(LIVE) --upgrade=hero_proc

give-back: ## Put the kept Rust program back, on the rows as they are now, while all services run on
	@test -x $(RUST_KEPT)/hero_proc
	@mv $(LIVE) $(WAS)
	@cp -p $(RUST_KEPT)/hero_proc $(WAS).new && mv -f $(WAS).new $(WAS)
	@target/$(NAME) --upgrade=hero_proc

.PHONY: clients performance
performance: release ## Rust beside ours, in containers: about five minutes, writes target/performance.json
	@python3 integration_test/performance/measure.py


.PHONY: manual
manual: ## The manual as one HTML file, in ebook/ (needs hdocs, of blood_doc_generator)
	@hdocs check docs/blood_proc_manual >/dev/null && hdocs build docs/blood_proc_manual -f ebook --strict -o ebook

# Services that sleep, in containers of their own: about a minute. Some of it: make test-sleep NAPS='basic race'
.PHONY: test-sleep
test-sleep: build ## Services that sleep and wake, with an hproc of its own in each box: about a minute
	@$(BLOOD) build test_nap.main -o target/test_nap
	@[ -x target/hproc_before ] || cp ~/hero/bin/hproc target/hproc_before
	@integration_tests/e2e/sleep/by_hand.sh $(NAPS)
