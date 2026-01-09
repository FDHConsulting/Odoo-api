#!/bin/bash
# 🧪 Test rapide de l'API Fleet - Sans toucher à ta camionnette!

API_URL="http://localhost:8005"
API_KEY="${ODOO_ADMIN_API_KEY}"

echo "🚗 Test API Fleet - Protection camionnette"
echo "=========================================="
echo ""

# 1. Lister TOUS les véhicules
echo "📋 1. Liste de TOUS les véhicules actuels:"
curl -s -X GET "${API_URL}/vehicles/" \
  -H "Authorization: Bearer ${API_KEY}" | jq -r '.[] | "  🚗 \(.name) - \(.license_plate // "N/A") (ID: \(.id))"'

INITIAL_COUNT=$(curl -s -X GET "${API_URL}/vehicles/" -H "Authorization: Bearer ${API_KEY}" | jq 'length')
echo ""
echo "✅ Total actuel: ${INITIAL_COUNT} véhicule(s)"
echo ""

# 2. Créer un véhicule de TEST
echo "📝 2. Création d'un véhicule de TEST..."
TEST_VEHICLE=$(curl -s -X POST "${API_URL}/vehicles/" \
  -H "Authorization: Bearer ${API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "TEST-API-001",
    "license_plate": "TEST-001",
    "brand": "TestBrand",
    "model": "TestModel"
  }')

TEST_ID=$(echo $TEST_VEHICLE | jq -r '.id')

if [ "$TEST_ID" != "null" ]; then
  echo "✅ Véhicule de test créé (ID: ${TEST_ID})"
else
  echo "❌ Échec création véhicule de test"
  echo "Détails: $TEST_VEHICLE"
  exit 1
fi
echo ""

# 3. Vérifier que ta camionnette est toujours là
echo "🔍 3. Vérification de ta camionnette..."
curl -s -X GET "${API_URL}/vehicles/" \
  -H "Authorization: Bearer ${API_KEY}" | jq -r '.[] | select(.license_plate == "1YFC052") | "  ✅ Citroen Jumpy 1YFC052 - Toujours présente! (ID: \(.id))"'
echo ""

# 4. Supprimer UNIQUEMENT le véhicule de test
echo "🗑️  4. Suppression du véhicule de TEST seulement..."
curl -s -X DELETE "${API_URL}/vehicles/${TEST_ID}" \
  -H "Authorization: Bearer ${API_KEY}" | jq -r '.message'
echo ""

# 5. Vérification finale
echo "🔍 5. Vérification finale:"
curl -s -X GET "${API_URL}/vehicles/" \
  -H "Authorization: Bearer ${API_KEY}" | jq -r '.[] | "  🚗 \(.name) - \(.license_plate // "N/A") (ID: \(.id))"'

FINAL_COUNT=$(curl -s -X GET "${API_URL}/vehicles/" -H "Authorization: Bearer ${API_KEY}" | jq 'length')
echo ""

echo "=========================================="
if [ "$INITIAL_COUNT" == "$FINAL_COUNT" ]; then
  echo "✅ SUCCÈS! Nombre de véhicules inchangé"
  echo "✅ Ta camionnette est PROTÉGÉE"
else
  echo "⚠️  Nombre de véhicules différent:"
  echo "   Avant: ${INITIAL_COUNT}"
  echo "   Après: ${FINAL_COUNT}"
fi
echo "=========================================="
