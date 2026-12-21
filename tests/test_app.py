import pytest

from app import create_app


@pytest.fixture
def app():

    app = create_app()

    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False
    )

    return app


@pytest.fixture
def client(app):

    return app.test_client()


# TEST 1: APPLICATION CREATION
def test_application_starts(app):

    assert app is not None

    assert app.config["TESTING"] is True


# TEST 2: LOGIN PAGE
def test_login_page(client):

    response = client.get("/auth/login")

    assert response.status_code == 200


# TEST 3: HEALTH CHECK
def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.get_json()

    assert data is not None

    assert data["status"] == "healthy"

    assert data["database"] == "connected"


# TEST 4: ADMIN ACCESS PROTECTION
def test_admin_requires_login(client):

    response = client.get("/admin/")

    assert response.status_code == 302

    assert "/auth/login" in response.headers["Location"]


# TEST 5: IMPORTANT ROUTES
def test_application_routes_registered(app):

    endpoints = {
        rule.endpoint
        for rule in app.url_map.iter_rules()
    }

    expected_routes = {
        "auth.login",
        "orders.shop",
        "orders.view_cart",
        "admin.dashboard",
        "admin.manage_orders",
        "admin.sales_reports",
        "admin.manage_customers"
    }

    for route in expected_routes:

        assert route in endpoints, (
            f"Missing application route: {route}"
        )