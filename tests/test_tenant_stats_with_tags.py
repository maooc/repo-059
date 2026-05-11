import pytest
from fastapi.testclient import TestClient


class TestTenantStatsWithTags:
    def test_stats_includes_untagged_customers(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "With Tags",
                "email": "with-tags@example.com",
                "tags": ["VIP"]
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
            "/api/stats/",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "untagged_customers" in data
        assert data["untagged_customers"] >= 1

    def test_stats_includes_tags_stats(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "VIP 1",
                "email": "vip1@example.com",
                "tags": ["VIP"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "VIP 2",
                "email": "vip2@example.com",
                "tags": ["VIP"]
            },
            headers=headers
        )
        client.post(
            "/api/customers/",
            json={
                "name": "Enterprise 1",
                "email": "ent1@example.com",
                "tags": ["Enterprise"]
            },
            headers=headers
        )

        response = client.get(
            "/api/stats/",
            headers=headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "tags_stats" in data
        assert isinstance(data["tags_stats"], list)
        
        tags_dict = {item["tag"]: item["count"] for item in data["tags_stats"]}
        assert "VIP" in tags_dict
        assert tags_dict["VIP"] == 2
        assert "Enterprise" in tags_dict
        assert tags_dict["Enterprise"] == 1

    def test_tag_stats_tenant_isolation(self, client: TestClient, setup_test_data):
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
        client.post(
            "/api/customers/",
            json={
                "name": "Tenant2 VIP 2",
                "email": "t2-vip2@example.com",
                "tags": ["VIP"]
            },
            headers=tenant2_headers
        )

        tenant1_response = client.get("/api/stats/", headers=tenant1_headers)
        tenant2_response = client.get("/api/stats/", headers=tenant2_headers)

        assert tenant1_response.status_code == 200
        assert tenant2_response.status_code == 200

        t1_data = tenant1_response.json()
        t2_data = tenant2_response.json()

        t1_tags_dict = {item["tag"]: item["count"] for item in t1_data["tags_stats"]}
        t2_tags_dict = {item["tag"]: item["count"] for item in t2_data["tags_stats"]}

        assert t1_tags_dict.get("VIP", 0) == 1
        assert t2_tags_dict.get("VIP", 0) == 2

    def test_tags_stats_ordered_by_count_desc(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        for i in range(5):
            client.post(
                "/api/customers/",
                json={
                    "name": f"Common {i}",
                    "email": f"common{i}@example.com",
                    "tags": ["Common"]
                },
                headers=headers
            )
        
        for i in range(3):
            client.post(
                "/api/customers/",
                json={
                    "name": f"Rare {i}",
                    "email": f"rare{i}@example.com",
                    "tags": ["Rare"]
                },
                headers=headers
            )

        response = client.get("/api/stats/", headers=headers)
        data = response.json()
        
        tags_stats = data["tags_stats"]
        assert len(tags_stats) >= 2
        assert tags_stats[0]["tag"] == "Common"
        assert tags_stats[0]["count"] == 5
        assert tags_stats[1]["tag"] == "Rare"
        assert tags_stats[1]["count"] == 3

    def test_untagged_customers_only_counts_without_tags(self, client: TestClient, setup_test_data):
        headers = {"X-Tenant-Id": "1", "X-User-Id": "1"}
        
        client.post(
            "/api/customers/",
            json={
                "name": "Has Tags",
                "email": "has-tags@example.com",
                "tags": ["Some-Tag"]
            },
            headers=headers
        )
        
        client.post(
            "/api/customers/",
            json={
                "name": "Empty Tags",
                "email": "empty-tags@example.com",
                "tags": []
            },
            headers=headers
        )
        
        client.post(
            "/api/customers/",
            json={
                "name": "No Tags Field",
                "email": "no-tags@example.com"
            },
            headers=headers
        )

        response = client.get("/api/stats/", headers=headers)
        data = response.json()
        
        assert data["untagged_customers"] >= 2
