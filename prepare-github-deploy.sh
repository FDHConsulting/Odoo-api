y#!/bin/bash

# Script de préparation pour déploiement GitHub - odoo-api
# Francis De Hertogh - 2026

set -e  # Exit on error

echo "🚀 Préparation du projet odoo-api pour GitHub"
echo "============================================="
echo ""

# Couleurs
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Répertoire du projet
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo -e "${BLUE}📂 Répertoire du projet : ${NC}$PROJECT_DIR"
echo ""

# Vérifications préliminaires
echo -e "${YELLOW}🔍 Vérifications préliminaires...${NC}"

# 1. Vérifier que .env n'est pas présent (sécurité)
if [ -f ".env" ]; then
    echo -e "${RED}⚠️  ATTENTION : Fichier .env détecté${NC}"
    echo "   Le fichier .env ne doit PAS être commité sur GitHub"
    echo "   Il est déjà dans .gitignore, mais vérifiez qu'il n'est pas tracé"
    git ls-files --error-unmatch .env 2>/dev/null && {
        echo -e "${RED}❌ ERREUR : .env est tracé par git !${NC}"
        echo "   Exécutez : git rm --cached .env"
        exit 1
    }
    echo -e "${GREEN}   ✅ .env présent mais pas tracé par git${NC}"
else
    echo -e "${GREEN}   ✅ Pas de .env (normal pour GitHub)${NC}"
fi

# 2. Vérifier .env.example existe
if [ ! -f ".env.example" ]; then
    echo -e "${RED}❌ Fichier .env.example manquant${NC}"
    exit 1
fi
echo -e "${GREEN}   ✅ .env.example présent${NC}"

# 3. Nettoyer les fichiers temporaires
echo ""
echo -e "${YELLOW}🧹 Nettoyage des fichiers temporaires...${NC}"

# Supprimer __pycache__
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
echo -e "${GREEN}   ✅ __pycache__ supprimés${NC}"

# Supprimer .pyc
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true
echo -e "${GREEN}   ✅ Fichiers .pyc/.pyo supprimés${NC}"

# Supprimer fichiers backup
find . -type f -name "*.backup" -delete 2>/dev/null || true
find . -type f -name "*~" -delete 2>/dev/null || true
echo -e "${GREEN}   ✅ Fichiers backup supprimés${NC}"

# 4. Vérifier les fichiers critiques
echo ""
echo -e "${YELLOW}📋 Vérification des fichiers critiques...${NC}"

required_files=(
    "README.md"
    "requirements.txt"
    "main.py"
    ".gitignore"
    ".env.example"
    "ARCHITECTURE.md"
)

for file in "${required_files[@]}"; do
    if [ -f "$file" ]; then
        echo -e "${GREEN}   ✅ $file${NC}"
    else
        echo -e "${RED}   ❌ $file manquant${NC}"
        exit 1
    fi
done

# 5. Créer LICENSE si manquant
if [ ! -f "LICENSE" ]; then
    echo ""
    echo -e "${YELLOW}📄 Création du fichier LICENSE (LGPL-3.0)...${NC}"
    cat > LICENSE << 'EOF'
                   GNU LESSER GENERAL PUBLIC LICENSE
                       Version 3, 29 June 2007

Copyright (C) 2024-2026 Francis De Hertogh (francis@dehertogh.org)

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Lesser General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
EOF
    echo -e "${GREEN}   ✅ LICENSE créé${NC}"
else
    echo -e "${GREEN}   ✅ LICENSE déjà présent${NC}"
fi

# 6. Créer CONTRIBUTING.md si manquant
if [ ! -f "CONTRIBUTING.md" ]; then
    echo ""
    echo -e "${YELLOW}📄 Création du fichier CONTRIBUTING.md...${NC}"
    cat > CONTRIBUTING.md << 'EOF'
# Contributing to Odoo API

Thank you for considering contributing to this project! 🎉

## Development Setup

1. **Fork the repository**
2. **Clone your fork:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/odoo-api.git
   cd odoo-api
   ```

3. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install pytest pytest-asyncio httpx  # Test dependencies
   ```

5. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your local Odoo credentials
   ```

## Making Changes

1. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** following these guidelines:
   - Follow PEP 8 style guide
   - Add docstrings to functions
   - Update tests if needed
   - Update documentation (README, etc.)

3. **Test your changes:**
   ```bash
   pytest -v
   ```

4. **Commit your changes:**
   ```bash
   git add .
   git commit -m "feat: Add your feature description"
   ```

   **Commit message format:**
   - `feat:` New feature
   - `fix:` Bug fix
   - `docs:` Documentation changes
   - `test:` Test changes
   - `refactor:` Code refactoring
   - `chore:` Build/dependency updates

5. **Push to your fork:**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Create a Pull Request** on GitHub

## Code Style

- Follow PEP 8
- Use type hints
- Add docstrings (Google style)
- Keep functions focused (single responsibility)

## Testing

- Add tests for new features
- Ensure all tests pass before submitting PR
- Use pytest fixtures for common setups

## Questions?

Open an issue or discussion on GitHub.

Thank you for contributing! 🙏
EOF
    echo -e "${GREEN}   ✅ CONTRIBUTING.md créé${NC}"
else
    echo -e "${GREEN}   ✅ CONTRIBUTING.md déjà présent${NC}"
fi

# 7. Vérifier git
echo ""
echo -e "${YELLOW}🔧 Configuration Git...${NC}"

if [ -d ".git" ]; then
    echo -e "${YELLOW}   ⚠️  Répertoire .git déjà présent${NC}"
    echo "   Le projet semble déjà être un repo git"
    read -p "   Voulez-vous réinitialiser le repo ? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf .git
        git init
        echo -e "${GREEN}   ✅ Repo git réinitialisé${NC}"
    else
        echo -e "${BLUE}   → Conservation du repo existant${NC}"
    fi
else
    git init
    echo -e "${GREEN}   ✅ Repo git initialisé${NC}"
fi

# 8. Créer .gitattributes pour normalisation des fins de ligne
if [ ! -f ".gitattributes" ]; then
    cat > .gitattributes << 'EOF'
# Auto detect text files and normalize line endings to LF
* text=auto

# Source files
*.py text eol=lf
*.md text eol=lf
*.txt text eol=lf
*.json text eol=lf
*.yml text eol=lf
*.yaml text eol=lf

# Shell scripts
*.sh text eol=lf

# Windows files
*.bat text eol=crlf

# Binary files
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.pdf binary
EOF
    echo -e "${GREEN}   ✅ .gitattributes créé${NC}"
fi

# 9. Afficher les statistiques
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}📊 STATISTIQUES DU PROJET${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Compter les fichiers Python
py_files=$(find . -name "*.py" -not -path "*/\.*" | wc -l)
echo "  📝 Fichiers Python : $py_files"

# Compter les lignes de code
if command -v cloc &> /dev/null; then
    echo ""
    cloc . --quiet --exclude-dir=.git,__pycache__,venv,.venv
else
    total_lines=$(find . -name "*.py" -not -path "*/\.*" -exec wc -l {} + | tail -1 | awk '{print $1}')
    echo "  📏 Lignes de code (approx) : $total_lines"
fi

# 10. Instructions finales
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ PROJET PRÊT POUR GITHUB${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}📝 PROCHAINES ÉTAPES :${NC}"
echo ""
echo "1. Créez le repo sur GitHub :"
echo "   → https://github.com/new"
echo "   → Repository name: ${GREEN}odoo-api${NC}"
echo "   → Description: ${BLUE}FastAPI microservice for Odoo integration with AI agents${NC}"
echo "   → Public ✅"
echo "   → Ne cochez PAS 'Add README' (on a déjà tout)"
echo ""
echo "2. Ajoutez le remote et poussez :"
echo -e "   ${BLUE}cd $PROJECT_DIR${NC}"
echo -e "   ${BLUE}git add .${NC}"
echo -e "   ${BLUE}git commit -m \"Initial commit: FastAPI Odoo API with AI integration\"${NC}"
echo -e "   ${GREEN}git remote add origin https://github.com/FDHConsulting/odoo-api.git${NC}"
echo -e "   ${GREEN}git branch -M main${NC}"
echo -e "   ${GREEN}git push -u origin main${NC}"
echo ""
echo "3. Configurez le repo sur GitHub :"
echo "   → Settings → General → Features → Cochez 'Discussions' et 'Issues'"
echo "   → Settings → Branches → Ajoutez protection branch 'main'"
echo "   → About → Ajoutez des topics: ${BLUE}fastapi odoo python ai openwebui rest-api${NC}"
echo ""
echo "4. Ajoutez des secrets GitHub (optionnel pour CI/CD) :"
echo "   → Settings → Secrets and variables → Actions"
echo "   → Ajoutez ODOO_URL, ODOO_DB, ODOO_ADMIN_USER, ODOO_ADMIN_PASSWORD"
echo ""

# Afficher la taille du projet
echo -e "${YELLOW}📦 Taille du projet :${NC}"
du -sh . 2>/dev/null | awk '{print "   " $1}'
echo ""

echo -e "${GREEN}🎉 Tout est prêt ! Bonne publication ! 🚀${NC}"
echo ""

# Proposer d'ouvrir le navigateur
read -p "Voulez-vous ouvrir https://github.com/new maintenant ? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if command -v xdg-open &> /dev/null; then
        xdg-open "https://github.com/new" &
    elif command -v open &> /dev/null; then
        open "https://github.com/new" &
    else
        echo "   → https://github.com/new"
    fi
fi
