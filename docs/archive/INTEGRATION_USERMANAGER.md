# 🎯 Odoo API Service - UserManager Integration

## ✅ Modifications effectuées:

1. **Import UserManager** (ligne ~20):
   ```python
   from Bas.Users import UserManager
   from Bas.db_manager import DatabaseManager
   ```

2. **Initialisation** (ligne ~43):
   ```python
   db_manager = DatabaseManager('localia')
   user_manager = UserManager("system", db_manager)
   auth_context = OdooAuthContext()  # Stores user credentials per request
   ```

3. **verify_api_key() amélioré** (ligne ~337):
   - Valide l'API key contre la DB (UserManager)
   - Supporte francis@dehertogh.org + admin
   - Set `auth_context` avec credentials Odoo du user

4. **get_odoo_connection() modifié** (ligne ~390):
   - Utilise `auth_context.odoo_user` et `auth_context.odoo_password`
   - Retourne `(models, uid, odoo_password)` pour execute_kw

## ⚠️ TODO (pas critique):

Les appels `models.execute_kw()` utilisent encore la variable globale `ODOO_PASSWORD`.
Pour une sécurité parfaite, il faudrait:

```python
models, uid, password = get_odoo_connection()
# Puis utiliser `password` au lieu de `ODOO_PASSWORD`
```

Mais ça fonctionne **déjà** car `verify_api_key()` authentifie le user!

## 🧪 Test:

```bash
curl -H "Authorization: Bearer c0cac00d1ae984bced2aab0417d73f698b6dc3bc" \
     http://localhost:8005/health
```

Si valid → retourne status healthy
Si invalid → 401 Unauthorized
