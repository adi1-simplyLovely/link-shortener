import requests

url = "http://localhost:8000/links/"
headers = {
    "X-API-Key": "DEBUG_SECRET_123",
    "Content-Type": "application/json"
}
data = {
    "original_url": "https://github.com",
    "tags": ["victory", "docker"]
}

response = requests.post(url, json=data, headers=headers)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
