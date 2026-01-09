# 🚀 Guide d'Intégration Odoo To-Do avec OpenWebUI

## Option 1: Via l'Interface OpenWebUI (Recommandé) ✨

### Étape 1 - Créer la fonction dans l'UI

1. **Ouvre OpenWebUI**: http://localhost:3002
2. **Va dans**: Settings → Functions (ou Tools)
3. **Clique**: "Create New Function" ou "Add Function"
4. **Copie tout ce code Python ci-dessous** dans l'éditeur

```python
import requests
from typing import Dict, Optional
from pydantic import BaseModel

class Valves(BaseModel):
    API_URL: str = "http://localhost:8005"
    API_KEY: str = "9fe538a94fe4ab3e6070513c8d33da3de08f73a4"

class Tools:
    def __init__(self):
        self.valves = Valves()

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.valves.API_KEY}",
            "Content-Type": "application/json"
        }

    def search_tasks(
        self,
        name: Optional[str] = None,
        user_login: Optional[str] = None,
        user_name: Optional[str] = None,
        state: Optional[str] = None,
        limit: int = 50,
    ) -> str:
        """
        Recherche de tâches dans Odoo.
        
        Args:
            name: Recherche par nom (partielle, insensible à la casse)
            user_login: Filtre par user login (ex: "admin", "francis")
            user_name: Filtre par nom complet
            state: État de la tâche ("01_in_progress", "1_done")
            limit: Nombre max de résultats (défaut: 50)
        
        Returns:
            Liste formatée des tâches trouvées
        """
        params: Dict[str, str | int] = {"limit": limit}
        if name:
            params["name"] = name
        if user_login:
            params["user_login"] = user_login
        if user_name:
            params["user_name"] = user_name
        if state:
            params["state"] = state

        try:
            resp = requests.get(
                f"{self.valves.API_URL}/todos/search",
                params=params,
                headers=self._get_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            tasks = resp.json()
            if not tasks:
                return "No tasks found matching the search criteria."

            result = f"Found {len(tasks)} task(s):\n\n"
            for task in tasks:
                assigned = ", ".join([u["name"] for u in task.get("assigned_users", [])])
                result += f"• [ID: {task['id']}] {task['name']}\n"
                result += f"  State: {task['state']}\n"
                if assigned:
                    result += f"  Assigned to: {assigned}\n"
                result += "\n"
            return result
        except requests.exceptions.RequestException as exc:
            return f"Error searching tasks: {exc}"

    def mark_task_done(self, task_id: int) -> str:
        """
        Met une tâche à l'état "1_done".
        
        Args:
            task_id: L'ID de la tâche à marquer comme terminée
        
        Returns:
            Message de confirmation
        """
        try:
            resp = requests.put(
                f"{self.valves.API_URL}/todos/{task_id}",
                json={"state": "1_done"},
                headers=self._get_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            return f"✅ Task {task_id} marked as done!"
        except requests.exceptions.RequestException as exc:
            return f"Error marking task as done: {exc}"

    def create_task(
        self,
        name: str,
        description: Optional[str] = None,
        assigned_to: Optional[int] = None,
        priority: str = "0",
    ) -> str:
        """
        Crée une nouvelle tâche dans Odoo.
        
        Args:
            name: Nom de la tâche (requis)
            description: Description (optionnel)
            assigned_to: ID utilisateur (2=admin, 8=francis)
            priority: Priorité ("0"=normal, "1"=important, "2"=très urgent)
        
        Returns:
            Confirmation avec ID de la nouvelle tâche
        """
        data: Dict[str, str | int] = {"name": name, "priority": priority}
        if description:
            data["description"] = description
        if assigned_to:
            data["assigned_to"] = assigned_to

        try:
            resp = requests.post(
                f"{self.valves.API_URL}/todos/",
                json=data,
                headers=self._get_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            task = resp.json()
            suffix = (
                " (assigned to admin)"
                if assigned_to == 2
                else (" (assigned to Francis)" if assigned_to == 8 else "")
            )
            return f"✅ Task created with ID {task['id']} : '{task.get('name', '')}{suffix}'"
        except requests.exceptions.RequestException as exc:
            return f"Error creating task: {exc}"

    def get_task_details(self, task_id: int) -> str:
        """Retourne les détails complets d'une tâche."""
        try:
            resp = requests.get(
                f"{self.valves.API_URL}/todos/{task_id}",
                headers=self._get_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            task = resp.json()
            output = [
                f"Task ID: {task['id']}",
                f"Name: {task['name']}",
                f"State: {task['state']}",
            ]
            if task.get("description"):
                output.append(f"Description: {task['description']}")
            output.append(f"Priority: {task.get('priority', '0')}")
            if task.get("assigned_to"):
                output.append(f"Assigned to ID: {task['assigned_to']}")
            output.append(f"Created: {task.get('created_date', 'N/A')}")
            return "\n".join(output)
        except requests.exceptions.RequestException as exc:
            return f"Error getting task details: {exc}"

    def update_task(
        self,
        task_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        state: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> str:
        """Met à jour un champ d'une tâche."""
        payload: Dict[str, str | int] = {}
        if name:
            payload["name"] = name
        if description:
            payload["description"] = description
        if state:
            payload["state"] = state
        if priority:
            payload["priority"] = priority

        if not payload:
            return "No update fields provided"

        try:
            resp = requests.put(
                f"{self.valves.API_URL}/todos/{task_id}",
                json=payload,
                headers=self._get_headers(),
                timeout=10,
            )
            resp.raise_for_status()
            task = resp.json()
            return f"✅ Task {task_id} '{task.get('name', '')}' updated successfully!"
        except requests.exceptions.RequestException as exc:
            return f"Error updating task: {exc}"

class Function(Tools):
    """Wrapper OpenWebUI - expose les méthodes de Tools."""
    pass
```

