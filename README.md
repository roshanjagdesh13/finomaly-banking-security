# Finomaly — AI-Powered Banking Fraud Detection System

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Python](https://img.shields.io/badge/python-3.12+-blue.svg)
![Node](https://img.shields.io/badge/node-18+-green.svg)

**Intelligent Banking Fraud Detection & Real-Time Transaction Risk Monitoring Platform**

*Detect the unusual. Protect the valuable.*

Finomaly is a production-grade banking fraud detection system that combines rule-based detection, machine learning, and behavioral analytics to identify suspicious transactions in real-time. Built with enterprise security standards, it provides comprehensive fraud monitoring, investigation workflows, and risk assessment capabilities.

---

## 📑 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Technology Stack](#-technology-stack)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Security](#-security)
- [API Documentation](#-api-documentation)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Features

### Core Capabilities
- **Real-Time Transaction Monitoring** — Process and analyze banking transactions as they occur
- **Hybrid Fraud Detection** — Combine ML models, rule engine, and behavioral analytics
- **Dynamic Risk Scoring** — Intelligent risk assessment with configurable thresholds
- **Investigation Workflow** — Complete case management for fraud analysts
- **Real-Time Alerts** — WebSocket-based instant notifications
- **Explainable AI** — Transparent fraud detection with reason codes
- **Role-Based Access Control** — Granular permissions for different user roles
- **Comprehensive Audit Trail** — Full logging of all security-critical actions

### Security Features
- ✅ **Argon2id Password Hashing** — Industry-standard secure password storage
- ✅ **JWT Authentication** — Token-based auth with 30-minute expiration
- ✅ **Rate Limiting** — Protection against brute-force attacks
- ✅ **Account Lockout** — Automatic lockout after failed login attempts
- ✅ **Session Management** — Secure session tracking with revocation capability
- ✅ **Input Validation** — Comprehensive validation with Pydantic
- ✅ **SQL Injection Prevention** — Parameterized queries via ORM
- ✅ **CORS Protection** — Restricted cross-origin access
- ✅ **Security Headers** — HSTS, CSP, X-Frame-Options, and more
- ✅ **Audit Logging** — Tamper-resistant logs with integrity hashes

### Machine Learning
- **Anomaly Detection** — Isolation Forest for outlier identification
- **Fraud Classification** — Random Forest classifier for transaction scoring
- **Feature Engineering** — Advanced transaction feature extraction
- **Model Versioning** — Track and manage ML model iterations
- **Performance Monitoring** — Track model accuracy and drift
- **Synthetic Data Generation** — Create realistic training datasets

### User Interface
- **Professional Dashboard** — Clean, modern fraud monitoring interface
- **Real-Time Updates** — Live transaction and alert feeds
- **Investigation Tools** — Comprehensive case management interface
- **Analytics & Reports** — Fraud trends and performance metrics
- **Responsive Design** — Works on desktop, tablet, and mobile

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (React + TypeScript)             │
│     Vite • Tailwind CSS • shadcn/ui • Recharts              │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST API / WebSocket
┌──────────────────────▼──────────────────────────────────────┐
│                  FastAPI Application Layer                   │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Auth │ Transactions │ Fraud Detection │ Investigations│ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │     Security Middleware (JWT, Rate Limit, CORS)        │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                     Service Layer                            │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ ML Inference │ Rule Engine │ Risk Scorer │ Alerts      │ │
│  └────────────────────────────────────────────────────────┘ │
└──────────────────────┬──────────────────────────────────────┘
                       │
         ┌─────────────┴─────────────┬──────────────┐
         │                           │              │
┌────────▼────────┐     ┌───────────▼──────┐  ┌───▼──────┐
│   PostgreSQL    │     │  Redis Cache     │  │  Celery  │
│   (Main DB)     │     │  (Sessions)      │  │ (Workers)│
└─────────────────┘     └──────────────────┘  └──────────┘
```

### Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| **Frontend** | User interface, real-time updates, form validation |
| **FastAPI** | REST API, WebSocket, authentication, authorization |
| **Service Layer** | Business logic, fraud detection, risk scoring |
| **ML Service** | Model inference, feature engineering, predictions |
| **Rule Engine** | Configurable fraud detection rules |
| **PostgreSQL** | Transaction data, users, investigations, audit logs |
| **Redis** | Session storage, caching, rate limiting |
| **Celery** | Background tasks, ML training, report generation |

---

## 🛠️ Technology Stack

### Backend
- **Python 3.12+** — Modern Python with type hints
- **FastAPI** — High-performance async web framework
- **SQLAlchemy 2.0** — Modern Python ORM
- **Alembic** — Database migration tool
- **Pydantic** — Data validation using type annotations
- **PostgreSQL 15+** — Primary database
- **Redis 7+** — Caching and session storage
- **Celery** — Distributed task queue
- **Passlib** — Password hashing (Argon2id)
- **PyJWT** — JSON Web Token implementation
- **Slowapi** — Rate limiting middleware

### Frontend
- **React 18** — Modern React with hooks
- **TypeScript** — Type-safe JavaScript
- **Vite** — Next-generation frontend build tool
- **Tailwind CSS** — Utility-first CSS framework
- **shadcn/ui** — High-quality React components
- **Recharts** — Composable charting library
- **TanStack Query** — Powerful async state management
- **React Router 6** — Declarative routing
- **Axios** — Promise-based HTTP client
- **Zod** — TypeScript-first schema validation

### Machine Learning
- **Scikit-learn** — ML algorithms and utilities
- **Pandas** — Data manipulation and analysis
- **NumPy** — Numerical computing
- **Joblib** — Model serialization
- **Isolation Forest** — Anomaly detection
- **Random Forest** — Classification

### DevOps
- **Docker** — Containerization
- **Docker Compose** — Multi-container orchestration
- **Nginx** — Reverse proxy and load balancer
- **Pytest** — Python testing framework
- **GitHub Actions** — CI/CD automation

---

## 📋 Prerequisites

### Required
- **Docker** 24+ and **Docker Compose** 2.0+ (recommended approach)
- **Python** 3.12 or higher (for local development)
- **Node.js** 18+ and **npm** 9+ (for frontend development)

### Optional (for local development without Docker)
- **PostgreSQL** 15+
- **Redis** 7+

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd finomaly

# Copy environment template
cp .env.example .env

# Edit .env with your configuration (see Configuration section)
nano .env

# Build and start all services
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Create admin user (interactive)
docker-compose exec backend python scripts/init_db.py

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Local Development

```bash
# Clone the repository
git clone <repository-url>
cd finomaly

# Set up backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements/dev.txt
cp ../.env.example ../.env
# Edit .env with your database settings
alembic upgrade head
python scripts/init_db.py

# Start backend (in terminal 1)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Set up frontend (in terminal 2)
cd ../frontend
npm install
npm run dev
```

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root (use `.env.example` as template):

#### Essential Variables

```bash
# Application
APP_NAME=Finomaly
ENVIRONMENT=development  # or production
DEBUG=True

# Security (IMPORTANT: Change these in production)
SECRET_KEY=your-super-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Database
DATABASE_URL=postgresql://finomaly:secure_password@localhost:5432/finomaly_db

# Redis
REDIS_URL=redis://localhost:6379/0

# CORS (Frontend URL)
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

#### Database Setup

**Using Docker:**
```bash
docker-compose up -d postgres
```

**Local PostgreSQL:**
```bash
# Create database
createdb finomaly_db

# Create user
psql -c "CREATE USER finomaly WITH PASSWORD 'secure_password';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE finomaly_db TO finomaly;"
```

#### Generate Secure Secret Key

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## 💻 Usage

### Demo Credentials

| Email | Password | Role | Permissions |
|-------|----------|------|-------------|
| admin@finomaly.ai | Finomaly2024!Admin | Admin | Full access |
| analyst@finomaly.ai | Analyst2024! | Analyst | Read, Write |

**⚠️ Change these credentials in production!**

### API Access

The secure API is available at `http://localhost:8000`.

**Health Check:**
```bash
curl http://localhost:8000/
```

**Login:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@finomaly.ai",
    "password": "Finomaly2024!Admin"
  }'
```

**Access Protected Endpoint:**
```bash
TOKEN="your_jwt_token_here"
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

### Frontend Development

```bash
cd frontend
npm run dev        # Start development server
npm run build      # Production build
npm run preview    # Preview production build
npm run lint       # Run ESLint
npm run typecheck  # TypeScript type checking
```

### Backend Development

```bash
cd backend
uvicorn app.main:app --reload  # Development server with auto-reload
pytest                          # Run tests
pytest --cov                    # Run tests with coverage
alembic revision --autogenerate -m "Migration message"  # Create migration
alembic upgrade head            # Apply migrations
```

---

## 🔒 Security

Finomaly implements banking-grade security controls:

### Authentication & Authorization
- **Argon2id** password hashing (64MB memory, 3 iterations, 4 threads)
- **JWT** tokens with 30-minute expiration
- **Session management** with token revocation
- **Role-Based Access Control** (RBAC) with granular permissions
- **Multi-factor authentication** ready (TOTP support)

### Protection Mechanisms
- **Rate Limiting**: 5 login attempts per minute per IP
- **Account Lockout**: 5 failed attempts = 30-minute lockout
- **Input Validation**: Comprehensive validation with Pydantic
- **SQL Injection Prevention**: Parameterized queries via SQLAlchemy
- **XSS Prevention**: Input sanitization and CSP headers
- **CSRF Protection**: Token-based stateless authentication

### Security Headers
- `Strict-Transport-Security` (HSTS)
- `Content-Security-Policy` (CSP)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`

### Audit Logging
Every security-critical action is logged with:
- Timestamp (ISO 8601)
- Event type
- User ID
- IP address
- User agent
- Event details
- **Integrity hash** (HMAC-SHA256) for tamper detection

### Production Security Checklist
- [ ] Change default credentials
- [ ] Set strong `SECRET_KEY` (32+ characters)
- [ ] Use HTTPS/TLS certificates
- [ ] Configure production database with encryption
- [ ] Enable firewall rules
- [ ] Set up rate limiting at load balancer
- [ ] Configure backup and disaster recovery
- [ ] Implement secrets management (HashiCorp Vault, AWS Secrets Manager)
- [ ] Enable database encryption at rest
- [ ] Set up security monitoring and alerts
- [ ] Perform regular security audits
- [ ] Implement PCI DSS compliance controls (if applicable)

---

## 📚 API Documentation

### Interactive API Documentation

Once the backend is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | User login |
| POST | `/api/v1/auth/logout` | User logout (revoke session) |
| GET | `/api/v1/auth/me` | Get current user info |
| POST | `/api/v1/auth/refresh` | Refresh access token |

### Transaction Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/transactions` | List transactions |
| GET | `/api/v1/transactions/{id}` | Get transaction details |
| POST | `/api/v1/transactions` | Submit new transaction |
| GET | `/api/v1/transactions/{id}/risk` | Get risk assessment |

### Fraud Detection Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/fraud/evaluate` | Evaluate transaction for fraud |
| GET | `/api/v1/fraud/alerts` | List fraud alerts |
| GET | `/api/v1/fraud/alerts/{id}` | Get alert details |
| PATCH | `/api/v1/fraud/alerts/{id}` | Update alert status |

### Investigation Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/investigations` | List investigations |
| POST | `/api/v1/investigations` | Create investigation |
| GET | `/api/v1/investigations/{id}` | Get investigation details |
| PATCH | `/api/v1/investigations/{id}` | Update investigation status |
| POST | `/api/v1/investigations/{id}/notes` | Add investigation note |

### Analytics Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/overview` | Dashboard metrics |
| GET | `/api/v1/analytics/transactions` | Transaction analytics |
| GET | `/api/v1/analytics/fraud-trends` | Fraud trend analysis |

### WebSocket

Real-time updates via WebSocket:

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/monitoring');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Real-time update:', data);
};
```

---

## 🧪 Testing

### Backend Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test categories
pytest tests/unit/           # Unit tests
pytest tests/integration/    # Integration tests
pytest tests/security/       # Security tests
pytest tests/ml/             # ML tests

# Run with verbose output
pytest -v -s
```

