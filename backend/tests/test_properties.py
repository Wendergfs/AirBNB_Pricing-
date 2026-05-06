def test_host_can_create_and_list_properties(client, host_headers):
    payload = {
        "title": "Downtown loft",
        "description": "Design-led host property",
        "city": "Barcelona",
        "country": "Spain",
        "zone": "Eixample",
        "property_type": "Loft",
        "room_type": "Entire home/apt",
        "bedrooms": 2,
        "bathrooms": 1,
        "beds": 2,
        "guests": 4,
        "minimum_nights": 2,
        "base_occupancy_rate": 0.74,
        "review_score": 4.8,
        "review_count": 40,
        "availability_365": 220,
        "amenities": ["Wifi", "Dedicated workspace"],
        "is_superhost": True,
        "instant_book": True,
    }
    create_response = client.post("/api/v1/properties/", json=payload, headers=host_headers)
    assert create_response.status_code == 200

    list_response = client.get("/api/v1/properties/", headers=host_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["title"] == payload["title"]
