import requests

def test_rendering():
    session = requests.Session()
    base_url = "http://127.0.0.1:8000"
    
    # 1. Register/Login
    username = "diagnose_user"
    password = "password123"
    
    print(f"Checking if user '{username}' can login...")
    r = session.post(f"{base_url}/login", data={"username": username, "password": password})
    
    if "Invalid" in r.text or "Login" in r.text:
        print(f"User '{username}' not found. Registering...")
        session.post(f"{base_url}/register", data={
            "username": username,
            "email": f"{username}@example.com",
            "password": password
        })
        print("Login retry...")
        r = session.post(f"{base_url}/login", data={"username": username, "password": password})
    
    # 2. Add a stock to ensure the portfolio is not empty
    print("Adding RELIANCE.NS to portfolio...")
    session.post(f"{base_url}/buy", data={
        "symbol": "RELIANCE.NS",
        "quantity": "10",
        "asset_type": "STOCK"
    })

    # 3. Fetch Portfolio Page
    print("Fetching Portfolio Hub...")
    r = session.get(f"{base_url}/portfolio")
    
    print(f"Final URL: {r.url}")
    print(f"Status Code: {r.status_code}")
    
    # 4. Comprehensive Tag Inspection
    tags_to_check = [
        "Total Investment",
        "Current Value",
        "Total P&L",
        "Rs"
    ]
    
    for tag in tags_to_check:
        if tag in r.text:
            idx = r.text.find(tag)
            print(f"\nFOUND '{tag}':")
            snippet = r.text[idx-20:idx+150].strip()
            # Replace rupee symbol for terminal safety
            print(snippet.replace("\u20b9", "Rupee"))
        else:
            print(f"\nNOT FOUND: '{tag}'")

if __name__ == "__main__":
    test_rendering()
