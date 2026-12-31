# blood_proc: the contract is that of hero_proc, the service has a name of its own
# The program is hproc (server/): the server and the command line. The service keeps the name blood_proc.
NAME     = hproc
CONTRACT = hero_proc

##@ blood_proc
.PHONY: contract
contract: ## Copy the contract again from ../hero_proc, not the screens in happs2: those are ours. Commit it by itself
	@rsync -a --delete --exclude=/oschema --exclude=/happs2 ../hero_proc/services/hero_proc/ services/hero_proc/
	@git status --short services

clients: ## The calls that we make to hero_router and hero_communicator, from their schemas (only when they changed)
	@python3 ../blood_lib/scripts/calls.py server/clients/secrets.blood proc.router_secrets hero_router/services/hero_router/oschemas hero_router secrets:secret_get_by_key,secret_query
	@python3 ../blood_lib/scripts/calls.py server/clients/notify.blood proc.communicator hero_communicator/services/hero_communicator/oschemas hero_communicator notify:notify_raise
	@python3 ../blood_lib/scripts/calls.py server/clients/users.blood proc.router_users hero_router/services/hero_router/oschemas hero_router users:user_caller_take

RUST_KEPT = $(HOME)/hero/var/hero_proc_rust

.PHONY: take-over give-back
take-over: release ## Put it in the place of hero_proc, on the same files, while all services run on. The Rust program and a copy of the rows are kept
	@test -x $(BIN)/hero_proc
	@mkdir -p $(RUST_KEPT) && chmod 700 $(RUST_KEPT)
	@# Only what Rust left is kept: a later time does not write over it. The rows hold private keys, so only the owner may read them.
	@$(BIN)/hero_proc --help 2>&1 | grep -q "written in Blood" || { \
	    cp -p $(BIN)/hero_proc $(RUST_KEPT)/hero_proc && \
	    python3 scripts/keep_rows.py $(HOME)/hero/var/hero_proc.db $(RUST_KEPT)/hero_proc.db; }
	@# There is no way back by itself after the change, so first: can it read these rows? The Rust one does not ask.
	@python3 scripts/keep_rows.py $(HOME)/hero/var/hero_proc.db $(RUST_KEPT)/try.db
	@target/$(NAME) --try-rows=$(RUST_KEPT)/try.db; code=$$?; rm -f $(RUST_KEPT)/try.db*; exit $$code
	@cp target/$(NAME) $(BIN)/hero_proc.new && mv -f $(BIN)/hero_proc.new $(BIN)/hero_proc
	@target/$(NAME) --upgrade=hero_proc

give-back: ## Put the kept Rust program back, on the rows as they are now, while all services run on
	@test -x $(RUST_KEPT)/hero_proc
	@cp -p $(RUST_KEPT)/hero_proc $(BIN)/hero_proc.new && mv -f $(BIN)/hero_proc.new $(BIN)/hero_proc
	@target/$(NAME) --upgrade=hero_proc

.PHONY: clients performance
performance: release ## Rust beside ours, in containers: about five minutes, writes target/performance.json
	@python3 integration_test/performance/measure.py


.PHONY: manual
manual: ## The manual as one HTML file, in ebook/ (needs hdocs, of blood_doc_generator)
	@hdocs check docs/blood_proc_manual >/dev/null && hdocs build docs/blood_proc_manual -f ebook --strict -o ebook
