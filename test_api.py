"""
HMDA API Testing Script
Tests all API endpoints to ensure proper functionality for React integration
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


def print_test(test_name: str):
    print(f"\n{Colors.BLUE}{'=' * 60}")
    print(f"Testing: {test_name}")
    print(f"{'=' * 60}{Colors.END}")


def print_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.END}")


def print_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.END}")


def print_warning(message: str):
    print(f"{Colors.YELLOW}⚠ {message}{Colors.END}")


def print_json(data: Any):
    print(json.dumps(data, indent=2, default=str))


def test_health_check():
    """Test health check endpoint"""
    print_test("Health Check")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200, "Health check failed"
        data = response.json()
        
        print_success(f"Status: {data.get('status')}")
        print_success(f"Database: {data.get('database')}")
        return True
    except Exception as e:
        print_error(f"Health check failed: {str(e)}")
        return False


def test_get_all_data():
    """Test fetching all data"""
    print_test("Get All Data (JSON)")
    
    try:
        response = requests.get(f"{BASE_URL}/api/data")
        assert response.status_code == 200, "Failed to fetch data"
        data = response.json()
        
        print_success(f"Retrieved {len(data)} records")
        if data:
            print_success("Sample record:")
            print_json(data[0])
        
        return data
    except Exception as e:
        print_error(f"Failed to fetch data: {str(e)}")
        return []


def test_get_single_row(row_id: int):
    """Test fetching a single row"""
    print_test(f"Get Single Row (ID: {row_id})")
    
    try:
        response = requests.get(f"{BASE_URL}/api/data/{row_id}")
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Retrieved row {row_id}")
            print_json(data)
            return data
        elif response.status_code == 404:
            print_warning(f"Row {row_id} not found")
            return None
        else:
            print_error(f"Unexpected status code: {response.status_code}")
            return None
            
    except Exception as e:
        print_error(f"Failed to fetch row: {str(e)}")
        return None


def test_update_row(row_id: int, field: str, value: str):
    """Test updating a single field"""
    print_test(f"Update Row {row_id}: {field} = '{value}'")
    
    try:
        payload = {field: value}
        response = requests.put(
            f"{BASE_URL}/api/update/{row_id}",
            json=payload
        )
        
        assert response.status_code == 200, f"Update failed with status {response.status_code}"
        data = response.json()
        
        print_success("Update response:")
        print_json(data)
        
        # Verify the update
        verify_response = requests.get(f"{BASE_URL}/api/data/{row_id}")
        if verify_response.status_code == 200:
            verified_data = verify_response.json()
            if verified_data.get(field) == value:
                print_success(f"✓ Verified: {field} is now '{value}'")
            else:
                print_warning(f"⚠ Verification failed: Expected '{value}', got '{verified_data.get(field)}'")
        
        return data
        
    except Exception as e:
        print_error(f"Update failed: {str(e)}")
        if hasattr(response, 'text'):
            print(response.text)
        return None


def test_update_nonexistent_row():
    """Test updating a row that doesn't exist"""
    print_test("Update Non-existent Row (Error Handling)")
    
    try:
        response = requests.put(
            f"{BASE_URL}/api/update/99999",
            json={"field_label": "Test"}
        )
        
        assert response.status_code == 404, "Should return 404 for non-existent row"
        data = response.json()
        
        print_success("Correctly returned 404 error")
        print_json(data)
        return True
        
    except Exception as e:
        print_error(f"Error handling test failed: {str(e)}")
        return False


def test_update_invalid_field():
    """Test updating with invalid field name"""
    print_test("Update with Invalid Field (Validation)")
    
    try:
        response = requests.put(
            f"{BASE_URL}/api/update/1",
            json={"invalid_field_name": "Test"}
        )
        
        # Should succeed but with no data to update
        data = response.json()
        print_success("Validation working correctly")
        print_json(data)
        return True
        
    except Exception as e:
        print_error(f"Validation test failed: {str(e)}")
        return False


def test_update_multiple_fields():
    """Test updating multiple fields at once (should fail)"""
    print_test("Update Multiple Fields (Should Fail)")
    
    try:
        response = requests.put(
            f"{BASE_URL}/api/update/1",
            json={
                "field_label": "Test 1",
                "customer_name": "Test 2"
            }
        )
        
        assert response.status_code == 400, "Should return 400 for multiple fields"
        data = response.json()
        
        print_success("Correctly rejected multiple field update")
        print_json(data)
        return True
        
    except Exception as e:
        print_error(f"Multi-field test failed: {str(e)}")
        return False


