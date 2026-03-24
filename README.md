# Opti - Personal Life Optimization System

A personal assistant system for life planning and task management. Helps with task classification, time slot optimization, context-aware suggestions, and integration with personal workflows.

## Setup

### Prerequisites
- Python 3.11+
- pip

### Installation

```bash
# Clone the repository
git clone <repo-url> opti
cd opti

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .

# Or for development
pip install -e ".[dev]"
```

### Configuration

Copy the example configuration file:

```bash
cp config.toml.example config.toml
```

Edit `config.toml` with your settings, including LLM API keys.

Create a `.env` file with your API keys:

```bash
cp .env.example .env
# Edit .env with your actual API keys
```

### Initialize Database

```bash
# Initialize the database (creates tables)
python -m opti.db.migrate
```

### Run the Application

```bash
# Start the API server
uvicorn opti.api.main:app --reload --host 127.0.0.1 --port 8000
```

## Usage

The API will be available at `http://127.0.0.1:8000`. 

Available endpoints:
- `/api/v1/tasks` - Task management
- `/api/v1/calendar/slots` - Calendar management
- `/api/v1/suggestions` - AI suggestions
- `/health` - Health check

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=opti

# Run specific test file
pytest tests/unit/test_example.py
```

### Linting

```bash
# Check code style
ruff check opti/

# Format code
ruff format opti/

# Type checking
mypy opti/
```

### Adding Dependencies

Dependencies are managed in `pyproject.toml`. After adding dependencies, reinstall:

```bash
pip install -e ".[dev]"
```

## Architecture

This system follows a layered architecture:
- `api/` - FastAPI application and routing
- `domain/` - Business logic and domain models
- `agents/` - LLM-powered processing
- `db/` - Database connections and migrations
- `integrations/` - External system adapters
- `shared/` - Cross-cutting concerns (config, logging, etc.)
- `tests/` - Unit and integration tests

## License

MIT