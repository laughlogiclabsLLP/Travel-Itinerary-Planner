---
applyTo: "backend/**/*.py"
---
Use type hints everywhere. Put business logic in `app/services/`, not in route functions. Validate input with Pydantic. Money is stored as integer minor units plus an ISO currency code. Every new endpoint needs an integration test, including a permission test.