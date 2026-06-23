#!/bin/bash
# Quick curl tests for Refiner KB Context Pre-Query
# Windows users: Run in Git Bash or WSL

API_URL="http://localhost:58000"

echo "========================================"
echo "Testing Refiner KB Context Pre-Query"
echo "========================================"
echo ""

# Get KB ID
echo "Getting BTI Training KB ID..."
KB_RESPONSE=$(curl -s "$API_URL/knowledge-bases/?page=1&page_size=100")
KB_ID=$(echo $KB_RESPONSE | jq -r '.items[] | select(.name=="bti-training") | .id')

if [ -z "$KB_ID" ]; then
    echo "ERROR: BTI Training KB not found!"
    exit 1
fi

echo "✅ Found KB ID: $KB_ID"
echo ""

# Test Week 7
echo "========================================"
echo "Test 1: Week 7 (Forgiveness)"
echo "========================================"
curl -s -X POST "$API_URL/api/prompts/refine" \
  -H "Content-Type: application/json" \
  -d "{
    \"base_prompt\": \"Create script about Week 7\",
    \"mode\": \"generate\",
    \"kb_id\": \"$KB_ID\",
    \"settings\": {
      \"duration\": 3,
      \"audience_level\": \"Clear & Simple Language\",
      \"format\": \"Script\",
      \"tone\": \"\",
      \"frameworks\": [\"Before-After\"]
    }
  }" | jq -r '.refined_prompt'

echo ""
sleep 2

# Test Week 8
echo "========================================"
echo "Test 2: Week 8 (Intuition)"
echo "========================================"
curl -s -X POST "$API_URL/api/prompts/refine" \
  -H "Content-Type: application/json" \
  -d "{
    \"base_prompt\": \"Create script about Week 8\",
    \"mode\": \"generate\",
    \"kb_id\": \"$KB_ID\",
    \"settings\": {
      \"duration\": 3,
      \"audience_level\": \"Clear & Simple Language\",
      \"format\": \"Script\",
      \"tone\": \"\",
      \"frameworks\": [\"Before-After\"]
    }
  }" | jq -r '.refined_prompt'

echo ""
sleep 2

# Test Week 9
echo "========================================"
echo "Test 3: Week 9 (Support System)"
echo "========================================"
curl -s -X POST "$API_URL/api/prompts/refine" \
  -H "Content-Type: application/json" \
  -d "{
    \"base_prompt\": \"Create script about Week 9\",
    \"mode\": \"generate\",
    \"kb_id\": \"$KB_ID\",
    \"settings\": {
      \"duration\": 3,
      \"audience_level\": \"Clear & Simple Language\",
      \"format\": \"Script\",
      \"tone\": \"\",
      \"frameworks\": [\"Before-After\"]
    }
  }" | jq -r '.refined_prompt'

echo ""
echo "========================================"
echo "Tests Complete!"
echo "========================================"
echo ""
echo "Check backend logs:"
echo "docker logs api-downloader --tail=100 | grep -E 'Detected specific content|Querying KB|Retrieved KB context'"