### Frontend Tests

```bash
cd frontend

# Run unit tests
npm test

# Run with coverage
npm run test:coverage

# Run E2E tests
npm run test:e2e

# Run type checking
npm run typecheck

# Run linting
npm run lint
```

### Test Coverage Goals
- **Backend**: Maintain >80% code coverage
- **Frontend**: Maintain >70% code coverage
- **Security Tests**: 100% coverage of auth and validation logic

---

## 🚢 Deployment

### Docker Production Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# View logs
docker-compose -f docker-compose.prod.yml logs -f
```

### Environment-Specific Configuration

**Production `.env`:**
```bash
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=<strong-random-key>
DATABASE_URL=<production-database-url>
REDIS_URL=<production-redis-url>
CORS_ORIGINS=https://your-domain.com
FEATURE_API_DOCS_ENABLED=False
```

### Health Checks

```bash
# Application health
curl https://your-domain.com/health

# Detailed health check (includes DB and Redis)
curl https://your-domain.com/health/detailed
```

### Database Migrations in Production

```bash
# Always test migrations in staging first!

# Backup database
pg_dump finomaly_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Apply migrations
docker-compose exec backend alembic upgrade head

# Rollback if needed
docker-compose exec backend alembic downgrade -1
```

### Monitoring

Set up monitoring for:
- Application uptime and response times
- Database connection pool status
- Redis memory usage
- Fraud detection model performance
- Error rates and exceptions
- Security audit log anomalies

Recommended tools:
- **Prometheus** + **Grafana** for metrics
- **Sentry** for error tracking
- **ELK Stack** for log aggregation
- **Datadog** or **New Relic** for APM

---

## 🤝 Contributing

This project is structured for professional demonstration purposes. For production deployment:

1. Review and update security configurations
2. Implement additional compliance controls (PCI DSS, GDPR)
3. Configure production-grade secrets management
4. Set up comprehensive monitoring and alerting
5. Implement backup and disaster recovery procedures
6. Conduct security audits and penetration testing
7. Obtain necessary certifications

---

## ⚠️ Important Notes

### Security Warnings
- **Never commit secrets** to version control
- **Always use HTTPS** in production
- **Change default credentials** immediately
- **Use strong SECRET_KEY** (32+ random characters)
- **Enable database encryption** at rest
- **Implement rate limiting** at load balancer level
- **Regular security audits** are mandatory
- **Comply with regulations** (PCI DSS, GDPR, etc.)

### Data Privacy
- Mask sensitive data (PII, card numbers) in logs
- Implement data retention policies
- Provide data export capabilities (GDPR compliance)
- Encrypt sensitive data at rest and in transit

### Performance Considerations
- Use connection pooling for database
- Implement caching strategies with Redis
- Optimize ML model inference
- Use CDN for static assets
- Enable compression (gzip)
- Monitor and optimize slow queries

---

## 📄 License

This project is for demonstration and educational purposes. For commercial use, please review and update the license as appropriate.

---

## 🆘 Support & Troubleshooting

### Common Issues

**Backend won't start:**
```bash
# Check if port 8000 is in use
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Check database connectivity
docker-compose exec postgres pg_isready

