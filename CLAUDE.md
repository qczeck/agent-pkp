# Agent PKP - Train Delay Checker

## Overview
AI agent that receives WhatsApp messages with train numbers (e.g. "EIC 1400") and responds with real-time delay information using the PLK PDP API.

## Architecture

```
User (WhatsApp) -> Twilio WhatsApp Sandbox -> ngrok -> FastAPI Webhook -> PKP PDP API
                <- Twilio TwiML response   <-       <-                 <- delay data
```

## Tech Stack
- **Python 3.14** with FastAPI + Uvicorn (webhook server)
- **Twilio** WhatsApp Sandbox (message handling)
- **PLK PDP API** (train data)
- **ngrok** for local development (expose webhook)
- **pytest** for testing

## File Structure
```
agent-pkp/
  .env                  # API_KEY, Twilio credentials
  CLAUDE.md             # this file
  requirements.txt      # dependencies
  app.py                # FastAPI app + Twilio webhook (USE_MOCK=1 for mock mode)
  pkp_api.py            # PKP API client + response formatter
  mock_pkp_api.py       # Mock API client for testing
  mock_data.py          # Mock train/station/operations data
  message_parser.py     # parse train number from message
  test_all.py           # 31 tests (parser, API client, formatter, webhook)
  train_lookup.json     # cached train number -> (scheduleId, orderId) mapping
  stations_cache.json   # cached station ID -> name (500 of 3228 from API)
```

## Running

### Mock mode (no API key needed)
```bash
USE_MOCK=1 python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

### Production mode
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

### Expose with ngrok
```bash
ngrok http 8000
```

### Tests
```bash
python -m pytest test_all.py -v
```

## WhatsApp Setup (Twilio Sandbox)
1. Twilio Console > old URL: `twilio.com/console/sms/whatsapp/sandbox`
2. Send activation code (`join xxx-yyy`) to +1 415 523 8886 from WhatsApp
3. Set webhook URL: `https://<ngrok-url>/webhook` (POST)
4. Send train number (e.g. `EIC 1400`) to the sandbox number

## API Flow

1. User sends message like "EIC 1400" or "IC 5300"
2. Parse message to extract: category (EIC/IC/TLK/etc.) and train number
3. Query PKP API:
   - Check `train_lookup.json` for cached scheduleId/orderId (fast path: 2 API calls)
   - If not cached: `GET /schedules/routes/{today}` -> filter by carrierCode -> check schedules sequentially
   - `GET /schedules/route/{scheduleId}/{orderId}` - get schedule with nationalNumber
   - `GET /operations/train/{scheduleId}/{orderId}/{today}` - get real-time data
   - Cache the found train for next time
4. Compute delay by comparing actualDeparture/actualArrival vs planned times
5. Format delay info and send back via Twilio TwiML

## PKP PDP API Details
- Base URL: `https://pdp-api.plk-sa.pl/api/v1`
- Auth: `X-Api-Key` header
- API key status: **active**
- Rate limits: basic tier, aggressive concurrent requests WILL trigger 429s that last several minutes. Keep it sequential.
- Key endpoints:
  - `/schedules/routes/{date}` - route IDs (scheduleId, orderId, carrierCode). NOTE: no `name` field, no filtering params
  - `/schedules/route/{scheduleId}/{orderId}` - full schedule with nationalNumber, commercialCategorySymbol, name (e.g. "ZOSIA"), stations with planned times
  - `/operations/train/{scheduleId}/{orderId}/{date}` - real-time data with actualArrival/actualDeparture timestamps, isConfirmed, trainStatus (C=w drodze, S=zaplanowany, F=zakonczony). NOTE: no arrivalDelayMinutes - delay must be computed from actual vs planned
  - `/dictionaries/stations` - station ID -> name mapping (returns max 500 of 3228, no working pagination)
  - `/dictionaries/carriers` - carrier code -> name
- Route count: ~7187 routes/day, ~527 with carrierCode "IC" (covers EIC/EIP/IC/TLK/MP)
- Category to carrier mapping: EIC/EIP/IC/TLK/MP -> "IC", KM -> "KM", PR -> "PR", etc.

## Caching strategy
- `train_lookup.json` - maps "CAT:NUM" -> {scheduleId, orderId}. Grows as users query new trains. This is the key optimization - turns a search through hundreds of routes into 2 direct API calls.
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
- [x] FastAPI webhook
- [x] Mock mode
- [x] Tests (31/31 passing) - NOTE: tests use mock, may need updating for real API response structure
- [x] WhatsApp integration (Twilio sandbox) - tested end-to-end
- [x] PKP API key activation
- [ ] Build up train_lookup.json with more trains (currently only IC 1900, EIC 1704)
- [ ] Station name coverage (only 500/3228 stations resolved, rest show as "Stacja #id")
- [ ] Production deployment
