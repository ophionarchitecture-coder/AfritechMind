# AfriTechMind

**An offline-aware digital companion for learning, business, finance, and Stellar-powered tools.**

AfriTechMind is a developing platform that brings practical digital tools into one experience. Its direction is to make useful technology more accessible, support workflows that can operate with limited connectivity, and provide a foundation for financial and business applications built around the Stellar ecosystem.

> **Project status:** Active development. This repository contains working application foundations and features at different stages of completion. It is not presented as a fully audited financial platform or production-ready banking service.

## Vision

AfriTechMind aims to bring together:

- Learning and practical digital skills.
- Business and productivity tools.
- Financial information and wallet-related workflows.
- Stellar ecosystem integrations.
- AI-assisted experiences.
- Offline-aware access to selected application experiences.
- Future collaborative build experiences and project workspaces.

## Current project areas

### Main application

The root directory contains the browser-based application:

- `index.html` — application entry page.
- `app.js` — primary frontend behavior.
- `style.css` — application styling.
- `startup.js` — startup behavior.
- `wallet.js` — wallet-related frontend functionality.
- `manifest.json` and `sw.js` — progressive web application configuration and service worker.
- `assets/` — application assets.

### Python backend

The backend is built with FastAPI and SQLAlchemy.

Current backend areas include:

- Authentication and account routes.
- Wallet-related API routes.
- Finance and financial AI routes.
- Merchant workspace foundations.
- Stellar integrations.
- Tribunal analysis foundations.
- AfriTrade integration foundations.

The API application is defined in `backend/app/main.py`.

### AfriTrade

AfriTrade is an evolving cross-border trade and escrow initiative. Its current foundations include escrow-oriented order workflows, milestones, evidence, and dispute-related functionality.

The project is still under development. It should not be interpreted as a fully operational marketplace, regulated escrow provider, or completed international payments service.

### Stellar smart contracts

`stellar-contracts/` contains the Soroban contract source and related project files.

Compiled Rust artifacts in `target/` are intentionally excluded from Git.

## Technology

| Area | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend API | Python, FastAPI |
| Database layer | SQLAlchemy |
| Data validation | Pydantic |
| Authentication | JWT and password hashing |
| Blockchain integration | Stellar Python SDK |
| Smart contracts | Rust and Soroban |
| Migrations | Alembic |
| Testing | pytest |
| Deployment target | Vercel |

## Repository structure

```text
AfriTechMind/
├── index.html
├── app.js
├── style.css
├── startup.js
├── wallet.js
├── assets/
├── afritrade/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routers/
│   │   ├── models/
│   │   └── ...
│   ├── migrations/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── .env.example
│   └── server.py
├── stellar-contracts/
├── .gitignore
├── .vercelignore
├── .python-version
├── pyproject.toml
└── README.md
```

Some directories may evolve as the application is developed.

## Local development

### Requirements

- Python 3.13 recommended.
- Git.
- A modern browser.
- Rust and the Stellar/Soroban toolchain for smart-contract development.

### 1. Clone the repository

```bash
git clone https://github.com/ophionarchitecture-coder/AfriTechMind.git
cd AfriTechMind
```

### 2. Create a Python environment

```bash
cd backend
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements-dev.txt
```

### 4. Configure environment variables

Create your local environment file from the example:

```powershell
Copy-Item .env.example .env
```

Set a strong, unique `JWT_SECRET` in your local `.env` file. Never commit that file or share its contents.

### 5. Start the backend

From the `backend` directory:

```bash
uvicorn app.main:app --reload
```

The local API is normally available at:

- API: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

### 6. Run backend tests

```bash
pytest
```

Run tests from the backend directory.

## Environment configuration

The backend uses environment variables for configuration.

The safe starter template is `backend/.env.example`.

Typical settings include:

| Variable | Purpose |
|---|---|
| `APP_NAME` | Application name |
| `APP_ENV` | Runtime environment |
| `DATABASE_URL` | Database connection string |
| `JWT_SECRET` | Secret used for authentication tokens |

Use a managed database connection string and a newly generated secret in production.

Never put private keys, wallet secrets, API tokens, or production credentials in source code.

## Deployment

### Vercel

The repository includes initial Vercel Python deployment configuration:

- `.python-version`
- `pyproject.toml`
- `backend/server.py`
- `backend/requirements.txt`

The FastAPI application is exposed through the deployment entrypoint.

Deployment still requires verification of the frontend/API routing, production environment variables, and a persistent production database.

### Render

For a Render Web Service using the repository root:

- Build command: `pip install -r backend/requirements.txt`
- Start command: `uvicorn backend.server:app --host 0.0.0.0 --port $PORT`
- Set `DATABASE_URL` to the **rotated** PostgreSQL Internal Database URL from Render.
- Set `JWT_SECRET` to a newly generated, unique secret.
- Set `FRONTEND_ORIGINS` to the frontend's exact origin(s), comma-separated.
- Before serving traffic, run `cd backend && alembic upgrade head` as the service's pre-deploy command and verify the migrations against a disposable database first.

The backend maps standard `postgresql://` and `postgres://` URLs to the installed Psycopg 3 driver. Keep database credentials in Render's environment settings, not in source files or committed `.env` files.

### Important database limitation

The local SQLite database is for development. Serverless function filesystems are not a durable database service.

Before enabling real user accounts, wallets, merchant records, or financial transactions in production:

1. Provision a managed PostgreSQL database.
2. Configure `DATABASE_URL` in the deployment environment.
3. Apply and verify database migrations.
4. Test persistence across separate function invocations.
5. Review backups, access controls, and recovery procedures.

Do not use a local SQLite file as the production database for a multi-user serverless financial application.

### Frontend/API configuration

The frontend currently contains local API references that must be converted to a configurable production API base URL before the complete application is considered deployed.

A successful API deployment alone does not mean every frontend feature is connected to the live backend.

## Security and responsible use

- Do not commit `.env` files or production credentials.
- Do not commit local database files or private backups.
- Do not publish wallet secret keys or signing material.
- Use Stellar testnet while developing and testing blockchain workflows.
- Review authentication, authorization, input validation, and transaction handling before production use.
- Treat financial summaries and AI-generated analysis as informational, not as financial advice.
- Do not use this developing application to hold customer funds or promise regulated financial services without the required legal, operational, and security controls.

## Development status

AfriTechMind is being built iteratively. Feature availability can differ between the frontend, backend, and blockchain components.

Areas still requiring further integration or production validation include:

- Production database configuration.
- Frontend-to-production API configuration.
- End-to-end authentication and wallet testing.
- Merchant and marketplace workflows.
- AfriTrade integration and full marketplace experience.
- Financial AI data consistency and verification.
- Tribunal research and independent source verification.
- Security review, monitoring, and deployment hardening.

## Contributing

Contributions, issue reports, and practical suggestions are welcome.

When contributing:

1. Keep changes focused.
2. Avoid committing credentials or private data.
3. Add or update tests for behavior changes.
4. Document configuration changes.
5. Clearly distinguish working features from planned features.

## License

No open-source license has been selected yet. Unless a license is added, the source remains subject to the default copyright rules. Do not assume that public visibility grants permission to redistribute or reuse it.

---

**AfriTechMind**
*Think smarter. Move forward.*
