# Agent PKP - Train Delay Checker

## Overview
AI agent that receives WhatsApp messages with train numbers (e.g. "EIC 1400") and responds with real-time delay information using the PLK PDP API.

## Architecture

```
User (WhatsApp) -> Twilio WhatsApp Sandbox -> ngrok -> FastAPI Webhook -> PKP PDP API
                <- Twilio TwiML response   <-       <-                 <- delay data
```

## Tech Stack
- **Python 3.13** (3.14 locally, 3.13 in Docker/CI)
- **FastAPI + Uvicorn** (webhook server)
- **Twilio** WhatsApp Sandbox (message handling)
- **PLK PDP API** (train data)
- **Docker** + **GitHub Actions** CI/CD
- **ngrok** for local development

## Repo: https://github.com/qczeck/agent-pkp

## File Structure
```
agent-pkp/
  .env                  # API_KEY (not in repo, see .env.example)
  .env.example          # template
  .github/workflows/ci.yml  # CI: tests + Docker build/push to ghcr.io
  Dockerfile            # Python 3.13-slim, uvicorn on port 8000
  README.md
  CLAUDE.md             # this file
  requirements.txt      # deps (incl. httpx for TestClient)
  app.py                # FastAPI app + Twilio webhook. Falls back to mock mode when API_KEY missing.
  pkp_api.py            # PKP API client + response formatter
  mock_pkp_api.py       # Mock API client (overrides _get, used in tests and USE_MOCK=1)
  mock_data.py          # Mock data matching real API response format
  message_parser.py     # parse train number from message
  test_all.py           # 31 tests (parser, API client, formatter, webhook)
  train_lookup.json     # cached train number -> (scheduleId, orderId) mapping
  stations_cache.json   # cached station ID -> name (500 of 3228 from API)
```

## Running

### Mock mode (no API key needed)
```bash
USE_MOCK=1 uvicorn app:app --port 8000
```

### Production mode (needs API_KEY in .env)
```bash
uvicorn app:app --port 8000
```

### Docker
```bash
docker build -t agent-pkp .
docker run -p 8000:8000 --env-file .env agent-pkp
```

### Tests
```bash
python -m pytest test_all.py -v
```

## CI/CD
- **GitHub Actions** on push/PR to main
- `test` job: Python 3.13, runs pytest (uses mock mode, no API key needed)
- `docker` job: builds and pushes to `ghcr.io/qczeck/agent-pkp:latest` + `:sha` (only on main push, after tests pass)
- Docker image registry: `ghcr.io/qczeck/agent-pkp`

## WhatsApp Setup (Twilio Sandbox)
1. Twilio Console > WhatsApp Sandbox
2. Send activation code (`join xxx-yyy`) to +1 415 523 8886 from WhatsApp
3. Set webhook URL: `https://<your-url>/webhook` (POST)
4. Send train number (e.g. `EIC 1400`) to the sandbox number

## API Flow

1. User sends message like "EIC 1400" or "IC 5300"
2. Parse message to extract: category (EIC/IC/TLK/etc.) and train number
3. Query PKP API:
   - Check `train_lookup.json` for cached scheduleId/orderId (fast path: 2 API calls)
   - If not cached: `GET /schedules/routes/{today}` -> filter by carrierCode -> check schedules sequentially until found
   - `GET /schedules/route/{scheduleId}/{orderId}` - get schedule with nationalNumber
   - `GET /operations/train/{scheduleId}/{orderId}/{today}` - get real-time data
   - Cache the found train in train_lookup.json for next time
4. Compute delay by comparing actualDeparture/actualArrival vs planned times
5. Format delay info and send back via Twilio TwiML
6. 429 errors surface as "API przeciazone - sprobuj ponownie za minute."

## PKP PDP API Details
- Base URL: `https://pdp-api.plk-sa.pl/api/v1`
- Auth: `X-Api-Key` header
- API key status: **active**
- Rate limits: basic tier, aggressive requests trigger 429s that last **several minutes**. Keep it sequential, no concurrent requests.
- Key endpoints:
  - `/schedules/routes/{date}` - route IDs (scheduleId, orderId, carrierCode). NOTE: no `name` field, no filtering params
  - `/schedules/route/{scheduleId}/{orderId}` - full schedule with nationalNumber, commercialCategorySymbol, name (e.g. "ZOSIA"), stations with planned times (departureTime/arrivalTime as "HH:MM:SS", orderNumber)
  - `/operations/train/{scheduleId}/{orderId}/{date}` - real-time data with actualArrival/actualDeparture as ISO timestamps, isConfirmed, trainStatus (C=w drodze, S=zaplanowany, F=zakonczony). NOTE: no arrivalDelayMinutes - delay must be computed from actual vs planned
  - `/dictionaries/stations` - station ID -> name mapping (returns max 500 of 3228, no working pagination)
  - `/dictionaries/carriers` - carrier code -> name
- Route count: ~7187 routes/day, ~527 with carrierCode "IC" (covers EIC/EIP/IC/TLK/MP)
- Category to carrier mapping: EIC/EIP/IC/TLK/MP -> "IC", KM -> "KM", PR -> "PR", etc.

## Caching strategy
- `train_lookup.json` - maps "CAT:NUM" -> {scheduleId, orderId}. Grows as users query new trains. This is the key optimization - turns a search through hundreds of routes into 2 direct API calls. Currently has IC 1900 and EIC 1704.
- `stations_cache.json` - 500 stations from API dict. Static data, fetch once.
- Both cached to disk so they persist across restarts.

## Mock trains (for testing)
- `EIC 1400` - delayed 10 min (Gdansk -> Krakow)
- `IC 5300` - on time (Warszawa -> Katowice)
- `EIP 3500` - 2 min early (Warszawa -> Krakow)
- `TLK 5100` - no operations data (Wroclaw -> Krakow)
- `KM 4321` - local train (Warszawa Centralna -> Zachodnia)

## Status
- [x] Message parser
- [x] PKP API client (real API, with caching)
- [x] Response formatter (computes delay from timestamps)
- [x] FastAPI webhook (falls back to mock when no API_KEY)
- [x] Mock mode (mock data matches real API format)
- [x] Tests (31/31 passing)
- [x] WhatsApp integration (Twilio sandbox)
- [x] PKP API key activation
- [x] GitHub repo + CI/CD (tests + Docker push to ghcr.io)
- [ ] Build up train_lookup.json with more trains (currently only IC 1900, EIC 1704)
- [ ] Station name coverage (only 500/3228 stations resolved, rest show as "Stacja #id")
- [ ] Production deployment (pick a host: Fly.io, Railway, VPS)
