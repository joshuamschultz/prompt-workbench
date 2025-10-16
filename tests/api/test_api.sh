#!/bin/bash

# Get token
TOKEN=$(python3 -c "import json; print(json.load(open('/tmp/login_response.json'))['access_token'])")

echo "=== Creating Prompt with Variables ==="
curl -s "http://localhost:8000/api/v1/prompts/" \
  -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  --data '{
    "name": "Blog Post Generator",
    "description": "Generate engaging blog posts",
    "content": "Write a blog post about {{topic}} in {{tone}} tone for {{audience}} audience.",
    "tags": ["content", "marketing", "blog"],
    "model_provider": "openai",
    "model_name": "gpt-4o"
  }' | python3 -m json.tool

echo -e "\n=== Listing All Prompts ==="
curl -s "http://localhost:8000/api/v1/prompts/" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
