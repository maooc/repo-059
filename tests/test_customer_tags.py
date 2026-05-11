import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


class TestCustomerTags:
    def test_create_customer_with_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        customer_data = {
            "name": "Tagged Customer",
            "email": "tagged@example.com",
            "tags": ["VIP", "Enterprise", "High-Priority"]
        }

        response = client.post(
            "/api/customers/",
            json=customer_data,
            headers=headers
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Tagged Customer"
        assert data["tags"] is not None
        assert len(data["tags"]) == 3
        assert "VIP" in data["tags"]
        assert "Enterprise" in data["tags"]
        assert "High-Priority" in data["tags"]

    def test_create_customer_without_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        customer_data = {
            "name": "Untagged Customer",
            "email": "untagged@example.com"
        }

        response = client.post(
            "/api/customers/",
            json=customer_data,
            headers=headers
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tags"] is None

    def test_create_customer_with_empty_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        customer_data = {
            "name": "Empty Tags Customer",
            "email": "empty-tags@example.com",
            "tags": []
        }

        response = client.post(
            "/api/customers/",
            json=customer_data,
            headers=headers
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tags"] is None or len(data["tags"]) == 0

    def test_update_customer_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        create_response = client.post(
            "/api/customers/",
            json={
                "name": "Update Test",
                "email": "update@example.com",
                "tags": ["Old-Tag"]
            },
            headers=headers
        )
        customer_id = create_response.json()["id"]

        update_response = client.put(
            f"/api/customers/{customer_id}",
            json={
                "tags": ["New-Tag", "Another-Tag"]
            },
            headers=headers
        )

        assert update_response.status_code == 200
        data = update_response.json()
        assert "Old-Tag" not in data["tags"]
        assert "New-Tag" in data["tags"]
        assert "Another-Tag" in data["tags"]

    def test_clear_customer_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        create_response = client.post(
            "/api/customers/",
            json={
                "name": "Clear Tags Test",
                "email": "clear@example.com",
                "tags": ["Tag-To-Clear"]
            },
            headers=headers
        )
        customer_id = create_response.json()["id"]

        update_response = client.put(
            f"/api/customers/{customer_id}",
            json={
                "tags": []
            },
            headers=headers
        )

        assert update_response.status_code == 200
        data = update_response.json()
        assert data["tags"] is None or len(data["tags"]) == 0

    def test_update_other_fields_keeps_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        create_response = client.post(
            "/api/customers/",
            json={
                "name": "Keep Tags Test",
                "email": "keep@example.com",
                "tags": ["Keep-This-Tag"]
            },
            headers=headers
        )
        customer_id = create_response.json()["id"]

        update_response = client.put(
            f"/api/customers/{customer_id}",
            json={
                "phone": "555-1234"
            },
            headers=headers
        )

        assert update_response.status_code == 200
        data = update_response.json()
        assert data["phone"] == "555-1234"
        assert "Keep-This-Tag" in data["tags"]

    def test_filter_by_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "VIP Customer",
                "email": "vip@example.com",
                "tags": ["VIP", "Enterprise"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Regular Customer",
                "email": "regular@example.com",
                "tags": ["Regular"]
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?tags=VIP&tags=Enterprise",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "VIP Customer"

    def test_filter_by_nonexistent_tag_returns_empty(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "Test Customer",
                "email": "test@example.com",
                "tags": ["Existing-Tag"]
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?tags=NonExistentTag",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 0

    def test_exclude_tags_filter(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "Churned Customer",
                "email": "churned@example.com",
                "tags": ["Churned"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Active Customer",
                "email": "active@example.com",
                "tags": ["Active"]
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?exclude_tags=Churned",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        names = [item["name"] for item in data["items"]]
        assert "Active Customer" in names
        assert "Churned Customer" not in names

    def test_has_tags_filter_true(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "With Tags",
                "email": "with-tags@example.com",
                "tags": ["Has-Tag"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Without Tags",
                "email": "without-tags@example.com"
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?has_tags=true",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        names = [item["name"] for item in data["items"]]
        assert "With Tags" in names
        assert "Without Tags" not in names

    def test_has_tags_filter_false(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "With Tags 2",
                "email": "with-tags-2@example.com",
                "tags": ["Has-Tag"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Without Tags 2",
                "email": "without-tags-2@example.com"
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?has_tags=false",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        names = [item["name"] for item in data["items"]]
        assert "Without Tags 2" in names
        assert "With Tags 2" not in names

    def test_tenant_isolation_for_tags(self, client: TestClient, setup_test_data):
        tenant1_headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        tenant2_headers = {"X-Tenant-Id": "2", "X-User-Id": "2"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "Tenant1 VIP",
                "email": "t1-vip@example.com",
                "tags": ["VIP"]
            },
            headers=tenant1_headers
        )
        
        client.post(
            "/api/customers/",
            json={
                "name": "Tenant2 VIP",
                "email": "t2-vip@example.com",
                "tags": ["VIP"]
            },
            headers=tenant2_headers
        )

        tenant1_response = client.get(
            "/api/customers/?tags=VIP",
            headers=tenant1_headers
        )
        tenant2_response = client.get(
            "/api/customers/?tags=VIP",
            headers=tenant2_headers
        )

        assert tenant1_response.status_code == 200
        assert tenant2_response.status_code == 200
        
        tenant1_data = tenant1_response.json()
        tenant2_data = tenant2_response.json()
        
        assert len(tenant1_data["items"]) == 1
        assert len(tenant2_data["items"]) == 1
        assert tenant1_data["items"][0]["name"] == "Tenant1 VIP"
        assert tenant2_data["items"][0]["name"] == "Tenant2 VIP"

    def test_customer_detail_includes_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        create_response = client.post(
            "/api/customers/",
            json={
                "name": "Detail Test",
                "email": "detail@example.com",
                "tags": ["Detail-Tag-1", "Detail-Tag-2"]
            },
            headers=headers
        )
        customer_id = create_response.json()["id"]

        detail_response = client.get(
            f"/api/customers/{customer_id}",
            headers=headers
        )

        assert detail_response.status_code == 200
        data = detail_response.json()
        assert data["tags"] is not None
        assert len(data["tags"]) == 2
        assert "Detail-Tag-1" in data["tags"]
        assert "Detail-Tag-2" in data["tags"]

    def test_combined_tag_filters(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "VIP Active",
                "email": "vip-active@example.com",
                "tags": ["VIP", "Active"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "VIP Churned",
                "email": "vip-churned@example.com",
                "tags": ["VIP", "Churned"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Regular Active",
                "email": "regular-active@example.com",
                "tags": ["Regular", "Active"]
            },
            headers=headers
        )

        response = client.get(
            "/api/customers/?tags=VIP&exclude_tags=Churned",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "VIP Active"
