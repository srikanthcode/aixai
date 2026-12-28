.PHONY: api dashboard test docker-up

api:
	uvicorn services.api.app.main:app --reload --port 8000

dashboard:
	cd apps/dashboard && npm run dev

test:
	python -m pytest tests/ -v

docker-up:
	docker compose up --build
