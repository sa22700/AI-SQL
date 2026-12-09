# AI-SQL

AI-SQL is a local natural language to SQL prototype. It uses a local Large Language Model (LLM) to generate PostgreSQL `SELECT` queries from natural language questions.

The project was originally developed for learning and engineering thesis work and continues to be developed as an open-source project. It is not production ready.

## Features

- Local LLM-based SQL generation
- PostgreSQL database
- Dynamic database schema discovery
- Dynamic JSONB attribute discovery
- Real-time SQL generation streaming
- Automatic SQL error correction
- Command-line interface (CLI)
- FastAPI backend
- Flet graphical user interface (GUI)
- Token-based session authentication for SQL queries
- Admin-only user and database management
- Argon2 password hashing
- Basic SQL validation
- Read-only SQL query execution
- Centralized error logging
- Docker support for backend and PostgreSQL

## Thesis

AI-SQL was originally developed as part of a Bachelor's
thesis in Information and Communication Technology
at Satakunta University of Applied Sciences (SAMK).

The thesis covers the design, implementation and evaluation
of a locally operated natural language to SQL query system.

The full thesis is available in Finnish:

[Read the thesis on Theseus](https://urn.fi/URN:NBN:fi:amk-2026111530332)

## Project structure

```text
backend/              FastAPI backend
core/                 Main application logic
ui/                   API client, state and utilities
views/                Flet user interface views
logs/                 Logging and prompt files
Dockerfile
docker-compose.yaml
Main.py               Command-line interface
Window.py             Graphical user interface
requirements.txt
third_party_licenses.md
LICENSE
README.md
```

## Requirements

- Python 3.11 or newer
- PostgreSQL
- Docker and Docker Compose for containerized deployment
- Local GGUF model file

The project uses `llama-cpp-python` for local language model inference.

The model location is defined using the `LLM_MODEL` environment variable.

Example:

```bash
export LLM_MODEL=/path/to/model.gguf
```

The model file may not be included in the repository because of its size and separate licensing terms.

GPU acceleration is supported when compatible hardware, drivers and dependencies are available.

## Environment variables

The required environment variables can be defined either in a `.env` file or exported from the shell, for example from `~/.bashrc`.

Database and application configuration:

```text
POSTGRES_USER
POSTGRES_PASSWORD
DB_HOST
DB_PORT
DB_NAME
DB_READ_USER
DB_READ_PASS
DB_WRITE_USER
DB_WRITE_PASS
LLM_MODEL
API_BASE
```

Example for `~/.bashrc`:

```bash
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=your_password

export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=aisql

export DB_READ_USER=ai_read
export DB_READ_PASS=your_password

export DB_WRITE_USER=ai_write
export DB_WRITE_PASS=your_password

export LLM_MODEL=/path/to/model.gguf
export API_BASE=http://localhost:8000
```

After editing `~/.bashrc`, reload it:

```bash
source ~/.bashrc
```

Separate PostgreSQL users should be configured for read and write operations.

Additional environment variables may be required for backend configuration, SQL prompts and error logging.

When using Docker, database addresses and file paths must match the container configuration.

Do not commit passwords or other sensitive configuration values to version control.

## Start backend and database

Start PostgreSQL and the FastAPI backend:

```bash
docker compose up --build
```

Default backend address:

```text
http://localhost:8000
```

Health check:

```text
http://localhost:8000/health
```

Expected response:

```json
{
  "ok": true
}
```

API documentation:

```text
http://localhost:8000/docs
```

## Create the first admin user

Create the first user inside the backend container:

```bash
docker compose exec backend python Main.py
```

If there are no users in the database, the program asks you to create the first user. The first user becomes an admin user.

After the user has been created, you can log in from the Flet user interface.

## Start the command-line interface

The CLI can also be started directly:

```bash
python3 Main.py
```

The CLI does not require the FastAPI backend but requires a working PostgreSQL connection and the necessary environment variables.

## Start the user interface

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the Flet UI:

```bash
export API_BASE=http://localhost:8000
python3 Window.py
```

On Windows PowerShell:

```powershell
$env:API_BASE="http://localhost:8000"
python Window.py
```

If rendering problems occur on Linux under Wayland, try:

```bash
GDK_BACKEND=x11 python3 Window.py
```

The interface can also be started in a web browser:

```bash
flet run --web Window.py
```

## Basic usage

1. Configure the environment variables.
2. Start the backend and PostgreSQL.
3. Create the first admin user.
4. Start the Flet UI.
5. Log in.
6. Add products from the `Database` view.
7. Ask a natural language question from the `Query` view.

Example row format in the `Database` view:

```text
product_name;product_number;category;manufacturer;price
```

Example products:

```text
Brake pad;BP-100;brake;Bosch;29.90
Oil filter;OF-200;filter;Mann;12.50
Spark plug;SP-300;engine;NGK;8.90
```

Example questions:

```text
Show all products where category is brake.
Find all products manufactured by Bosch.
Show products with a price greater than 50 euros.
How many products are stored in the database?
```

The generated SQL is displayed in real time, followed by the database results.

## API endpoints

```text
GET  /health
POST /login
POST /logout
POST /aisql
POST /aisql/stream
POST /add_user
POST /delete_user
POST /database
POST /delete_part
PUT  /update_part
PUT  /update_user
```

The `/aisql`, `/aisql/stream` and `/logout` endpoints require a valid Bearer session token.

The `/aisql/stream` endpoint uses newline-delimited JSON (NDJSON) to deliver generated SQL and query results.

Administration endpoints require administrator credentials.

## Important files

```text
core/SQLcoder.py
core/SchemaBuilder.py
core/Connection.py
core/SQLAuth.py
core/DebugLog.py
```

`SQLcoder.py` handles SQL generation, validation and automatic error correction.

`SchemaBuilder.py` handles database schema management and dynamic schema discovery.

`Connection.py` handles PostgreSQL connections.

`SQLAuth.py` handles session authentication.

`DebugLog.py` handles centralized error logging.

The SQL prompt file defines the SQL generation instructions for the LLM.

The database schema and JSONB attributes are discovered dynamically from PostgreSQL. A manually maintained `schema.json` file is no longer required.

## Security notes

This project includes basic security features:

- Passwords are hashed with Argon2.
- Admin actions require administrator rights.
- SQL query endpoints require valid session tokens.
- Separate database read and write connections are used.
- Generated SQL is executed in a read-only database transaction.
- Generated SQL must start with `SELECT`.
- API request data is validated.
- Application errors are logged centrally.

These mechanisms do not guarantee complete database security. Generated queries may access information permitted by the configured database role.

Additional security measures, including HTTPS, stronger SQL validation and resource limits, should be implemented before production use or processing sensitive data.

## Troubleshooting

### Backend does not start

Check that PostgreSQL and Docker are running and that the required environment variables are available:

```bash
echo "$DB_HOST"
echo "$DB_READ_USER"
echo "$DB_WRITE_USER"
echo "$LLM_MODEL"
```

Check backend logs:

```bash
docker compose logs backend
```

### SQL generation does not work

Check that the configured GGUF model and SQL prompt file exist.

Also verify PostgreSQL connectivity and available RAM or VRAM.

When using Docker, make sure the configured model path is accessible from inside the container.

### UI cannot connect to backend

Check that the backend is running:

```text
http://localhost:8000/health
```

Then check that `API_BASE` is set correctly:

```bash
export API_BASE=http://localhost:8000
```

### Login does not work

Verify that the user exists and that the supplied credentials are correct.

If necessary, create the first admin user:

```bash
docker compose exec backend python Main.py
```

### Streaming request times out

Model loading, long prompts or concurrent requests may delay the response.

Check backend logs and adjust the HTTP client timeout if necessary.

## Third-party licenses

Third-party libraries and external language models remain subject to their respective licenses.

See [third_party_licenses.md](third_party_licenses.md) for additional information.

## License

Copyright © 2026 Pirkka Toivakka.

AI-SQL is licensed under the GNU Affero General Public License v3.0 only (AGPL-3.0-only).

This software may be used, modified and distributed, including for commercial purposes, provided that the terms of the license are followed.

Modified versions that interact with users remotely through a computer network must prominently offer those users access to the Corresponding Source of the modified version at no charge, in accordance with Section 13 of the AGPLv3.

See the [LICENSE](LICENSE) file for the full license text.

This software is provided without warranty.