# 🚀 Odoo API - FastAPI Microservice for AI Integration

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Odoo](https://img.shields.io/badge/Odoo-18.0-714B67?logo=odoo)](https://www.odoo.com/)
[![License](https://img.shields.io/badge/License-LGPL--3.0-blue)](LICENSE)

> **Modular FastAPI microservice** that exposes Odoo functionality through a REST API, designed for AI agent integration (OpenWebUI, LangChain, AutoGPT, etc.)

**Demo:** `http://localhost:8005/docs` (Swagger UI)  
**Health Check:** `http://localhost:8005/health`

---

## ✨ Features

### 🎯 Core Capabilities
- **🔐 Bearer Token Authentication**: Secure API key-based auth
- **📦 Modular Architecture**: Dynamic router loading based on installed Odoo modules
- **🤖 AI-Ready**: OpenWebUI `Tools` class integration for native AI agent support
- **📊 Multi-Domain Support**: Garage, BTP, CRM, Tasks, Contacts, OpenAI Tools
- **🔄 Dynamic OpenAPI**: Routes appear only if corresponding Odoo module is installed
- **🧪 Comprehensive Tests**: pytest suite with 15+ test files
- **🐳 Docker Ready**: Containerized with health checks
- **📖 Interactive Docs**: Swagger UI at `/docs`

### 🏗️ Supported Odoo Domains
- **🚗 Garage** (`garage_simple`): Vehicle & intervention management
- **🏗️ BTP** (`btp_chantiers`): Construction site management
- **🎯 CRM** (`crm`): Leads & opportunities
- **📋 Tasks** (`project`): Project & task management
- **👤 Contacts** (`base`): Partners & users (always available)
- **🤖 OpenAI Tools** (`sale_management`): AI-powered quotations

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Odoo 18.0 running (default: `http://localhost:8069`)
- PostgreSQL 12+

### 1. Installation

```bash
# Clone repository
git clone https://github.com/FDHConsulting/odoo-api.git
cd odoo-api

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Odoo credentials and generate API key
```

### 2. Configuration

```bash
# Generate secure API key
python -c "import secrets; print(secrets.token_hex(32))"

# Edit .env
nano .env
```

**`.env` example:**
```bash
ODOO_URL=http://localhost:8069
ODOO_DB=odoo18
ODOO_ADMIN_USER=admin
ODOO_ADMIN_PASSWORD=your_password
API_KEY=your_generated_64_char_hex_key
LOG_LEVEL=INFO
```

### 3. Run

```bash
# Development server (with auto-reload)
uvicorn main:app --reload --port 8005

# Production
uvicorn main:app --host 0.0.0.0 --port 8005 --workers 4
```

### 4. Test

```bash
# Health check
curl http://localhost:8005/health | jq .

# Interactive docs
open http://localhost:8005/docs

# Run tests
pytest test_odoo_api/ -v
```

---

## 📚 Architecture

### Modular Design

```
odoo-api/
├── core/               # Authentication, utilities, module checker
├── models/             # Pydantic models (garage, btp, crm, tasks, contacts)
├── routers/            # FastAPI routers (dynamically loaded)
├── docs/               # Documentation (OpenWebUI, migration guides)
├── scripts/            # Migration, debug, setup scripts
└── test_odoo_api/      # pytest test suite
```

**Key Features:**
- **Dynamic Router Loading**: Routes included only if Odoo module is installed
- **Type Safety**: Pydantic models for all endpoints
- **Centralized Auth**: Bearer token validation in `core/auth.py`
- **Odoo Utils**: XML-RPC helpers in `core/odoo_utils.py`

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed design documentation.

---

## 🔌 API Endpoints

Base URL: `http://localhost:8005`

### Core Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check (shows installed modules) |
| `/docs` | GET | Interactive Swagger UI |
| `/openapi.json` | GET | OpenAPI 3.0 specification |

### Domain-Specific Endpoints

#### 🚗 Garage (if `garage_simple` installed)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/garage/vehicles` | GET/POST | List/create vehicles |
| `/garage/vehicles/{id}` | GET/PUT/DELETE | CRUD vehicle |
| `/garage/interventions` | GET/POST | List/create interventions |
| `/garage/interventions/{id}` | GET/PUT/DELETE | CRUD intervention |

#### 🏗️ BTP (if `btp_chantiers` installed)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/btp/chantiers` | GET/POST | List/create sites |
| `/btp/chantiers/{id}` | GET/PUT/DELETE | CRUD site |

#### 🎯 CRM (if `crm` installed)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/leads` | GET/POST | List/create leads |
| `/leads/{id}` | GET/PUT/DELETE | CRUD lead |

#### 📋 Tasks (if `project` installed)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/tasks` | GET/POST | List/create tasks |
| `/tasks/{id}` | GET/PUT/DELETE | CRUD task |
| `/tasks/search` | GET | Search with filters |

#### 👤 Contacts (always available)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/contacts` | GET/POST | List/create contacts |
| `/contacts/{id}` | GET/PUT/DELETE | CRUD contact |
| `/users` | GET | List Odoo users |

---

## 🤖 OpenWebUI Integration

This API is designed for seamless AI agent integration, particularly with **OpenWebUI**.

### Installation in OpenWebUI

1. **Copy the Tools function:**
   ```bash
   cat docs/openwebui/openwebui_function.py
   ```

2. **In OpenWebUI:**
   - Go to `Settings` → `Functions`
   - Click `Create New Function`
   - Paste the code
   - Configure `Valves` (API_URL, API_KEY)
   - Save

3. **Test in chat:**
   ```
   User: "Quelles sont mes tâches en cours?"
   AI: [Uses search_tasks(state="01_in_progress")]
   ```

See [docs/openwebui/](docs/openwebui/) for complete integration guides.

---

## 🐳 Docker

### Build & Run

```bash
# Build image
docker build -t odoo-api:latest .

# Run container
docker run -d \
  --name odoo-api \
  -p 8005:8005 \
  --env-file .env \
  odoo-api:latest

# Check health
curl http://localhost:8005/health
```

### Docker Compose (recommended)

```yaml
version: '3.8'
services:
  odoo-api:
    build: .
    ports:
      - "8005:8005"
    environment:
      - ODOO_URL=http://odoo:8069
      - ODOO_DB=odoo18
      - ODOO_ADMIN_USER=admin
      - ODOO_ADMIN_PASSWORD=${ODOO_PASSWORD}
      - API_KEY=${API_KEY}
    depends_on:
      - odoo
```

---

## 📖 Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)**: Detailed architecture design
- **[docs/openwebui/](docs/openwebui/)**: OpenWebUI integration guides

---

## 🛠️ Scripts & Utilities

### Migration Scripts
```bash
# Located in scripts/migration/
python scripts/migration/add_vehicle_fields_to_equipment.py
python scripts/migration/upgrade_model_field_to_relation.py
```

### Debug Scripts
```bash
# Located in scripts/debug/
python scripts/debug/check_odoo_modules.py
python scripts/debug/check_maintenance_fields.py
```

### Setup Scripts
```bash
# Located in scripts/setup/
python scripts/setup/create_test_data.py
bash scripts/setup/install_garage_module.sh
```

See [scripts/](scripts/) for complete documentation.

---

## 🔐 Security

### Best Practices
1. **Never commit `.env`** (already in `.gitignore`)
2. **Generate strong API keys** (64 chars minimum)
3. **Use HTTPS in production** (reverse proxy with nginx/traefik)
4. **Rotate API keys regularly**
5. **Monitor API usage** (rate limiting recommended)

### API Key Generation
```bash
# Secure 64-char hexadecimal key
python -c "import secrets; print(secrets.token_hex(32))"

# UUID-based key
python -c "import uuid; print(str(uuid.uuid4()).replace('-', ''))"
```

---

## 🤝 Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

### Development Setup
```bash
# Clone repo
git clone https://github.com/FDHConsulting/odoo-api.git
cd odoo-api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dev dependencies
pip install -r requirements.txt
pip install -r requirements-test.txt

# Run tests
pytest -v

# Start dev server
uvicorn main:app --reload --port 8005
```

---

## 📄 License

This project is licensed under the **LGPL-3.0 License** - see [LICENSE](LICENSE) file.

**Why LGPL-3.0?**
- Compatible with Odoo Community Edition (LGPL-3.0)
- Allows commercial use with attribution
- Modifications must be open-sourced

---

## 👤 Author

**Francis De Hertogh**
- 📧 Email: francis@dehertogh.org
- 🔗 GitHub: [@FDHConsulting](https://github.com/FDHConsulting)

**Professional Background:**
- 10+ years architect d'applications (AG Insurance, BNP Paribas Fortis, Generali Belgium)
- Agile/Scrum methodologies expert
- AI integration specialist (LocalAI, OpenWebUI, RAG systems)

---

## 🌟 Showcase

This project demonstrates:
- ✅ **API Architecture**: FastAPI, modular design, dynamic loading
- ✅ **Odoo Integration Expertise**: XML-RPC, multi-domain support
- ✅ **AI Integration**: OpenWebUI Tools, agent-ready endpoints
- ✅ **Testing Best Practices**: pytest, comprehensive coverage
- ✅ **DevOps**: Docker, health checks, logging
- ✅ **Documentation**: README, Architecture, API docs
- ✅ **Security**: Bearer auth, environment variables

---

## 🙏 Acknowledgments

- **FastAPI** for the excellent async framework
- **Odoo** for the powerful ERP platform
- **OpenWebUI** for the AI-first interface
- **Python Community** for amazing libraries and tools

---

**⭐ Star this repo if you find it useful!**

**🐛 Found a bug?** [Open an issue](https://github.com/FDHConsulting/odoo-api/issues)

**💡 Have a feature request?** [Start a discussion](https://github.com/FDHConsulting/odoo-api/discussions)
