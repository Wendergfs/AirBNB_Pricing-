def test_pricing_prediction_returns_advanced_contract(client, host_headers):
    payload = {
        "city": "New York",
        "country": "United States",
        "zone": "Manhattan",
        "property_type": "Apartment",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 1,
        "beds": 2,
        "guests": 4,
        "minimum_nights": 2,
        "review_score": 4.7,
        "review_count": 55,
        "availability_365": 210,
        "base_occupancy_rate": 0.72,
        "season": "shoulder",
        "amenities": ["Wifi", "Dedicated workspace", "Free parking"],
        "superhost": True,
        "instant_book": True,
    }
    response = client.post("/api/v1/pricing/predict", json=payload, headers=host_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["predicted_price_local"] > 0
    assert data["confidence_interval"]["low"] < data["confidence_interval"]["high"]
    assert data["competitiveness_score"] > 0
    assert data["revenue_estimate"]["projected_monthly_revenue"] > 0
    assert len(data["forecast"]) == 6
    assert "top_positive" in data["explanation"]


def test_pricing_simulator_returns_scenarios(client):
    payload = {
        "baseline": {
            "city": "London",
            "country": "United Kingdom",
            "zone": "Camden",
            "property_type": "Apartment",
            "room_type": "Entire home/apt",
            "bedrooms": 1,
            "bathrooms": 1,
            "beds": 1,
            "guests": 2,
            "minimum_nights": 2,
            "review_score": 4.6,
            "review_count": 22,
            "availability_365": 180,
            "base_occupancy_rate": 0.7,
            "season": "shoulder",
            "amenities": ["Wifi"],
            "superhost": False,
            "instant_book": False,
        },
        "scenarios": [
            {"name": "Add workspace", "overrides": {"amenities": ["Wifi", "Dedicated workspace"]}},
            {"name": "Raise capacity", "overrides": {"guests": 3, "beds": 2}},
        ],
    }
    response = client.post("/api/v1/pricing/simulate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data["scenarios"]) == 2
    assert data["baseline"]["predicted_price_local"] > 0


def test_reference_endpoints_expose_dropdown_data(client):
    cities_response = client.get("/api/v1/cities")
    assert cities_response.status_code == 200
    assert any(item["value"] == "New York" for item in cities_response.json())

    zones_response = client.get("/api/v1/zones", params={"city": "New York"})
    assert zones_response.status_code == 200
    assert any(item["value"] == "Manhattan" for item in zones_response.json())

    property_types_response = client.get("/api/v1/property-types")
    assert property_types_response.status_code == 200
    assert any(item["value"] == "Apartment" for item in property_types_response.json())
