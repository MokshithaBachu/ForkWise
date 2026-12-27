# ForkWise architecture

## Request and data flow

```mermaid
flowchart LR
    Browser["Browser UI<br/>static/index.html"] -->|REST| API["FastAPI app<br/>app.py"]
    Browser -->|Streamable HTTP| MCP["MCP tools<br/>/mcp"]
    API --> Rules["Shared decision and order rules"]
    MCP --> Rules
    Rules --> Catalog["restaurants.json<br/>dishes.json"]
    Rules --> Runtime[("In-memory tokens,<br/>carts, confirmations,<br/>orders")]
    API --> UserFile[("users.json<br/>hashed local accounts")]
    API --> Assets["static/images<br/>and photo credits"]
```

The catalog is loaded from JSON when the process starts. REST and MCP requests share the same rule functions and in-process state. Static dish images are served through filename-allowlisted routes.

## Data model and state

| Entity | Source / fields | Persistence |
|---|---|---|
| Restaurant | `data/restaurants.json`; id, city, cuisine, rating, location, open status | Static JSON, loaded at startup |
| Dish | `data/dishes.json`; id, restaurant id, name, food type, allergens, price, preparation time, rating | Static JSON, loaded at startup |
| User profile | id, normalized email, PBKDF2 salt/hash, diet, allergens, city, address, budget, memory, history | Email accounts saved locally in `users.json`; file is ignored by Git |
| Token | random bearer token, user id, expiry | In-memory; expires after 24 hours and is lost on restart |
| Cart | user id, dish quantities, cart version | In-memory; supports items from multiple restaurants |
| Confirmation | random id, user id, cart/profile hash, expiry, used flag | In-memory; one-time, expires after 5 minutes |
| Order | id, user id, items, total, ETA, creation time, cancellation state | In-memory simulator; lost on restart |

## HTTP API contract

The existing route paths and HTTP methods are kept stable:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Serve the browser app |
| `GET` | `/images/dishes/credits.json` | Dish-photo attribution |
| `GET` | `/images/dishes/{image_name}` | Allowlisted dish photo |
| `GET` | `/images/{image_name}` | Allowlisted general food photo |
| `POST` | `/api/eval/token` | Create an evaluation profile/token; development/evaluation only |
| `POST` | `/api/auth/signup` | Create a local account |
| `POST` | `/api/auth/login` | Authenticate a local account |
| `POST` | `/api/auth/logout` | Revoke the current in-memory token |
| `GET` | `/api/profile` | Read the authenticated profile |
| `PATCH` | `/api/profile` | Update profile settings |
| `POST` | `/api/decide` | Parse a meal request and return recommendations |
| `GET` | `/api/catalog` | Read restaurant and dish catalog data |

The MCP Streamable HTTP endpoint is `/mcp`. Tool names are preserved exactly:

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

`place_order` requires a valid preview confirmation. The confirmation is rejected if it is expired, reused, or if the cart or relevant food rules changed.

## Trade-offs and limitations

- **Deterministic rules, not an LLM:** results are testable, low-latency, and have no model/API cost; natural-language coverage is intentionally limited to the local parser and phrase mappings.
- **JSON catalog and local account file:** simple to inspect and run without a database; concurrent writes, migrations, and durable order state are not provided.
- **Single-process in-memory order state:** makes the simulator easy to run, but tokens, carts, confirmations, and orders do not survive restart or scale across workers.
- **Browser speech APIs:** avoid an app-managed speech service; availability and audio processing depend on the user's browser/provider and permissions.
- **Simulated ordering:** there is no payment processor, restaurant integration, or actual delivery. ETA and status are demo estimates.
- **Evaluation endpoint:** `/api/eval/token` is intentionally available for the supplied intent runner and must be restricted or disabled before production deployment.
