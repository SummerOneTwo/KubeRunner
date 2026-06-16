import os

import pytest
import requests


@pytest.mark.skipif(
    not os.environ.get("BASE_URL"),
    reason="BASE_URL not set",
)
def test_base_url_reachable(base_url):
    response = requests.get(f"{base_url}/get", timeout=10)
    assert response.status_code == 200


def test_httpbin_status():
    url = os.environ.get("BASE_URL", "https://httpbin.org")
    response = requests.get(f"{url}/status/200", timeout=10)
    assert response.status_code == 200
