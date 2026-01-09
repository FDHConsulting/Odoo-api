#!/bin/bash
# Installation du module garage_fields dans Odoo

echo "📦 Installation du module Garage Fields dans Odoo..."
echo ""

# Trouver le répertoire addons d'Odoo
ODOO_ADDONS_DIR="/usr/lib/python3/dist-packages/odoo/addons"
MODULE_SOURCE="./odoo_modules/garage_fields"
MODULE_DEST="$ODOO_ADDONS_DIR/garage_fields"

# Vérifier si le répertoire addons existe
if [ ! -d "$ODOO_ADDONS_DIR" ]; then
    echo "❌ Répertoire Odoo addons non trouvé: $ODOO_ADDONS_DIR"
    echo "💡 Essaye de trouver Odoo..."
    ODOO_ADDONS_DIR=$(find /usr -name "addons" -path "*/odoo/*" 2>/dev/null | head -1)
    if [ -z "$ODOO_ADDONS_DIR" ]; then
        echo "❌ Impossible de trouver le répertoire addons d'Odoo"
        exit 1
    fi
    echo "✅ Trouvé: $ODOO_ADDONS_DIR"
fi

# Copier le module
echo "📁 Copie du module vers: $MODULE_DEST"
sudo rm -rf "$MODULE_DEST" 2>/dev/null
sudo cp -r "$MODULE_SOURCE" "$MODULE_DEST"

# Vérifier les permissions
sudo chown -R root:root "$MODULE_DEST"
sudo chmod -R 755 "$MODULE_DEST"

echo "✅ Module copié avec succès !"
echo ""
echo "📋 Prochaines étapes dans Odoo:"
echo "   1. Va dans: Apps (Applications)"
echo "   2. Clique sur: 'Mettre à jour la liste des Apps'"
echo "   3. Recherche: 'Garage'"
echo "   4. Clique sur: 'Installer'"
echo ""
echo "🎯 Une fois installé, les champs apparaîtront dans:"
echo "   Maintenance → Équipements → [Onglet 'Informations Véhicule']"
echo ""
