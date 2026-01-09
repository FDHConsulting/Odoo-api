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
