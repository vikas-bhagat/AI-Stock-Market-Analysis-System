import requests

r = requests.post('http://127.0.0.1:8000/ai-brain/analyze', json={
    'stock_symbol': 'TCS',
    'amount': 10000
})

print("Status:", r.status_code)
print("Text:", r.text[:500] if r.text else "Empty")