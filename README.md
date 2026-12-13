# AI-SQL

![License](https://img.shields.io/badge/License-AGPL_v3-blue)
![Language](https://img.shields.io/badge/Language-Python-3776AB)
![Database](https://img.shields.io/badge/Database-PostgreSQL-4169E1)
![Backend](https://img.shields.io/badge/Backend-FastAPI-009688)
![Status](https://img.shields.io/badge/Status-Experimental-yellow)

## Overview

AI-SQL is an open-source natural language query system
for PostgreSQL databases.

The system uses a locally running Large Language Model (LLM)
to convert natural language questions into executable
PostgreSQL SELECT queries.

Database schemas and JSONB attributes are discovered dynamically,
allowing the system to generate queries based on the available
database structure without manually maintained schema files.

AI-SQL operates without external AI services or cloud-based
language model APIs.

The project was originally developed as part of a Bachelor's
thesis in Information and Communication Technology and continues
to be developed as an open-source project.

## Features

- Natural language to SQL query generation
- Local language model execution
- Dynamic database schema discovery
- Dynamic JSONB attribute discovery
- Real-time SQL generation streaming
- Automatic SQL error correction
- SQL validation and read-only query execution
- Separate read and write database connections
- Token-based session authentication
- User authentication and authorization
- Argon2 password hashing
- Product and database management
- User management
- Command-line interface (CLI)
- FastAPI REST API
- Flet graphical user interface (GUI)
- GPU acceleration when supported
- Optional Docker Compose setup for PostgreSQL
- Error handling and logging
- Environment-based configuration

## Architecture

AI-SQL consists of three main components:

- Command-line interface
- REST API backend
- Graphical user interface

The core application logic is shared between the CLI
and backend.

```mermaid
flowchart TD
    GUI[Flet GUI] --> API[FastAPI Backend]
    CLI[Command Line Interface] --> CORE[AI-SQL Core]
    API --> CORE
    CORE --> CONTEXT[Database Schema Discovery]
    CONTEXT --> READ[Read-only Connection]
    CONTEXT --> LLM[Local Language Model]
    LLM --> VALIDATION[SQL Validation]
    VALIDATION --> READ
    CORE --> WRITE[Write Connection]
    READ --> DB[(PostgreSQL)]
    WRITE --> DB
```

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Application development |
| PostgreSQL | Relational database |
| JSONB | Structured document storage |
| Psycopg | PostgreSQL connectivity |
| llama.cpp | Local language model inference |
| GGUF | Language model format |
| FastAPI | REST API backend |
| Uvicorn | ASGI server |
| Pydantic | Data validation |
| Flet | Graphical user interface |
| HTTPX | HTTP client |
| NDJSON | Streaming data format |
| Argon2 | Password hashing |
| python-dotenv | Environment configuration |
| Docker Compose | Optional local PostgreSQL service |

## Project Structure

```text
AI-SQL/
├── backend/                 REST API and request validation
├── core/                    Core application logic
├── ui/                      User interface components
├── views/                   Graphical user interface views
├── logs/                    Logging and prompt files
├── Main.py                  Command-line interface
├── Window.py                Graphical interface entry point
├── BackendRun.py            FastAPI entry point
├── docker-compose.yaml      Optional PostgreSQL container
├── requirements.txt         Python dependencies
├── LICENSE                  Software license
└── README.md                Project documentation
```

## Requirements

- Python 3.11 or newer
- Running PostgreSQL server
- Compatible GGUF language model
- Sufficient RAM or GPU memory for model execution
- Docker and Docker Compose only if running PostgreSQL in a container

GPU acceleration is optional and depends on the hardware,
drivers and installed llama-cpp-python build.

The language model must be obtained separately and remains
subject to its own licensing terms.

## Installation

Create a Python virtual environment:

```bash
python3 -m venv .venv
```

Activate the virtual environment:

```bash
source .venv/bin/activate
```

Install the required Python packages:

```bash
python -m pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the project root and replace the example values:

```env
# Needed only for the optional PostgreSQL container
POSTGRES_USER=postgres
POSTGRES_PASSWORD=replace_with_postgres_password

DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=aisql
DB_READ_USER=ai_read
DB_READ_PASS=replace_with_read_password
DB_WRITE_USER=ai_write
DB_WRITE_PASS=replace_with_write_password

LLM_MODEL=/path/to/model.gguf
SQL_PROMPT=logs/sql_prompt.txt
ERROR_LOG=logs/error.log

UVICORN_APP=backend.Backsys:app
UVICORN_HOST=127.0.0.1
UVICORN_PORT=8000
UVICORN_LOG_LEVEL=info
API_BASE=http://127.0.0.1:8000
```

Use a writable path for `ERROR_LOG`. Do not commit `.env` or database passwords.

## Running the Application

Run the Python commands from the project root with the virtual environment active.

### 1. Start PostgreSQL

Use an existing PostgreSQL server or start a local one with Docker Compose. Compose runs **PostgreSQL only**.

For a fresh Docker setup, replace `Your_Postgresql_DB` in `docker-compose.yaml` with the same name as `DB_NAME` before the first start. The container publishes PostgreSQL on `127.0.0.1:5432`.

```bash
docker compose up -d postgres
docker compose ps postgres
```

Before starting AI-SQL, provision the `ai_read` and `ai_write` login roles in PostgreSQL and make sure both can connect to the configured database. The application creates the tables, not these roles. The write role needs `USAGE` and `CREATE` on the `public` schema for a fresh database and must own the application tables or have the necessary privileges to manage them. The read role needs `USAGE` on `public`; startup grants it `SELECT` on the catalogue tables. Use an existing database’s real connection settings if you skip Compose.

### 2. Create the first application administrator

```bash
python Main.py
```

If the application has no users, the CLI prompts you to create the first administrator. This is an application account, not a PostgreSQL role. If you only want the CLI, no FastAPI backend is required.

### 3. Start FastAPI and the graphical interface

```bash
python BackendRun.py
```

Check [backend health](http://127.0.0.1:8000/health) or open the [interactive API docs](http://127.0.0.1:8000/docs). Leave the backend running.

In another terminal, with the virtual environment active:

```bash
python Window.py
```

For the browser-based interface, use `flet run --web Window.py` instead.

## Query Examples

AI-SQL converts natural language questions into PostgreSQL
SELECT queries.

The following examples assume that the corresponding tables
and columns exist in the database.

### Show all products

Question:

```text
Show all products.
```

Example generated SQL:

```sql
SELECT * FROM products;
```

### Find products by price

Question:

```text
Find products that cost less than 100 euros.
```

Example generated SQL:

```sql
SELECT *
FROM products
WHERE price < 100;
```

### Find available products

Question:

```text
Find products with more than 10 items in stock.
```

Example generated SQL:

```sql
SELECT *
FROM products
WHERE stock > 10;
```

### Count products

Question:

```text
How many products are stored in the database?
```

Example generated SQL:

```sql
SELECT COUNT(*)
FROM products;
```

### Calculate average price

Question:

```text
What is the average product price?
```

Example generated SQL:

```sql
SELECT AVG(price)
FROM products;
```

Actual generated queries depend on the database schema,
available columns and the selected language model.

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Backend health check |
| POST | `/login` | User authentication |
| POST | `/logout` | Session termination |
| POST | `/aisql` | Natural language query |
| POST | `/aisql/stream` | Streaming query generation |
| POST | `/add_user` | Create user |
| POST | `/delete_user` | Delete user |
| PUT | `/update_user` | Update user |
| POST | `/database` | Add product |
| POST | `/delete_part` | Delete product |
| PUT | `/update_part` | Update product |

The query and logout endpoints require a valid Bearer
session token.

Administration endpoints require administrator authorization.

The streaming endpoint uses newline-delimited JSON (NDJSON)
to deliver generated SQL and query results.

Interactive API documentation:

```text
http://localhost:8000/docs
```

## Security

AI-SQL is designed to restrict AI-generated queries
to read-only database operations.

Security mechanisms include:

- Separate read and write database connections
- SQL query validation
- SELECT-only query restriction
- Read-only database transactions
- Token-based session authentication
- User authentication
- Administrator authorization
- Argon2 password hashing
- API request validation
- Environment-based credential management
- Error handling and logging

Database modification operations are handled separately
from AI-generated queries.

Database permissions must be configured correctly on the
PostgreSQL server. Application-level validation alone should
not be considered a complete security boundary.

Additional security measures, including HTTPS, stronger
SQL validation and database resource limits, should be
implemented before production use.

## Privacy

Language model inference is performed locally.

AI-SQL does not require external language model APIs
or cloud-based AI services.

Database connections may use local or remote PostgreSQL servers,
depending on the configured connection settings.

The database schema and user questions are processed by the
locally configured language model.

## Limitations

AI-SQL is currently an experimental prototype.

Current limitations include:

- PostgreSQL is the currently supported database system.
- AI-generated queries are restricted to SELECT operations.
- Query accuracy depends on the selected language model.
- Complex database schemas may reduce query accuracy.
- Performance depends on hardware, model size and database size.
- Generated queries may be syntactically valid but semantically
  incorrect.
- Automatic SQL error correction does not guarantee
  semantically correct results.
- Additional security and resource limitations are required
  for production environments.

The project has not been validated for production use.

## Troubleshooting

If the application does not operate correctly, verify:

- PostgreSQL connectivity and database permissions.
- Environment variable configuration.
- Language model and prompt file paths.
- Available RAM or GPU memory.
- Backend availability.
- The terminal running `BackendRun.py` and the file set in `ERROR_LOG`.

If PostgreSQL is running in Compose, check its logs with `docker compose logs postgres`.

Check backend availability:

```text
http://localhost:8000/health
```

If graphical rendering problems occur on Linux under Wayland,
try starting the interface using X11:

```bash
GDK_BACKEND=x11 python Window.py
```

## Thesis

AI-SQL was originally developed as part of a Bachelor's
thesis in Information and Communication Technology
at Satakunta University of Applied Sciences (SAMK).

The thesis covers the design, implementation and evaluation
of a locally operated natural language to SQL query system.

The full thesis is available in Finnish:

[Read the thesis on Theseus](https://urn.fi/URN:NBN:fi:amk-2026111530332)

## Related Projects

AI-NoSQL is a companion project that applies similar
architectural principles to document-oriented NoSQL
databases using MongoDB.

Both projects focus on locally operated natural language
database query generation without external AI services.

## Contributing

Contributions, bug reports and improvement suggestions
are welcome.

Contributions should follow the existing project architecture
and maintain its security and licensing principles.

## Third-party Licenses

Third-party dependencies and AI models retain
their respective licenses.

## License

Copyright (C) 2026 Pirkka Toivakka.

AI-SQL is licensed under the GNU Affero General Public
License, Version 3.0 (AGPL-3.0-only).

This software may be used, modified and distributed,
including for commercial purposes, provided that
the terms of the license are followed.

Modified versions that interact with users remotely
through a computer network must offer those users
access to the Corresponding Source at no charge,
in accordance with Section 13 of the AGPLv3.

See the [LICENSE](LICENSE) file for the full license text.

This software is provided without warranty.
