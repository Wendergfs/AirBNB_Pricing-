def test_assistant_returns_structured_answer(client, host_headers):
    predict_payload = {
        "city": "Dubai",
        "country": "United Arab Emirates",
        "zone": "Dubai Marina",
        "property_type": "Apartment",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 2,
        "beds": 2,
        "guests": 4,
        "minimum_nights": 2,
        "review_score": 4.5,
        "review_count": 30,
        "availability_365": 240,
        "base_occupancy_rate": 0.69,
        "season": "high",
        "amenities": ["Wifi", "Pool"],
        "superhost": True,
        "instant_book": True,
    }
    client.post("/api/v1/pricing/predict", json=predict_payload, headers=host_headers)
    response = client.post("/api/v1/assistant/chat", json={"message": "How can I increase revenue?"}, headers=host_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["answer"]
    assert isinstance(data["insights"], list)
    assert data.get("intent") in ("revenue", "llm")
    assert data.get("generator") in ("llm", "rules")

    nav = client.post("/api/v1/assistant/chat", json={"message": "Where is Host studio in the app?"}, headers=host_headers)
    assert nav.status_code == 200
    assert nav.json().get("intent") in ("navigation", "llm")


def test_assistant_enforces_host_investor_boundary(client, host_headers):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Which neighborhood has the best ROI for an investor acquisition?"},
        headers=host_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["generator"] == "policy"
    assert data["intent"] == "host_investor_boundary"
    assert "Host view" in data["answer"]


def test_assistant_rejects_off_topic_questions(client, investor_headers):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Write me a recipe for pasta carbonara"},
        headers=investor_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["generator"] == "policy"
    assert data["intent"] == "off_topic"


def test_assistant_accepts_tunisian_arabic_project_question(client, host_headers):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "شنوة السعر المناسب لدار كراء في تونس؟"},
        headers=host_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"]
    assert data["generator"] in ("llm", "rules")


def test_assistant_rules_fallback_uses_selected_language_and_direct_answer(client, admin_headers):
    response = client.post(
        "/api/v1/assistant/chat",
        json={
            "message": "How should I think about host vs investor mix when reviewing accounts in Admin?",
            "language": "fr-FR",
        },
        headers=admin_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["generator"] in ("llm", "rules")
    assert data["intent"] in ("admin_user_mix", "llm")
    assert "Grounded lines" not in data["answer"]
    if data["generator"] == "rules":
        assert "hotes vs investisseurs" in data["answer"]
