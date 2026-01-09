#!/bin/bash
# 🚀 Script de test rapide pour OpenWebUI
# À coller directement dans OpenWebUI pour tester l'API

echo "=== 🧪 TESTS RAPIDES API ODOO TO-DO ==="
echo ""

# Test 1: Health Check
echo "1. 🔍 Health Check:"
curl -s http://localhost:8005/health | jq .
echo ""

# Test 2: Lister les tâches
echo "2. 📋 Liste des tâches (5 premières):"
curl -s "http://localhost:8005/todos/?limit=5" \
  -H "Authorization: Bearer demo" | jq '.[].name'
echo ""

# Test 3: Créer une tâche
echo "3. ➕ Création d'une tâche de test:"
CREATE_RESPONSE=$(curl -s -X POST "http://localhost:8005/todos/" \
  -H "Authorization: Bearer demo" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "🧪 Test OpenWebUI - '"$(date +%H:%M:%S)"'",
    "description": "Tâche créée depuis OpenWebUI",
    "assigned_to": 8
  }')
echo "$CREATE_RESPONSE" | jq .
TASK_ID=$(echo "$CREATE_RESPONSE" | jq -r '.id')
echo "📝 ID de la tâche créée: $TASK_ID"
echo ""

# Test 4: Modifier la tâche
echo "4. ✏️ Modification de la tâche (marquer terminée):"
curl -s -X PUT "http://localhost:8005/todos/$TASK_ID" \
  -H "Authorization: Bearer demo" \
  -H "Content-Type: application/json" \
  -d '{"state": "1_done"}' | jq .
echo ""

# Test 5: Vérifier dans Odoo DB
echo "5. 🔍 Vérification dans Odoo DB:"
docker-compose exec -T postgres-odoo psql -U odoo -d odoo -c "
SELECT id, name, state FROM project_task WHERE id = $TASK_ID;
SELECT user_id FROM project_task_user_rel WHERE task_id = $TASK_ID;" 2>/dev/null || echo "Erreur DB"
echo ""

# Test 6: Nettoyer (supprimer la tâche de test)
echo "6. 🧹 Nettoyage (suppression de la tâche de test):"
curl -s -X DELETE "http://localhost:8005/todos/$TASK_ID" \
  -H "Authorization: Bearer demo" | jq .
echo ""

echo "=== ✅ TESTS TERMINÉS ==="
echo "🎯 Vérifiez dans Odoo (http://localhost:8069) que tout fonctionne !"