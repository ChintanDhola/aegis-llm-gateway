.PHONY: up down test lint

up:
	docker compose up --build -d

up-local:
	docker compose --profile local-llm up --build -d

down:
	docker compose down

test:
	pytest -v

logs:
	docker compose logs -f gateway
