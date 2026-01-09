# 📋 Comment Importer Ton Odoo To-Do Function dans OpenWebUI

## ✅ 3 Étapes Simples

### Étape 1: Ouvre OpenWebUI
- **URL**: http://localhost:3002
- Log-in si nécessaire

### Étape 2: Accède aux Functions
1. **Clique sur ton avatar** (bas gauche généralement)
2. **Sélectionne "Settings"**
3. **Cherche la section "Functions"** ou "Tools"
4. **Clique "+ Create New Function"** ou **"Add"**

### Étape 3: Copie-Colle le Code

**Copie TOUT ce code et colle-le:**

```python
# =========================================
#  Odoo To‑Do Manager
#  (version 1.0.0 – Francis De Hertogh)
# =========================================
import requests
from typing import Dict, Optional
from pydantic import BaseModel


class Valves(BaseModel):
    API_URL: str = "http://localhost:8005"
    API_KEY: str = "9fe538a94fe4ab3e6070513c8d33da3de08f73a4"


class Tools:
    """Utility class – all methods interact with the local Odoo‑Todo API."""

    def __init__(self):
        self.valves = Valves()

    def _get_headers(self) -> Dict[str, str]:
        """Petite helper : headers d'authentification."""
        return {
            "Authorization": f"Bearer {self.valves.API_KEY}",
            "Content-Type": "application/json",
        }

    # -------------------------------------------------
    #  search_tasks
    # -------------------------------------------------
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
        Retourne une chaîne lisible : "Found N task(s): …".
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

    # -------------------------------------------------
    #  mark_task_done
    # -------------------------------------------------
    def mark_task_done(self, task_id: int) -> str:
        """Met une tâche à « 1_done »."""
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

    # -------------------------------------------------
    #  create_task
    # -------------------------------------------------
    def create_task(
        self,
        name: str,
        description: Optional[str] = None,
        assigned_to: Optional[int] = None,
        priority: str = "0",
    ) -> str:
        """Crée une tâche."""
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

    # -------------------------------------------------
    #  get_task_details
    # -------------------------------------------------
    def get_task_details(self, task_id: int) -> str:
        """Retourne un résumé détaillé d'une tâche."""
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

    # -------------------------------------------------
    #  update_task
    # -------------------------------------------------
    def update_task(
        self,
        task_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        state: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> str:
        """Met à jour un champ de tâche."""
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


# =========================================
#  Wrapper pour OpenWebUI
#  OpenWebUI cherche une classe nommée "Function"
# =========================================
class Function(Tools):
    """Wrapper OpenWebUI - expose les méthodes de Tools comme des Tools natifs."""
    pass
```

### Étape 4: Configure la Function

**Remplis les champs:**
- **Name**: `Odoo To-Do Manager`
- **ID**: `odoo_todo_manager` (auto-généré)
- **Description**: `Manage Odoo tasks from Odoo ERP`
- **Code**: (le code ci-dessus)

### Étape 5: Save & Test!

1. **Clique "Save"** ou **"Create"**
2. **La function apparaît** dans la liste des functions
3. **Va dans un chat** et teste!

## 🧪 Test dans le Chat

Demande à Opi:
```
Quelles sont mes tâches actives?
```

Opi va utiliser `search_tasks(user_login="francis", state="01_in_progress")` et afficher tes tâches! ✅

---

## 📸 Screenshots

**Avant:** (Pas de Odoo To-Do function)
```
Functions:
- N8N Pipe
- N8N Pipeline
```

**Après:** (Avec ton function!)
```
Functions:
- N8N Pipe
- N8N Pipeline
- ✨ Odoo To-Do Manager  ← NOUVEAU!
```

---

## 🎉 Voilà!

Ton Odoo To-Do Manager est maintenant accessible depuis Opi dans OpenWebUI! 🚀

**One Love!** 🎵
