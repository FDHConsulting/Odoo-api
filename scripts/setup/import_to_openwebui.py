#!/usr/bin/env python3
"""
Import Odoo To-Do Function into OpenWebUI
Similar to how N8N Pipe was imported
"""

import requests
import json
import sys

# Read the openwebui_function.py file
with open('openwebui_function.py', 'r') as f:
    function_code = f.read()

# Configuration
OPENWEBUI_URL = "http://localhost:3002"
OPENWEBUI_API = f"{OPENWEBUI_URL}/api/v1"

# Function metadata - format attendu par OpenWebUI
function_data = {
    "id": "odoo_todo_manager",  # Unique identifier
    "name": "Odoo To-Do Manager",
    "description": "Manage Odoo tasks - search, create, update, and mark as done",
    "content": function_code,
    "meta": {
        "description": "FastAPI integration for Odoo To-Do tasks via OpenWebUI",
        "manifest": {
            "title": "Odoo To-Do Manager",
            "author": "Francis De Hertogh",
            "version": "1.0.0"
        }
    }
}

print("🔄 Importing Odoo To-Do Function into OpenWebUI...")
print(f"📍 OpenWebUI API: {OPENWEBUI_API}")

try:
    # Step 1: Create the function via API
    print("\n1️⃣  Creating function...")
    response = requests.post(
        f"{OPENWEBUI_API}/functions/create",
        json=function_data,
        timeout=10
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Function created successfully!")
        print(f"   ID: {result.get('id')}")
        print(f"   Name: {result.get('name')}")
        print(f"   Type: {result.get('type')}")
        
    elif response.status_code == 201:
        result = response.json()
        print(f"✅ Function created successfully!")
        print(f"   Response: {json.dumps(result, indent=2)}")
        
    else:
        print(f"❌ Error creating function:")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text}")
        sys.exit(1)
    
    # Step 2: List functions to verify
    print("\n2️⃣  Verifying function was added...")
    list_response = requests.get(
        f"{OPENWEBUI_API}/functions/",
        timeout=10
    )
    
    if list_response.status_code == 200:
        functions = list_response.json()
        print(f"✅ Total functions: {len(functions)}")
        
        # Find our function
        for fn in functions:
            if "odoo" in fn.get("name", "").lower():
                print(f"\n📦 Found Odoo function:")
                print(f"   ID: {fn.get('id')}")
                print(f"   Name: {fn.get('name')}")
                print(f"   Type: {fn.get('type')}")
                print(f"   Active: {fn.get('is_active')}")
                break
    
    print("\n🎉 Import completed successfully!")
    print("\n📝 Next steps:")
    print("1. Go to OpenWebUI: http://localhost:3002")
    print("2. Go to Settings → Functions")
    print("3. Find 'Odoo To-Do Manager' in the list")
    print("4. Test the function in a chat!")
    
except requests.exceptions.ConnectionError:
    print(f"❌ Cannot connect to OpenWebUI at {OPENWEBUI_URL}")
    print("   Make sure OpenWebUI is running: docker-compose up -d open-webui")
    sys.exit(1)
    
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)
