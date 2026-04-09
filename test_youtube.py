import requests, json
from dotenv import load_dotenv
import os

load_dotenv()
key = os.getenv('YOUTUBE_API_KEY')
print('Key:', key[:15] + '...' if key else 'NOT FOUND')

try:
    resp = requests.get('https://www.googleapis.com/youtube/v3/search', params={
        'part': 'snippet', 'q': 'python tutorial for beginners',
        'type': 'video', 'maxResults': 2, 'key': key
    }, timeout=10)
    print('Status:', resp.status_code)
    data = resp.json()
    if 'error' in data:
        print('API Error:', data['error']['message'])
    else:
        for item in data.get('items', []):
            title = item['snippet']['title'].encode('ascii', 'ignore').decode()
            print('-', title)
            print(' ', 'https://www.youtube.com/watch?v=' + item['id']['videoId'])
        print('SUCCESS - YouTube API is working!')
except Exception as e:
    print('Exception:', type(e).__name__, str(e))
