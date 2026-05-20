.PHONY: help up down build seed dbt-run ml nlp rag-index report all logs ps clean

help:
	@echo "make up         - start postgres + app containers"
	@echo "make down       - stop containers"
	@echo "make build      - full pipeline: seed + dbt + ml + nlp + rag"
	@echo "make seed       - generate + load synthetic HR data"
	@echo "make dbt-run    - run dbt models"
	@echo "make ml         - train attrition + burnout models, batch-predict"
	@echo "make nlp        - run sentiment + topic tagging on feedback"
	@echo "make rag-index  - index HR policies into ChromaDB"
	@echo "make report     - generate weekly HR report"
	@echo "make logs       - tail app logs"

up:
	docker compose up -d postgres
	docker compose up -d --build app

down:
	docker compose down

seed:
	docker compose exec app python -m data_gen.generate

dbt-run:
	docker compose exec app bash -c "cd dbt_project && dbt deps && dbt run --profiles-dir . && dbt test --profiles-dir . || true"

ml:
	docker compose exec app python -m ml.train
	docker compose exec app python -m ml.predict

nlp:
	docker compose exec app python -m nlp.enrich

rag-index:
	docker compose exec app python -m rag.ingest

report:
	docker compose exec app python -m agents.weekly_report

build: seed dbt-run ml nlp rag-index
	@echo "Build complete. Open http://localhost:8050"

logs:
	docker compose logs -f app

ps:
	docker compose ps

clean:
	docker compose down -v
