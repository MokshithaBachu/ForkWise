# ForkWise

Food decision and ordering demo: three recommendation lanes, a what-if simulator, a Meal Match Passport, meal chat, and simulated ordering.

## Setup

Requirements: Python 3.10+ and pip. No API keys or environment variables are needed; see [.env.example](.env.example).

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. To evaluate in another terminal with the same virtual environment:

```powershell
python evals/run.py http://127.0.0.1:8000
```

macOS/Linux: create and activate `.venv` with `python -m venv .venv` and `source .venv/bin/activate`, then run the same pip, Uvicorn, and evaluation commands.

Local accounts are written to `users.json` (passwords are PBKDF2-hashed); runtime tokens, carts, confirmations, and orders are in memory. Those local/runtime files are excluded from Git. Do not commit real account data.

## Feature status

| Feature | Status |
|---|---|
| Dish catalog, search, filters, photos, and descriptions | Implemented |
| Dietary/allergen-aware meal finder and three recommendation lanes | Implemented |
| English/Hindi meal chat and what-if limits | Implemented with deterministic local rules |
| Voice input and spoken replies | Browser Web Speech API; support depends on browser and permissions |
| Signup, login, profile, cart, order preview, and simulated tracking | Implemented for the demo |
| Real payment, delivery provider, production database, and account rate limiting | Not implemented |
| Public deployment URL | Render Blueprint is prepared; public URL is pending deployment |

## Test log

The evaluation runner exercises the 40 sample intents in `data/intents.json` through `/api/decide` and the MCP tools. Latest recorded run: **40/40 passed**, rule-based parser, **0 LLM calls**, average **2.4 tool calls**; details are in [evals/report.json](evals/report.json).

Run it with `python evals/run.py http://127.0.0.1:8000`. It rewrites `evals/report.json` with the latest run.

## Deploy on Render

The root `render.yaml` defines a Python web service. After this repository is pushed, create a Render Blueprint from it and wait for the deployment to finish. Render will provide the public HTTPS URL; open that URL in an incognito window to verify the page, menu, and signup flow. The free service may sleep when idle, and local `users.json` storage is ephemeral; this configuration is for a demo, not durable production accounts.

## Deploy on Vercel

Vercel detects the FastAPI app from `app.py` and `requirements.txt`. User records are written to `/tmp` in Vercel's serverless runtime so signup can run, but `/tmp`, tokens, carts, and orders are temporary and instance-local. This deployment is suitable for a demo, not durable accounts or production ordering.

## AI usage log

The application does not call an LLM or external generative-AI API. Intent parsing, filtering, scoring, and Hindi phrase handling run in local deterministic code; runtime LLM cost is zero. Voice input/replies use the browser's Web Speech APIs and may be processed by the browser's configured speech service.

## MCP client

Run `npx @modelcontextprotocol/inspector`. Transport: Streamable HTTP, URL `http://localhost:8000/mcp`, header `Authorization: Bearer <token>`. For local evaluation, get a token:

```sh
curl -X POST http://localhost:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Tool names are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, and `cancel_order`.

## How it works

Browser -> REST API `/api/decide` and MCP `/mcp` -> shared rule and order logic in `app.py`.

- Hard filters: city, open restaurant, diet, and allergens. Jain options require `jain_friendly: true`.
- Best overall = 0.45 rating + 0.25 time + 0.20 price + 0.10 spice fit. Fastest = lowest ETA. Best value = lowest price per rating point.
- ETA = prep + 5 minutes + 3 minutes per km from the city restaurant centre.
- Confirmation is random, expires in 5 minutes, works once, and is bound to the user, cart, prices, and food rules.
- Order status advances every 20 seconds in the simulator.

The Meal chat uses the same rule-based `/api/decide` engine and dietary/allergen checks as the meal finder. English and Hindi are supported, with local Hindi phrase mapping and clarification context. Forty-one catalog dishes have dish-specific local photos; five without an exact reusable match use the closest existing food photo. Variants share a base-dish photo. Descriptions are typical and restaurant recipes may vary. Wikimedia Commons attribution is in `static/images/dishes/credits.json`. The cart can contain multiple dishes from multiple restaurants.

## Safety and limitations

Descriptions are not read by the parser or ranker. Passwords are PBKDF2-hashed; order memory is opt-in; confirmations are single-use. The `/api/eval/token` endpoint is for evaluation, not production authentication. Allergen tags cannot rule out kitchen cross-contact. This demo has no real payment or delivery integration and no durable database for carts/orders.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the architecture diagram, data model, endpoint/tool contracts, and trade-offs.
