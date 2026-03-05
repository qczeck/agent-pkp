import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Form, Response
from dotenv import load_dotenv
from twilio.twiml.messaging_response import MessagingResponse
import requests
from message_parser import parse_train_query
from pkp_api import PKPApi, format_delay_response

load_dotenv()

api_key = os.environ.get("API_KEY", "")
USE_MOCK = os.environ.get("USE_MOCK", "").lower() in ("1", "true", "yes") or not api_key

if USE_MOCK:
    from mock_pkp_api import MockPKPApi
    pkp = MockPKPApi()
    print(">>> Tryb MOCK - uzywam danych testowych")
else:
    pkp = PKPApi(api_key)

stations_dict: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global stations_dict
    try:
        stations_dict = pkp.get_stations_dict()
    except Exception:
        stations_dict = {}
    yield


app = FastAPI(title="Agent PKP", lifespan=lifespan)


@app.post("/webhook")
async def webhook(Body: str = Form("")):
    """Handle incoming WhatsApp messages via Twilio."""
    incoming_msg = Body.strip()
    resp = MessagingResponse()

    if not incoming_msg:
        resp.message("Wyslij numer pociagu, np. 'EIC 1400' lub 'IC 5300'.")
        return Response(content=str(resp), media_type="application/xml")

    if incoming_msg.lower() in ("help", "pomoc", "?"):
        resp.message(
            "Wyslij numer pociagu, aby sprawdzic opoznienie.\n"
            "Przyklady:\n"
            "- EIC 1400\n"
            "- IC 5300\n"
            "- TLK 5100\n"
            "- 1400"
        )
        return Response(content=str(resp), media_type="application/xml")

    parsed = parse_train_query(incoming_msg)
    if not parsed:
        resp.message(
            f"Nie rozpoznano numeru pociagu: '{incoming_msg}'.\n"
            "Wyslij np. 'EIC 1400' lub 'IC 5300'."
        )
        return Response(content=str(resp), media_type="application/xml")

    try:
        train_data = pkp.find_train(parsed["category"], parsed["number"])
        reply = format_delay_response(train_data, stations_dict)
    except requests.HTTPError as e:
        if e.response.status_code == 429:
            reply = "API przeciazone - sprobuj ponownie za minute."
        else:
            reply = f"Blad API: {e.response.status_code}"
    except Exception as e:
        reply = f"Blad podczas sprawdzania pociagu: {e}"

    resp.message(reply)
    return Response(content=str(resp), media_type="application/xml")


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
