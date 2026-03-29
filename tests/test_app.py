"""
Tests for the Mergington High School Activities API

Uses AAA (Arrange-Act-Assert) pattern with per-test isolation
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture
def client():
    """Provide a TestClient for the FastAPI app"""
    return TestClient(app)


@pytest.fixture
def clean_activities(monkeypatch):
    """
    Provide clean activities data for each test
    Uses monkeypatch to isolate tests from each other
    """
    test_activities = {
        "Chess Club": {
            "description": "Learn strategies and compete in chess tournaments",
            "schedule": "Fridays, 3:30 PM - 5:00 PM",
            "max_participants": 12,
            "participants": ["michael@mergington.edu"]
        },
        "Programming Class": {
            "description": "Learn programming fundamentals and build software projects",
            "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
            "max_participants": 20,
            "participants": ["emma@mergington.edu"]
        },
        "Gym Class": {
            "description": "Physical education and sports activities",
            "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
            "max_participants": 30,
            "participants": []
        },
    }
    
    # Monkeypatch the app's activities with test data
    monkeypatch.setattr("src.app.activities", test_activities)
    return test_activities


# ============================================================================
# GET /activities Tests
# ============================================================================

class TestGetActivities:
    """Tests for retrieving all activities"""

    def test_get_activities_success(self, client, clean_activities):
        """Test successfully retrieving all activities"""
        # Arrange
        expected_count = 3

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data) == expected_count
        assert "Chess Club" in data
        assert "Programming Class" in data
        assert "Gym Class" in data

    def test_get_activities_contains_required_fields(self, client, clean_activities):
        """Test that activities contain all required fields"""
        # Arrange
        required_fields = ["description", "schedule", "max_participants", "participants"]

        # Act
        response = client.get("/activities")
        data = response.json()

        # Assert
        assert response.status_code == 200
        for activity_name, activity_data in data.items():
            for field in required_fields:
                assert field in activity_data, f"Missing field '{field}' in {activity_name}"

    def test_get_activities_participants_is_list(self, client, clean_activities):
        """Test that participants field is always a list"""
        # Arrange / Act
        response = client.get("/activities")
        data = response.json()

        # Assert
        assert response.status_code == 200
        for activity_name, activity_data in data.items():
            assert isinstance(activity_data["participants"], list), \
                f"Participants for {activity_name} should be a list"


# ============================================================================
# POST /activities/{activity_name}/signup Tests
# ============================================================================

class TestSignupForActivity:
    """Tests for signing up a student for an activity"""

    def test_signup_success(self, client, clean_activities):
        """Test successfully signing up a new student"""
        # Arrange
        activity_name = "Chess Club"
        email = "newstudent@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert email in data["message"]
        assert activity_name in data["message"]
        assert email in clean_activities[activity_name]["participants"]

    def test_signup_increases_participant_count(self, client, clean_activities):
        """Test that signup increases the participant count"""
        # Arrange
        activity_name = "Gym Class"
        email = "student@mergington.edu"
        initial_count = len(clean_activities[activity_name]["participants"])

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        assert len(clean_activities[activity_name]["participants"]) == initial_count + 1

    def test_signup_duplicate_email_returns_400(self, client, clean_activities):
        """Test that signing up with duplicate email returns 400"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"  # Already registered

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "already signed up" in data["detail"].lower()

    def test_signup_nonexistent_activity_returns_404(self, client, clean_activities):
        """Test that signing up for non-existent activity returns 404"""
        # Arrange
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    def test_signup_multiple_students_same_activity(self, client, clean_activities):
        """Test that multiple different students can sign up for same activity"""
        # Arrange
        activity_name = "Gym Class"
        email1 = "student1@mergington.edu"
        email2 = "student2@mergington.edu"

        # Act
        response1 = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email1}
        )
        response2 = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email2}
        )

        # Assert
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert email1 in clean_activities[activity_name]["participants"]
        assert email2 in clean_activities[activity_name]["participants"]


