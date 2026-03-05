# Agent PKP

WhatsApp bot that checks real-time Polish train delays. Send a train number, get delay info back.

```
You: EIC 1400
Bot: Pociag EIC 1400 "Kormoran"
     Status: w drodze
     Ostatnia potwierdzona stacja: Warszawa Centralna
     Opoznienie: 10 min
     Trasa: Gdansk Glowny -> Krakow Glowny
```

## Setup

### Requirements
- Python 3.13+
- [PLK PDP API key](https://pdp-api.plk-sa.pl)
- [Twilio account](https://console.twilio.com) (WhatsApp Sandbox)

### Install & run

```bash
pip install -r requirements.txt

# Copy and fill in your API key
cp .env.example .env

# Run with mock data (no API key needed)
USE_MOCK=1 uvicorn app:app --port 8000

# Run with real API
uvicorn app:app --port 8000
```

### WhatsApp (Twilio Sandbox)

1. Go to Twilio Console > WhatsApp Sandbox
2. Send the join code to **+1 415 523 8886** from WhatsApp
3. Set webhook URL to `https://<your-url>/webhook` (POST)
4. Send a train number like `EIC 1400`

For local dev, expose with `ngrok http 8000`.

### Docker

```bash
docker build -t agent-pkp .
docker run -p 8000:8000 --env-file .env agent-pkp
```

## Tests

```bash
python -m pytest test_all.py -v
```

## Supported train categories

EIC, EIP, IC, TLK, KM, KS, KD, KW, REG, R, S, PN

## How it works

1. User sends a message like `EIC 1400` or just `1400`
2. Parser extracts category + number
3. Looks up train in local cache (`train_lookup.json`) — if found, only 2 API calls needed
4. If not cached, searches PLK PDP API routes for the matching train and caches it
5. Fetches real-time operations data, computes delay from actual vs planned times
6. Sends formatted response back via Twilio TwiML
