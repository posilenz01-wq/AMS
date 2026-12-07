import requests
import json
import uuid

# Base URL for the API
BASE_URL = "http://localhost:8000/api/v1"

# Test company ID - replace with a valid company ID from your database
COMPANY_ID = "321cedb2-2511-4358-8326-95e47f4b483d"  # Example UUID

def test_create_role_with_name():
    """Test creating a role with a valid name."""
    url = f"{BASE_URL}/users/roles/companies/{COMPANY_ID}/roles/"
    
    # Data with required 'name' field
    data = {
        "name": f"Test Role {uuid.uuid4()}",
        "description": "A test role created by the test script"
    }
    
    # Make the request
    response = requests.post(url, json=data)
    
    # Print the response
    print("\n=== Test: Create Role With Name ===")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Assert the response
    assert response.status_code == 201, f"Expected status code 201, got {response.status_code}"
    assert "id" in response.json(), "Response should contain 'id'"
    assert response.json()["name"] == data["name"], "Response name should match request name"
    
    return response.json()

def test_create_role_without_name():
    """Test creating a role without a name (should fail)."""
    url = f"{BASE_URL}/users/roles/companies/{COMPANY_ID}/roles/"
    
    # Data without required 'name' field
    data = {
        "description": "A test role without a name"
    }
    
    # Make the request
    response = requests.post(url, json=data)
    
    # Print the response
    print("\n=== Test: Create Role Without Name ===")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Assert the response
    assert response.status_code == 400, f"Expected status code 400, got {response.status_code}"
    assert "name" in response.json(), "Response should contain 'name' error"
    
    return response.json()

def test_get_roles():
    """Test getting all roles for a company."""
    url = f"{BASE_URL}/users/roles/companies/{COMPANY_ID}/roles/"
    
    # Make the request
    response = requests.get(url)
    
    # Print the response
    print("\n=== Test: Get Roles ===")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json()[:2], indent=2)}")  # Show only first 2 roles
    print(f"Total Roles: {len(response.json())}")
    
    # Assert the response
    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
    assert isinstance(response.json(), list), "Response should be a list"
    
    return response.json()

if __name__ == "__main__":
    print("Running Role API Tests...")
    
    # Run the tests
    test_get_roles()
    created_role = test_create_role_with_name()
    test_create_role_without_name()
    
    print("\nAll tests completed!")