# Check logs
docker-compose logs backend
```

**Frontend won't start:**
```bash
# Clear cache and reinstall
rm -rf node_modules .vite
npm install
npm run dev
```

**Database connection errors:**
```bash
# Verify database is running
docker-compose ps postgres

# Test connection
psql -h localhost -U finomaly -d finomaly_db

# Check database logs
docker-compose logs postgres
```

**Authentication errors:**
- Verify `SECRET_KEY` is set in `.env`
- Check token hasn't expired (30-minute default)
- Ensure system clocks are synchronized

---

## 📧 Contact

For questions, issues, or feature requests, please open an issue on the project repository.

---

**Finomaly** — Intelligent Banking Fraud Detection Platform

*Built with ❤️ for secure financial transactions*


### Loading an explicitly versioned model

Training writes the scaler, ordered feature names, and selected models to `ML_MODEL_PATH`. Train into a staging directory with an unused version number. Copy the completed artifacts to the serving directory and set `ML_ARTIFACT_VERSION` to that version before starting the API. The API uses only files for the selected version. An unset selector preserves the existing `*_latest.joblib` lookup.

Train or regenerate artifacts with the scikit-learn version used in serving, and evaluate the replacement model before deploying it. Load artifacts only from a trusted, controlled directory. This setting selects the API inference artifacts. It does not select artifacts for background feature importance or monitoring reports.
