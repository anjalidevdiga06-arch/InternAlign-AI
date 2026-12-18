import tomllib
import requests

with open("app/.streamlit/secrets.toml", "rb") as file:
    secrets = tomllib.load(file)

url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

params = {
    "app_id": secrets["ADZUNA_APP_ID"],
    "app_key": secrets["ADZUNA_APP_KEY"],
    "what": "internship",
    "where": "India",
    "results_per_page": 5
}

try:
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()

    data = response.json()

    print("Adzuna API connected successfully!")
    print("Total jobs found:", data.get("count", 0))

    for job in data.get("results", []):
        print("-", job.get("title", "Untitled"))

except Exception as error:
    print("API connection failed:", error)