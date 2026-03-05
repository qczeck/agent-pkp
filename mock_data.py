"""Mock data matching real PKP PDP API response format."""

MOCK_STATIONS = {
    1: "Warszawa Centralna",
    2: "Warszawa Zachodnia",
    3: "Lodz Fabryczna",
    4: "Krakow Glowny",
    5: "Wroclaw Glowny",
    6: "Poznan Glowny",
    7: "Gdansk Glowny",
    8: "Katowice",
    9: "Czestochowa",
    10: "Opole Glowne",
}

MOCK_ROUTES = [
    {"scheduleId": 101, "orderId": 1, "trainOrderId": 1001, "carrierCode": "IC"},
    {"scheduleId": 102, "orderId": 1, "trainOrderId": 1002, "carrierCode": "IC"},
    {"scheduleId": 103, "orderId": 1, "trainOrderId": 1003, "carrierCode": "IC"},
    {"scheduleId": 104, "orderId": 1, "trainOrderId": 1004, "carrierCode": "IC"},
    {"scheduleId": 105, "orderId": 1, "trainOrderId": 1005, "carrierCode": "KM"},
]

# Real API returns schedule data flat (no "data" wrapper)
MOCK_SCHEDULES = {
    (101, 1): {
        "scheduleId": 101, "orderId": 1,
        "nationalNumber": "1400", "commercialCategorySymbol": "EIC",
        "name": "Kormoran", "carrierCode": "IC",
        "stations": [
            {"stationId": 7, "orderNumber": 1, "departureTime": "06:30:00", "departureTrainNumber": "1400"},
            {"stationId": 1, "orderNumber": 2, "arrivalTime": "09:15:00", "departureTime": "09:20:00", "arrivalTrainNumber": "1400", "departureTrainNumber": "1400"},
            {"stationId": 4, "orderNumber": 3, "arrivalTime": "12:00:00", "arrivalTrainNumber": "1400"},
        ],
    },
    (102, 1): {
        "scheduleId": 102, "orderId": 1,
        "nationalNumber": "5300", "commercialCategorySymbol": "IC",
        "name": "Sztygar", "carrierCode": "IC",
        "stations": [
            {"stationId": 1, "orderNumber": 1, "departureTime": "07:00:00", "departureTrainNumber": "5300"},
            {"stationId": 9, "orderNumber": 2, "arrivalTime": "09:30:00", "departureTime": "09:32:00", "arrivalTrainNumber": "5300", "departureTrainNumber": "5300"},
            {"stationId": 8, "orderNumber": 3, "arrivalTime": "11:00:00", "arrivalTrainNumber": "5300"},
        ],
    },
    (103, 1): {
        "scheduleId": 103, "orderId": 1,
        "nationalNumber": "5100", "commercialCategorySymbol": "TLK",
        "name": "Pogoria", "carrierCode": "IC",
        "stations": [
            {"stationId": 5, "orderNumber": 1, "departureTime": "05:00:00", "departureTrainNumber": "5100"},
            {"stationId": 10, "orderNumber": 2, "arrivalTime": "06:30:00", "departureTime": "06:32:00", "arrivalTrainNumber": "5100", "departureTrainNumber": "5100"},
            {"stationId": 8, "orderNumber": 3, "arrivalTime": "08:00:00", "departureTime": "08:05:00", "arrivalTrainNumber": "5100", "departureTrainNumber": "5100"},
            {"stationId": 4, "orderNumber": 4, "arrivalTime": "09:30:00", "arrivalTrainNumber": "5100"},
        ],
    },
    (104, 1): {
        "scheduleId": 104, "orderId": 1,
        "nationalNumber": "3500", "commercialCategorySymbol": "EIP",
        "name": "Pendolino", "carrierCode": "IC",
        "stations": [
            {"stationId": 1, "orderNumber": 1, "departureTime": "08:00:00", "departureTrainNumber": "3500"},
            {"stationId": 4, "orderNumber": 2, "arrivalTime": "10:30:00", "arrivalTrainNumber": "3500"},
        ],
    },
    (105, 1): {
        "scheduleId": 105, "orderId": 1,
        "nationalNumber": "4321", "commercialCategorySymbol": "KM",
        "name": "", "carrierCode": "KM",
        "stations": [
            {"stationId": 1, "orderNumber": 1, "departureTime": "07:15:00", "departureTrainNumber": "4321"},
            {"stationId": 2, "orderNumber": 2, "arrivalTime": "07:25:00", "arrivalTrainNumber": "4321"},
        ],
    },
}

# Real API: operations have actualArrival/actualDeparture as ISO timestamps, plannedSequenceNumber, no delayMinutes
MOCK_OPERATIONS = {
    (101, 1): {
        "scheduleId": 101, "orderId": 1, "trainStatus": "C",
        "stations": [
            {"stationId": 7, "plannedSequenceNumber": 1, "actualSequenceNumber": 1,
             "actualDeparture": "2026-03-05T06:35:00", "isConfirmed": True},
            {"stationId": 1, "plannedSequenceNumber": 2, "actualSequenceNumber": 2,
             "actualArrival": "2026-03-05T09:27:00", "actualDeparture": "2026-03-05T09:30:00",
             "isConfirmed": True},
            {"stationId": 4, "plannedSequenceNumber": 3, "actualSequenceNumber": 3,
             "isConfirmed": False},
        ],
    },
    (102, 1): {
        "scheduleId": 102, "orderId": 1, "trainStatus": "C",
        "stations": [
            {"stationId": 1, "plannedSequenceNumber": 1, "actualSequenceNumber": 1,
             "actualDeparture": "2026-03-05T07:00:00", "isConfirmed": True},
            {"stationId": 9, "plannedSequenceNumber": 2, "actualSequenceNumber": 2,
             "actualArrival": "2026-03-05T09:30:00", "actualDeparture": "2026-03-05T09:32:00",
             "isConfirmed": True},
            {"stationId": 8, "plannedSequenceNumber": 3, "actualSequenceNumber": 3,
             "isConfirmed": False},
        ],
    },
    (104, 1): {
        "scheduleId": 104, "orderId": 1, "trainStatus": "F",
        "stations": [
            {"stationId": 1, "plannedSequenceNumber": 1, "actualSequenceNumber": 1,
             "actualDeparture": "2026-03-05T08:00:00", "isConfirmed": True},
            {"stationId": 4, "plannedSequenceNumber": 2, "actualSequenceNumber": 2,
             "actualArrival": "2026-03-05T10:28:00", "isConfirmed": True},
        ],
    },
}