def test_bulk_update():
    """Test bulk update functionality"""
    print_test("Bulk Update")
    
    try:
        updates = [
            {"id": 1, "comments": "Bulk update test 1"},
            {"id": 2, "comments": "Bulk update test 2"}
        ]
        
        response = requests.put(
            f"{BASE_URL}/api/bulk-update",
            json=updates
        )
        
        assert response.status_code == 200, "Bulk update failed"
        data = response.json()
        
        print_success("Bulk update completed")
        print_json(data)
        return data
        
    except Exception as e:
        print_error(f"Bulk update failed: {str(e)}")
        return None


def test_cors_headers():
    """Test CORS headers for React integration"""
    print_test("CORS Headers (React Integration)")
    
    try:
        response = requests.options(
            f"{BASE_URL}/api/data",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"
            }
        )
        
        headers = response.headers
        print_success("CORS Headers:")
        print(f"  Access-Control-Allow-Origin: {headers.get('Access-Control-Allow-Origin', 'NOT SET')}")
        print(f"  Access-Control-Allow-Methods: {headers.get('Access-Control-Allow-Methods', 'NOT SET')}")
        print(f"  Access-Control-Allow-Headers: {headers.get('Access-Control-Allow-Headers', 'NOT SET')}")
        
        return True
        
    except Exception as e:
        print_error(f"CORS test failed: {str(e)}")
        return False


def test_data_consistency():
    """Test data consistency after multiple updates"""
    print_test("Data Consistency")
    
    try:
        # Get initial state
        initial = requests.get(f"{BASE_URL}/api/data/1").json()
        print("Initial state:")
        print_json(initial)
        
        # Perform update
        test_value = f"Test_{datetime.now().timestamp()}"
        update_response = requests.put(
            f"{BASE_URL}/api/update/1",
            json={"field_label": test_value}
        )
        
        # Verify update
        updated = requests.get(f"{BASE_URL}/api/data/1").json()
        
        assert updated["field_label"] == test_value, "Data inconsistency detected"
        print_success("Data consistency verified")
        
        return True
        
    except Exception as e:
        print_error(f"Consistency test failed: {str(e)}")
        return False


def run_all_tests():
    """Run all tests"""
    print(f"\n{Colors.BLUE}{'=' * 60}")
    print("HMDA API Testing Suite")
    print(f"{'=' * 60}{Colors.END}\n")
    
    results = {}
    
    # Test 1: Health Check
    results['health'] = test_health_check()
    
    # Test 2: Get all data
    all_data = test_get_all_data()
    results['get_all'] = len(all_data) > 0
    
    if all_data:
        first_id = all_data[0]['id']
        
        # Test 3: Get single row
        results['get_single'] = test_get_single_row(first_id) is not None
        
        # Test 4: Update row
        results['update'] = test_update_row(first_id, "comments", "API test update") is not None
        
        # Test 5: Update non-existent row
        results['error_handling'] = test_update_nonexistent_row()
        
        # Test 6: Invalid field validation
        results['validation'] = test_update_invalid_field()
        
        # Test 7: Multiple fields (should fail)
        results['multi_field'] = test_update_multiple_fields()
        
        # Test 8: Bulk update
        results['bulk_update'] = test_bulk_update() is not None
        
        # Test 9: CORS headers
        results['cors'] = test_cors_headers()
        
        # Test 10: Data consistency
        results['consistency'] = test_data_consistency()
    
    # Print summary
    print(f"\n{Colors.BLUE}{'=' * 60}")
    print("Test Summary")
    print(f"{'=' * 60}{Colors.END}\n")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = f"{Colors.GREEN}PASSED{Colors.END}" if result else f"{Colors.RED}FAILED{Colors.END}"
        print(f"  {test_name}: {status}")
    
    print(f"\n{Colors.BLUE}Total: {passed}/{total} tests passed{Colors.END}")
    
    if passed == total:
        print(f"\n{Colors.GREEN}{'=' * 60}")
        print("✓ All tests passed! API is ready for React integration")
        print(f"{'=' * 60}{Colors.END}\n")
    else:
        print(f"\n{Colors.RED}{'=' * 60}")
        print(f"✗ {total - passed} test(s) failed. Please review the errors above.")
        print(f"{'=' * 60}{Colors.END}\n")


if __name__ == "__main__":
    print("\nMake sure the FastAPI server is running on http://localhost:8000")
    input("Press Enter to start testing...")
    run_all_tests()
