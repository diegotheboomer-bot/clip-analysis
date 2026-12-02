# Optional clip controls

CLIP_PASSCODE enables the shared passcode. The browser asks on a rejected request and remembers it for the tab session. CLIP_REQUESTS_PER_MINUTE limits API calls by trusted x-real-ip. Configure your deployment proxy to replace that header. Calls without it share an unknown address bucket.

CLIP_DAILY_BUDGET_USD and CLIP_REQUEST_RESERVE_USD reserve a conservative dollar amount per API call. Set the reservation to an upper bound for your configured models and request sizes. This is a reservation budget, and requires that upper bound to constrain actual spend. Reservations are charged even for failed requests. The server does not read vendor invoices.

Limits use an atomic Redis Lua operation through a compatible REST endpoint. Set CLIP_REDIS_URL and CLIP_REDIS_TOKEN. Each rate window and daily UTC budget is shared across instances. Missing or unreachable storage blocks requests while limits are enabled. All controls default off. Store credentials in the deployment settings.

Test the limiter with node --experimental-strip-types --test tests/requestGuard.test.mjs. The test mocks store responses. Live Redis execution and deployment-proxy behavior require integration verification.
