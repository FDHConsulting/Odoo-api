# 🧪 Test de l'API Odoo To-Do dans OpenWebUI

## 📋 Instructions pour tester l'API

### 1. Ouvrir OpenWebUI
- Aller sur : http://localhost:3002
- Créer un nouveau chat ou utiliser un existant

### 2. Endpoints de test (SANS authentification)
Pour contourner le problème d'authentification, utilisez ces endpoints temporaires :

#### 🔍 Test simple
```bash
curl http://localhost:8005/test/hello
```

#### 📋 Lister les tâches (sans auth)
```bash
curl http://localhost:8005/test/todos
```

**Réponse exemple:**
```json
[
  {
    "id": 78,
    "name": "🎯 Démo candidature Odoo",
    "state": "1_done",
    "assigned_users": [
      {
        "id": 8,
        "login": "francis@dehertogh.org",
        "name": "Francis De Hertogh"
      },
      {
        "id": 2,
        "login": "admin",
        "name": "Mitchell Admin"
      }
    ]
  }
]
```

**Filtrer les tâches en cours pour admin:**
```bash
curl -s "http://localhost:8005/test/todos?limit=20" | \
  jq '.[] | select(.assigned_users[].login == "admin" and .state == "01_in_progress")'
```

#### ✅ Marquer une tâche comme terminée (sans auth)
```bash
curl -X PUT http://localhost:8005/test/todos/60/done
```

**Réponse:**
```json
{
  "success": true,
  "message": "Task 60 marked as done",
  "task": {
    "id": 60,
    "name": "Installer les App's de suivi dans Odoo",
    "state": "1_done"
  }
}
```

#### 📖 Lire une tâche spécifique (avec auth normale)
```bash
curl -H "Authorization: Bearer demo" http://localhost:8005/todos/70
```

### 3. Endpoints normaux (avec authentification)
Une fois que OpenWebUI sera configuré pour envoyer automatiquement le token :

#### 🔍 Lister toutes les tâches
```bash
curl -H "Authorization: Bearer demo" http://localhost:8005/todos/
```

#### ➕ Créer une nouvelle tâche
```bash
curl -X POST http://localhost:8005/todos/ \
  -H "Authorization: Bearer demo" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test depuis OpenWebUI",
    "description": "Tâche créée via interface web",
    "assigned_to": 8
  }'
```

#### ✏️ Modifier une tâche
```bash
curl -X PUT http://localhost:8005/todos/{ID} \
  -H "Authorization: Bearer demo" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Tâche modifiée",
    "state": "1_done"
  }'
```

### 4. Configuration OpenWebUI
Pour utiliser l'API avec authentification dans OpenWebUI:

#### Option 1: Utiliser les endpoints de test (SANS auth) ✅ Recommandé
Les endpoints `/test/*` fonctionnent sans authentification:
- `GET /test/hello` - Test de connexion
- `GET /test/todos?limit=N` - Liste des tâches avec détails utilisateurs
- `PUT /test/todos/{id}/done` - Marquer une tâche comme terminée

#### Option 2: Configurer l'API Key dans OpenWebUI
Pour utiliser les endpoints authentifiés (`/todos/*`):

1. **Obtenir l'API Key:**
   ```bash
   # L'API Key par défaut est:
   9fe538a94fe4ab3e6070513c8d33da3de08f73a4
   ```

2. **Configurer dans OpenWebUI:**
   - Aller dans Settings → External Tools
   - Ajouter l'API Odoo To-Do:
     - URL: `http://localhost:8005`
     - Authorization: `Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4`

3. **Tester l'authentification:**
   ```bash
   curl -H "Authorization: Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4" \
     http://localhost:8005/todos/
   ```

### 5. Utilisateurs disponibles
- **admin** (ID: 2) - Mitchell Admin
- **francis@dehertogh.org** (ID: 8) - Francis

### 6. Vérification dans Odoo
Après chaque test, vérifiez dans Odoo (http://localhost:8069) que les changements sont bien synchronisés.

---
*💡 Conseil : Commencez par tester `/test/hello` et `/test/todos` qui ne nécessitent pas d'authentification.*</content>
<parameter name="filePath">/home/francis/Documents/localia-workspace/openapi-servers/servers/odoo-todo-api/OPENWEBUI_TEST_GUIDE.md