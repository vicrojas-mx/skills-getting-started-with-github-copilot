from collections.abc import Iterator
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client() -> Iterator[TestClient]:
    original_participants = {
        activity_name: details["participants"][:]
        for activity_name, details in activities.items()
    }

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        for activity_name, participants in original_participants.items():
            activities[activity_name]["participants"] = participants


def test_get_activities_returns_activity_details(client: TestClient) -> None:
    # Arrange
    expected_activity = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    activity = response.json()[expected_activity]
    assert "description" in activity
    assert "schedule" in activity
    assert "max_participants" in activity
    assert "participants" in activity


def test_signup_adds_participant(client: TestClient) -> None:
    # Arrange
    activity_name = "Soccer Team"
    email = "new-student@example.edu"
    signup_url = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.post(signup_url, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    assert email in client.get("/activities").json()[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(client: TestClient) -> None:
    # Arrange
    activity_name = "Soccer Team"
    email = "duplicate-student@example.edu"
    signup_url = f"/activities/{quote(activity_name, safe='')}/signup"
    first_signup = client.post(signup_url, params={"email": email})
    assert first_signup.status_code == 200

    # Act
    response = client.post(signup_url, params={"email": email})

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"


def test_signup_rejects_unknown_activity(client: TestClient) -> None:
    # Arrange
    activity_name = "Unknown Activity"
    signup_url = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.post(signup_url, params={"email": "student@example.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant_and_duplicate_entries(client: TestClient) -> None:
    # Arrange
    activity_name = "Soccer Team"
    email = "registered-student@example.edu"
    activities[activity_name]["participants"] = [
        "other-student@example.edu",
        email,
        email,
    ]
    unregister_url = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(unregister_url, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert client.get("/activities").json()[activity_name]["participants"] == [
        "other-student@example.edu"
    ]


def test_unregister_rejects_unregistered_participant(client: TestClient) -> None:
    # Arrange
    activity_name = "Soccer Team"
    email = "not-registered@example.edu"
    unregister_url = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(unregister_url, params={"email": email})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client: TestClient) -> None:
    # Arrange
    activity_name = "Unknown Activity"
    unregister_url = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(unregister_url, params={"email": "student@example.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
