.PHONY: fast check test sync

fast:
	@./scripts/fast-check.sh

check:
	@./scripts/fast-check.sh --all

test:
	@./scripts/fast-check.sh --all

sync:
	@PYTHONDONTWRITEBYTECODE=1 python3 scripts/sync_workflows.py --check
