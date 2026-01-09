# 🤖 OpenWebUI Integration Guide

## Vue d'ensemble de l'architecture

```
OpenWebUI (IA + utilisateur)
    ↓ Authorization: Bearer <API_KEY>
FastAPI (vérifie API Key)
    ↓ Utilise credentials admin
Odoo XML-RPC (base de données)
```

### Sécurité
- ✅ **Tous les endpoints nécessitent une authentification**
- ✅ L'API Key est `9fe538a94fe4ab3e6070513c8d33da3de08f73a4`
- ✅ OpenWebUI utilise la clé pour accéder à l'API
- ✅ L'API utilise ensuite les credentials admin pour accéder à Odoo

## 📋 Configuration dans OpenWebUI

### Option 1: Via OpenAPI/Swagger (Automatique) ⭐ RECOMMANDÉ

1. **Ouvrir la documentation Swagger:**
   ```
   http://localhost:8005/docs
   ```

2. **Dans OpenWebUI:**
   - Aller dans `Settings` → `External Tools` → `Add Tool`
   - URL: `http://localhost:8005/docs`
   - L'IA découvrira automatiquement tous les endpoints

3. **Configurer l'authentification:**
   - Dans Swagger, cliquer sur `Authorize`
   - Entrer: `Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4`

### Option 2: Via Function personnalisée

Créer une function OpenWebUI:

```python
"""
title: Odoo To-Do Manager
description: Manage Odoo tasks with search and updates
author: Francis De Hertogh
version: 1.0
"""

import requests
from typing import Dict, List, Optional

class Tools:
    def __init__(self):
        self.api_url = "http://localhost:8005"
        self.api_key = "9fe538a94fe4ab3e6070513c8d33da3de08f73a4"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def search_tasks(
        self,
        name: Optional[str] = None,
        user_login: Optional[str] = None,
        state: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict]:
        """
        Search Odoo tasks with filters.
        
        Args:
            name: Search by task name (partial match)
            user_login: Filter by user login (e.g., "admin", "francis")
            state: Filter by state ("01_in_progress" or "1_done")
            limit: Maximum number of results
        
        Returns:
            List of matching tasks with full details
        """
        params = {"limit": limit}
        if name:
            params["name"] = name
        if user_login:
            params["user_login"] = user_login
        if state:
            params["state"] = state
        
        response = requests.get(
            f"{self.api_url}/todos/search",
            params=params,
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def mark_task_done(self, task_id: int) -> Dict:
        """
        Mark a task as completed.
        
        Args:
            task_id: The ID of the task to mark as done
        
        Returns:
            Updated task information
        """
        response = requests.put(
            f"{self.api_url}/todos/{task_id}",
            json={"state": "1_done"},
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def create_task(
        self,
        name: str,
        description: Optional[str] = None,
        assigned_to: Optional[int] = None
    ) -> Dict:
        """
        Create a new task.
        
        Args:
            name: Task name
            description: Task description (optional)
            assigned_to: User ID to assign (2=admin, 8=francis)
        
        Returns:
            Created task information
        """
        data = {"name": name}
        if description:
            data["description"] = description
        if assigned_to:
            data["assigned_to"] = assigned_to
        
        response = requests.post(
            f"{self.api_url}/todos/",
            json=data,
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
```

## 🔍 Exemples d'utilisation dans OpenWebUI

### Recherche de tâches

**Demande utilisateur:**
> "Trouve-moi toutes les tâches liées à la vidéo"

**Appel API:**
```bash
curl -H "Authorization: Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4" \
  "http://localhost:8005/todos/search?name=video"
```

---

**Demande utilisateur:**
> "Quelles sont les tâches en cours pour admin?"

**Appel API:**
```bash
curl -H "Authorization: Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4" \
  "http://localhost:8005/todos/search?user_login=admin&state=01_in_progress"
```

---

**Demande utilisateur:**
> "Marque la tâche 60 comme terminée"

**Appel API:**
```bash
curl -X PUT \
  -H "Authorization: Bearer 9fe538a94fe4ab3e6070513c8d33da3de08f73a4" \
  -H "Content-Type: application/json" \
  -d '{"state": "1_done"}' \
  "http://localhost:8005/todos/60"
```

## 📊 Endpoints disponibles

| Endpoint | Méthode | Description | Paramètres de recherche |
|----------|---------|-------------|-------------------------|
| `/todos/search` | GET | Recherche avancée | `name`, `user_login`, `user_name`, `state` |
| `/todos/` | GET | Liste toutes les tâches | `limit`, `offset` |
| `/todos/{id}` | GET | Détails d'une tâche | - |
| `/todos/` | POST | Créer une tâche | JSON body |
| `/todos/{id}` | PUT | Modifier une tâche | JSON body |
| `/todos/{id}` | DELETE | Supprimer une tâche | - |

## 🔑 Informations utilisateurs

| ID | Login | Nom complet |
|----|-------|-------------|
| 2 | admin | Mitchell Admin |
| 8 | francis@dehertogh.org | Francis De Hertogh |

## 📝 États des tâches

| Code | Description |
|------|-------------|
| `01_in_progress` | En cours |
| `1_done` | Terminée |
| `02_changes_requested` | Modifications demandées |
| `03_approved` | Approuvée |
| `04_canceled` | Annulée |

## 🎯 Cas d'usage typiques

### 1. Lister mes tâches actives
```
Utilisateur: "Quelles sont mes tâches en cours?"
IA: Appelle /todos/search?user_login=francis&state=01_in_progress
```

### 2. Rechercher par mot-clé
```
Utilisateur: "Trouve les tâches sur la vidéo YouTube"
IA: Appelle /todos/search?name=youtube video
```

### 3. Marquer une tâche comme terminée
```
Utilisateur: "J'ai fini la tâche 68"
IA: Appelle PUT /todos/68 avec {"state": "1_done"}
```

### 4. Créer une nouvelle tâche
```
Utilisateur: "Crée une tâche 'Préparer la démo' pour moi"
IA: Appelle POST /todos/ avec {"name": "Préparer la démo", "assigned_to": 8}
```

## ⚠️ Notes importantes

1. **Authentification requise**: Tous les endpoints nécessitent l'API Key
2. **Recherche LIKE**: Les recherches par nom sont insensibles à la casse et acceptent les correspondances partielles
3. **Filtrage utilisateur**: Peut se faire par `login` ou `name`
4. **Performance**: Limiter les requêtes avec le paramètre `limit` (max 1000)

## 🔗 Documentation complète

- **Swagger UI**: http://localhost:8005/docs
- **ReDoc**: http://localhost:8005/redoc
- **OpenAPI Schema**: http://localhost:8005/openapi.json
