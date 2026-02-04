import os
from dotenv import load_dotenv
from search import search_for_coverr_videos, search_for_freepik_videos
import requests

# Load environment variables
load_dotenv("../.env")

def test_coverr():
    api_key = os.getenv("COVERR_API_KEY")
    if not api_key:
        print("COVERR_API_KEY not found")
        return
    
    headers = {
        "Authorization": f"Bearer {api_key}"
    }
    qurl = "https://api.coverr.co/videos?query=nature&per_page=5"
    r = requests.get(qurl, headers=headers)
    print("Coverr status:", r.status_code)
    if r.status_code == 200:
        response = r.json()
        print("Coverr response keys:", list(response.keys()))
        if 'hits' in response:
            print("First hit keys:", list(response['hits'][0].keys()) if response['hits'] else "No hits")
            if response['hits'] and 'urls' in response['hits'][0]:
                print("URLs keys:", list(response['hits'][0]['urls'].keys()))
    
    results = search_for_coverr_videos("nature", api_key, 5, 10)
    print(f"Coverr results: {len(results)}")

def test_freepik():
    api_key = os.getenv("FREEPIK_API_KEY")
    if not api_key:
        print("FREEPIK_API_KEY not found")
        return
    
    headers = {
        "x-freepik-api-key": api_key
    }
    qurl = "https://api.freepik.com/v1/resources?term=nature&filters[type]=video&limit=5"
    r = requests.get(qurl, headers=headers)
    print("Freepik status:", r.status_code)
    if r.status_code == 200:
        response = r.json()
        print("Freepik response keys:", list(response.keys()))
        if 'data' in response:
            print("First data keys:", list(response['data'][0].keys()) if response['data'] else "No data")
            if response['data'] and 'meta' in response['data'][0]:
                print("Meta keys:", list(response['data'][0]['meta'].keys()))
                if 'available_formats' in response['data'][0]['meta']:
                    print("Available formats:", response['data'][0]['meta']['available_formats'])
    
    results = search_for_freepik_videos("nature", api_key, 5, 10)
    print(f"Freepik results: {len(results)}")

if __name__ == "__main__":
    test_coverr()
    test_freepik()

if __name__ == "__main__":
    test_coverr()
    test_freepik()