# ============================================================================
# DELETE /activities/{activity_name}/unregister Tests
# ============================================================================

class TestUnregisterFromActivity:
    """Tests for unregistering a student from an activity"""

    def test_unregister_success(self, client, clean_activities):
        """Test successfully unregistering a student"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"
        assert email in clean_activities[activity_name]["participants"]

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert email in data["message"]
        assert activity_name in data["message"]
        assert email not in clean_activities[activity_name]["participants"]

    def test_unregister_decreases_participant_count(self, client, clean_activities):
        """Test that unregister decreases the participant count"""
        # Arrange
        activity_name = "Programming Class"
        email = "emma@mergington.edu"
        initial_count = len(clean_activities[activity_name]["participants"])

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        assert len(clean_activities[activity_name]["participants"]) == initial_count - 1

    def test_unregister_nonexistent_activity_returns_404(self, client, clean_activities):
        """Test that unregistering from non-existent activity returns 404"""
        # Arrange
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    def test_unregister_not_signed_up_returns_400(self, client, clean_activities):
        """Test that unregistering student not signed up returns 400"""
        # Arrange
        activity_name = "Gym Class"
        email = "notstudent@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "not signed up" in data["detail"].lower()

    def test_unregister_multiple_times_second_fails(self, client, clean_activities):
        """Test that unregistering same student twice fails on second attempt"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # Act - first unregister
        response1 = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Act - second unregister
        response2 = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response1.status_code == 200
        assert response2.status_code == 400


# ============================================================================
# GET / (Root) Tests
# ============================================================================

class TestRootEndpoint:
    """Tests for the root endpoint"""

    def test_root_redirects_to_static(self, client):
        """Test that root endpoint redirects to static index"""
        # Arrange / Act
        response = client.get("/", follow_redirects=False)

        # Assert
        assert response.status_code == 307
        assert "/static/index.html" in response.headers["location"]

    def test_root_redirect_location_is_correct(self, client):
        """Test that redirect points to the correct static file"""
        # Arrange / Act
        response = client.get("/", follow_redirects=True)

        # Assert - Following redirect should get the HTML file
        assert response.status_code == 200
        assert b"Mergington High School" in response.content


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Integration tests combining multiple operations"""

    def test_signup_then_unregister_workflow(self, client, clean_activities):
        """Test complete signup and unregister workflow"""
        # Arrange
        activity_name = "Gym Class"
        email = "workflow@mergington.edu"

        # Act - Sign up
        signup_response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert - Signup success
        assert signup_response.status_code == 200
        assert email in clean_activities[activity_name]["participants"]

        # Act - Unregister
        unregister_response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert - Unregister success
        assert unregister_response.status_code == 200
        assert email not in clean_activities[activity_name]["participants"]

    def test_signup_after_unregister_allows_same_email(self, client, clean_activities):
        """Test that a student can re-signup after unregistering"""
        # Arrange
        activity_name = "Gym Class"
        email = "flaky@mergington.edu"

        # Act - Sign up
        signup1 = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Act - Unregister
        unregister = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Act - Sign up again
        signup2 = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert signup1.status_code == 200
        assert unregister.status_code == 200
        assert signup2.status_code == 200
        assert email in clean_activities[activity_name]["participants"]

    def test_activities_list_reflects_changes(self, client, clean_activities):
        """Test that GET /activities reflects signup/unregister changes"""
        # Arrange
        activity_name = "Gym Class"
        email = "tracker@mergington.edu"

        # Act - Get initial count
        response1 = client.get("/activities")
        initial_count = len(response1.json()[activity_name]["participants"])

        # Act - Sign up
        client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Act - Get count after signup
        response2 = client.get("/activities")
        after_signup_count = len(response2.json()[activity_name]["participants"])

        # Act - Unregister
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Act - Get count after unregister
        response3 = client.get("/activities")
        after_unregister_count = len(response3.json()[activity_name]["participants"])

        # Assert
        assert after_signup_count == initial_count + 1
        assert after_unregister_count == initial_count
