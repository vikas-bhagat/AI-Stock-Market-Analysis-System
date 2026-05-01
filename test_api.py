import sys
sys.path.insert(0, '.')

from app import app

with app.test_client() as client:
    import json
    response = client.post('/ai-brain/analyze',
        data=json.dumps({'stock_symbol': 'TCS', 'amount': 10000}),
        content_type='application/json')
    
    print("Status:", response.status_code)
    data = response.get_json()
    print("Response:", json.dumps(data, indent=2))