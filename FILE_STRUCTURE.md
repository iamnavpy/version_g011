# 📁 Complete File Structure

```
hmda-authentication-system/
│
├── 📄 main.py                          # Main FastAPI application with authentication
│   ├── Authentication system (JWT)
│   ├── User login/logout endpoints
│   ├── Protected CRUD operations
│   ├── Database connection management
│   └── Auto-initialization of database
│
├── 📁 templates/                       # HTML templates folder
│   ├── 📄 login.html                   # Login page
│   │   ├── Role selection (Admin/Customer)
│   │   ├── Username & password fields
│   │   ├── Password visibility toggle
│   │   └── Default credentials display
│   │
│   └── 📄 table.html                   # Main dashboard
│       ├── User info display
│       ├── Secure logout button
│       ├── Customer data management
│       ├── CRUD operations (Add/Edit/Delete)
│       ├── Search & filter functionality
│       └── Change history tracking
│
├── 📄 requirements.txt                 # Python dependencies
│   ├── fastapi
│   ├── uvicorn
│   ├── psycopg2-binary
│   ├── pyjwt
│   ├── passlib
│   └── bcrypt
│
├── 📄 database_setup.sql              # PostgreSQL setup script
│   ├── Creates SMA_TABLES schema
│   ├── Creates HMDA_form_tab table
│   ├── Creates customer_login_credential table
│   ├── Inserts default users
│   └── Creates necessary indexes
│
├── 📄 README.md                        # Complete documentation
│   ├── Project overview
│   ├── Features list
│   ├── Installation guide
│   ├── Database setup
│   ├── API documentation
│   ├── Security features
│   └── Troubleshooting
│
└── 📄 QUICKSTART.md                   # Quick start guide
    ├── 5-minute setup steps
    ├── Configuration checklist
    └── Basic troubleshooting

```

## 📊 Database Structure

```
PostgreSQL Database
│
└── Schema: SMA_TABLES
    │
    ├── Table: customer_login_credential
    │   ├── id (SERIAL PRIMARY KEY)
    │   ├── user_data (JSONB)              # Stores user info
    │   │   ├── username
    │   │   ├── password (hashed)
    │   │   ├── role
    │   │   ├── email
    │   │   └── full_name
    │   ├── created_at (TIMESTAMP)
    │   └── updated_at (TIMESTAMP)
    │
    └── Table: HMDA_form_tab
        ├── id (SERIAL PRIMARY KEY)
        ├── field_label (VARCHAR)
        ├── data_field_number (VARCHAR)     # Customer ID
        ├── encapture_extraction_field_code
        ├── loan_originated (VARCHAR)
        ├── denied (VARCHAR)
        ├── withdrawn (VARCHAR)
        ├── file_closed_for_incompleteness
        ├── approved_not_accepted (VARCHAR)
        ├── comments (TEXT)                 # History display
        ├── change_log (TEXT)               # Detailed changes
        ├── record_update_date (TIMESTAMP)
        └── created_at (TIMESTAMP)
```

## 🔄 Application Flow

```
User Journey:

1. Login Page (/)
   ↓
   [Select Role: Admin/Customer]
   [Enter Credentials]
   [Submit]
   ↓
2. Authentication (/api/login)
   ↓
   [Verify credentials from database]
   [Generate JWT token]
   [Return token to frontend]
   ↓
3. Dashboard (/dashboard)
   ↓
   [Token stored in localStorage]
   [Display user info]
   [Load customer list]
   ↓
4. Data Operations (Protected)
   ↓
   [All API calls include JWT token]
   [Token validated on backend]
   ↓
   ├── View data (/api/data)
   ├── Add entry (/api/add)
   ├── Update entry (/api/update)
   └── Delete entry (/api/delete)
   ↓
5. Logout
   ↓
   [Clear localStorage]
   [Redirect to login]
```

## 🔐 Security Layers

```
Security Architecture:

Frontend (Browser)
├── JWT token in localStorage
├── Token included in all API requests
└── Auto-redirect if unauthorized

Backend (FastAPI)
├── JWT token verification
├── Password hashing (bcrypt)
├── Protected endpoints
└── Role-based access control

Database (PostgreSQL)
├── JSON storage for credentials
├── Hashed passwords only
├── Indexed lookups
└── Change tracking
```

## 📦 Key Components

### 1. Authentication System
- **Location:** `main.py` lines 70-150
- **Features:** JWT generation, token verification, password hashing
- **Libraries:** PyJWT, passlib, bcrypt

### 2. Database Layer
- **Location:** `main.py` lines 50-70
- **Features:** Connection pooling, query execution, error handling
- **Database:** PostgreSQL with psycopg2

### 3. API Endpoints
- **Location:** `main.py` lines 150-400
- **Types:** Public (login), Protected (CRUD), Admin (user management)
- **Framework:** FastAPI

### 4. Frontend UI
- **Login:** `templates/login.html`
- **Dashboard:** `templates/table.html`
- **Style:** Modern CSS with gradients and animations
- **JavaScript:** Vanilla JS with fetch API

## 🎯 Default Setup

### Default Users
```json
{
  "admin": {
    "username": "admin",
    "password": "admin123",
    "role": "Admin"
  },
  "customer": {
    "username": "customer", 
    "password": "customer123",
    "role": "Customer"
  }
}
```

### Default Configuration
```python
# Database
Host: localhost
Port: 5432
Database: postgres
Schema: SMA_TABLES

# Application
Host: 0.0.0.0
Port: 8000
Token Expiry: 8 hours (480 minutes)
```

## 📝 File Descriptions

| File | Lines | Purpose |
|------|-------|---------|
| main.py | ~400 | Backend API with authentication |
| login.html | ~250 | Login interface |
| table.html | ~450 | Main dashboard |
| requirements.txt | ~10 | Python dependencies |
| database_setup.sql | ~150 | Database initialization |
| README.md | ~500 | Complete documentation |
| QUICKSTART.md | ~100 | Quick setup guide |

## 🚀 Deployment Checklist

- [ ] Update SECRET_KEY to secure random string
- [ ] Change default passwords
- [ ] Update database credentials
- [ ] Configure CORS for production domain
- [ ] Set up HTTPS/SSL
- [ ] Configure firewall rules
- [ ] Set up database backups
- [ ] Enable logging
- [ ] Configure environment variables
- [ ] Set up monitoring

---

**Total Files:** 7  
**Total Lines of Code:** ~1,500  
**Database Tables:** 2  
**API Endpoints:** 10+  
**Authentication:** JWT with bcrypt