### Étape 2 - Enregistre la fonction

1. **Clique**: "Save Function"
2. **Nomme-la**: "Odoo To-Do Manager"
3. **Description**: "Manage Odoo tasks - search, create, update, mark as done"
4. **Redémarre** OpenWebUI (ou rafraîchis la page)

### Étape 3 - Teste dans le Chat

```
Utilisateur: "Quelles sont mes tâches actives?"
Opi: [Appelle search_tasks(user_login="francis", state="01_in_progress")]
```

---

## Option 2: Via Programmation (cURL) 🔧

Si tu préfères automatiser, utilise l'API OpenWebUI directement:

```bash
# 1. Récupère ton token OpenWebUI
TOKEN=$(curl -s -X POST http://localhost:3002/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"password"}' | jq -r '.token')

# 2. Crée la fonction via l'API
curl -X POST http://localhost:3002/api/functions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Odoo To-Do Manager",
    "description": "Manage Odoo tasks",
    "code": "... le code Python ci-dessus ...",
    "enabled": true
  }'
```

---

## Option 3: Via Docker Volume 📁

Si tu veux persister les fichiers Python:

1. **Crée** `/home/francis/Documents/localia-partage/localia/open-webui/functions/`
2. **Ajoute** cette ligne dans `docker-compose.yml`:

```yaml
open-webui:
  volumes:
    - /home/francis/Documents/localia-partage/localia/open-webui:/app/backend/data:rw
    - /home/francis/Documents/localia-partage/localia/open-webui/functions:/app/backend/functions:rw
```

3. **Place** `openwebui_function.py` dans ce dossier
4. **Redémarre**: `docker-compose restart open-webui`

---

## 🧪 Test Rapide

Une fois la fonction créée dans OpenWebUI, teste avec:

```python
# Dans le chat d'OpenWebUI ou via une fonction test:
search_tasks(user_login="francis", state="01_in_progress")
```

Résultat attendu:
```
Found 12 task(s):

• [ID: 73] Project proposal review
  State: 01_in_progress
  Assigned to: Francis De Hertogh, Mitchell Admin

• [ID: 71] Task assigned to Francis
  State: 01_in_progress
  Assigned to: Francis De Hertogh, Mitchell Admin
...
```

---

## 📋 Résumé

| Étape | Action |
|-------|--------|
| 1 | OpenWebUI → Settings → Functions |
| 2 | Copie le code Python ci-dessus |
| 3 | Save et Test dans le Chat |
| ✅ | Opi peut maintenant gérer tes tâches Odoo! |

---

## 🆘 Troubleshooting

**Erreur**: "Function class not found"
- ✅ Assure-toi que la classe s'appelle `Function(Tools)` ou hérits de `Tools`

**Erreur**: "requests module not found"
- ✅ OpenWebUI a déjà `requests` - devrait fonctionner

**Erreur**: "Cannot connect to API"
- ✅ Vérifie que `http://localhost:8005` est accessible
- ✅ Check: `curl http://localhost:8005/health`

---

**One Love! 🎵** Ton Odoo To-Do est prêt! 🚀
