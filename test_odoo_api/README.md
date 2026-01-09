# Odoo API Tests

Tests complets pour l'API Odoo utilisant pytest et FastAPI TestClient.

## 🚀 Lancer les tests

```bash
# Depuis le répertoire odoo-api
./run_tests.sh
```

Ou directement avec pytest :

```bash
pytest tests/ -v
```

## 📋 Structure des tests

```
tests/
├── __init__.py
├── conftest.py              # Configuration pytest & fixtures
├── test_api_endpoints.py    # Tests endpoints de base (health, docs, auth)
├── test_user_crud.py        # Tests CRUD utilisateurs (res.users)
├── test_task_crud.py        # Tests CRUD tâches (project.task)
└── test_offer_crud.py       # Tests CRUD contacts + CRM (à implémenter)
```

## 🔑 Configuration

Les tests nécessitent les variables d'environnement dans `.env` :

```bash
ODOO_URL=http://localhost:8069
ODOO_DB=odoo
ODOO_ADMIN_API_KEY=your_admin_key
ODOO_FRANCIS_API_KEY=your_francis_key
```

## ✅ Tests implémentés

### `test_api_endpoints.py`
- ✅ Health check
- ✅ OpenAPI JSON
- ✅ Documentation Swagger
- ✅ Authentification (unauthorized, invalid token, invalid format)

### `test_user_crud.py`
- ✅ Recherche utilisateurs (tous, par nom, par login)
- ✅ Récupération utilisateur par ID
- ✅ Filtrage utilisateurs actifs/inactifs
- ✅ Pagination
- ✅ Gestion des erreurs (utilisateur inexistant)

### `test_task_crud.py`
- ✅ Liste des tâches
- ✅ Recherche par nom, état, utilisateur
- ✅ Création de tâche
- ✅ Lecture de tâche par ID
- ✅ Mise à jour de tâche (complète et partielle)
- ✅ Suppression de tâche
- ✅ Cycle de vie complet (Create → Read → Update → Delete)
- ✅ Validation des données invalides
- ✅ Gestion des erreurs

### `test_offer_crud.py`
- ✅ Recherche contacts (tous, par nom, par email)
- ✅ Filtrage par type (entreprise/personne)
- ✅ Récupération contact par ID
- ✅ Validation structure de réponse
- ⏳ Tests CRM Opportunities (à implémenter - marqués `@pytest.mark.skip`)

## 🎯 Commandes utiles

```bash
# Tests avec verbosité
pytest tests/ -v

# Tests d'un fichier spécifique
pytest tests/test_task_crud.py -v

# Tests avec coverage
pytest tests/ --cov=. --cov-report=html

# Tests en mode watch (nécessite pytest-watch)
ptw tests/

# Exécuter un test spécifique
pytest tests/test_task_crud.py::test_create_todo -v

# Voir les logs
pytest tests/ -v -s

# Arrêter au premier échec
pytest tests/ -x
```

## 📊 Coverage

Le script `run_tests.sh` génère automatiquement un rapport de coverage :

```bash
./run_tests.sh
# Ouvre htmlcov/index.html pour voir le rapport détaillé
```

## 🐛 Debugging

Pour voir les logs détaillés pendant les tests :

```bash
pytest tests/ -v -s --log-cli-level=DEBUG
```

## ⚠️ Notes importantes

1. **Nettoyage automatique** : Les tests créent et suppriment automatiquement les données de test
2. **Isolation** : Chaque test est indépendant
3. **API Keys** : Les tests utilisent les clés API définies dans `.env`
4. **Odoo requis** : L'instance Odoo doit être accessible à `ODOO_URL`

## 🚧 TODO - Tests à ajouter

- [ ] Tests CRM Opportunities (endpoints à implémenter d'abord)
- [ ] Tests de performance
- [ ] Tests d'intégration avec OpenWebUI
- [ ] Tests de charge (stress testing)
- [ ] Tests de sécurité (injection, XSS, etc.)

## 📝 Ajouter de nouveaux tests

1. Créer un nouveau fichier `test_*.py` dans `tests/`
2. Utiliser les fixtures de `conftest.py` :
   - `client` : TestClient FastAPI
   - `auth_headers` : Headers avec API key admin
   - `francis_auth_headers` : Headers avec API key Francis
3. Suivre la convention de nommage : `test_*`

Exemple :

```python
def test_my_new_feature(client, auth_headers):
    """Test description"""
    response = client.get("/my-endpoint", headers=auth_headers)
    assert response.status_code == 200
```
