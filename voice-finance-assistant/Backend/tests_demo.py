"""Quick script for demo/testing the voice assistant endpoints."""
import json
import urllib.request

API = 'http://127.0.0.1:8000'

# Login demo user
req = urllib.request.Request(API + '/auth/login', data=json.dumps({'user_id': 'kailash'}).encode('utf-8'), headers={'Content-Type': 'application/json'})
resp = urllib.request.urlopen(req)
tok = json.loads(resp.read())['token']
print('token', tok)

# ask balance
req2 = urllib.request.Request(API + '/voice-assistant', data=json.dumps({'user_id':'kailash','text':'What is my balance?'}).encode('utf-8'), headers={'Content-Type':'application/json','Authorization':'Bearer '+tok})
resp2 = urllib.request.urlopen(req2)
print(resp2.read().decode())

# ask transactions
req3 = urllib.request.Request(API + '/voice-assistant', data=json.dumps({'user_id':'kailash','text':'Show my last 3 transactions'}).encode('utf-8'), headers={'Content-Type':'application/json','Authorization':'Bearer '+tok})
resp3 = urllib.request.urlopen(req3)
print(resp3.read().decode())
