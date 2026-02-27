# HMDA Data Management System with Authentication

A secure web application for managing HMDA (Home Mortgage Disclosure Act) form data with user authentication, role-based access, and persistent change history tracking.

## 📁 Project Structure

```
project/
├── main.py                      # FastAPI backend application
├── templates/
│   ├── login.html              # Login page with role selection
│   └── table.html              # Main dashboard for data management
├── requirements.txt            # Python dependencies
├── README.md                   # This file
└── database_setup.sql          # Database initialization script
```

## 🚀 Features

### Authentication & Security
- ✅ Secure JWT-based authentication
- ✅ Password hashing with bcrypt
- ✅ Role-based access control (Admin/Customer)
- ✅ Session management with token expiration
- ✅ Protected API endpoints
- ✅ User credentials stored in JSON format in PostgreSQL

### Data Management
- ✅ Create, Read, Update, Delete (CRUD) operations
- ✅ Complete change history tracking
- ✅ Real-time search and filtering
- ✅ Customer-specific data views
- ✅ Inline editing with save/cancel functionality

### User Interface
- ✅ Modern, responsive design
- ✅ Role selection dropdown (Admin/Customer)
- ✅ User-friendly login page
- ✅ Dashboard with user info display
- ✅ Loading indicators
- ✅ Error handling with user feedback

## 🔧 Installation & Setup

### Prerequisites
- Python 3.8 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### Step 1: Clone or Download the Project
```bash
# Create project directory
mkdir hmda-system
cd hmda-system
```

### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Setup PostgreSQL Database

1. **Create the database and schema:**
```sql
-- Connect to PostgreSQL as superuser
psql -U postgres

-- Create schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS SMA_TABLES;

-- Create the HMDA form table
CREATE TABLE IF NOT EXISTS SMA_TABLES.HMDA_form_tab (
    id SERIAL PRIMARY KEY,
    field_label VARCHAR(255),
    data_field_number VARCHAR(100),
    encapture_extraction_field_code VARCHAR(100),
    loan_originated VARCHAR(10) DEFAULT 'No',
    denied VARCHAR(10) DEFAULT 'No',
    withdrawn VARCHAR(10) DEFAULT 'No',
    file_closed_for_incompleteness VARCHAR(10) DEFAULT 'No',
    approved_not_accepted VARCHAR(10) DEFAULT 'No',
    comments TEXT,
    change_log TEXT,
    record_update_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create the login credentials table (stores user data in JSON format)
CREATE TABLE IF NOT EXISTS SMA_TABLES.customer_login_credential (
    id SERIAL PRIMARY KEY,
    user_data JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_username_role 
ON SMA_TABLES.customer_login_credential 
USING gin ((user_data->'username'), (user_data->'role'));
```

2. **Update Database Configuration:**
Edit `main.py` and update the database credentials:
```python
DB_CONFIG = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "postgres",
    "password": "YOUR_PASSWORD_HERE",
    "port": 5432,
}
```

3. **Important Security Settings:**
- Change the `SECRET_KEY` in `main.py` to a secure random string:
```python
SECRET_KEY = "your-secure-secret-key-change-this"
```

### Step 4: Run the Application
```bash
python main.py
```

The application will start on `http://localhost:8000`

### Step 5: Access the Application

1. **Login Page:** http://localhost:8000
2. **Default Credentials:**
   - **Admin:** 
     - Username: `admin`
     - Password: `admin123`
     - Role: Admin
   
   - **Customer:**
     - Username: `customer`
     - Password: `customer123`
     - Role: Customer

## 📊 Database Schema

### customer_login_credential Table
Stores user authentication data in JSONB format:

```json
{
  "username": "admin",
  "password": "$2b$12$hashed_password_here",
  "role": "Admin",
  "email": "admin@example.com",
  "full_name": "System Administrator"
}
```

### HMDA_form_tab Table
Stores HMDA form data with change tracking:

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| field_label | VARCHAR(255) | Label from HMDA form |
| data_field_number | VARCHAR(100) | Customer ID/field number |
| encapture_extraction_field_code | VARCHAR(100) | Extraction code |
| loan_originated | VARCHAR(10) | Yes/No value |
| denied | VARCHAR(10) | Yes/No value |
| withdrawn | VARCHAR(10) | Yes/No value |
| file_closed_for_incompleteness | VARCHAR(10) | Yes/No value |
| approved_not_accepted | VARCHAR(10) | Yes/No value |
| comments | TEXT | Change history |
| change_log | TEXT | Detailed change log |
| record_update_date | TIMESTAMP | Last update timestamp |

## 🔐 API Endpoints

### Public Endpoints
- `GET /` - Login page
- `POST /api/login` - Authenticate user

### Protected Endpoints (Require JWT Token)
- `GET /dashboard` - Main dashboard
- `GET /api/customers` - Get customer list
- `GET /api/data` - Get HMDA form data
- `POST /api/add` - Add new entry
- `PUT /api/update/{row_id}` - Update entry
- `DELETE /api/delete/{row_id}` - Delete entry
- `POST /api/logout` - Logout user

### Admin Only Endpoints
- `POST /api/users/create` - Create new user

## 👥 User Management

### Creating New Users

To add new users, send a POST request to `/api/users/create` (Admin only):

```json
{
  "username": "newuser",
  "password": "password123",
  "role": "Customer",
  "email": "newuser@example.com",
  "full_name": "New User Name"
}
```

### Password Changes

To manually change a user's password using SQL:

```sql
UPDATE SMA_TABLES.customer_login_credential
SET user_data = jsonb_set(
    user_data,
    '{password}',
    '"$2b$12$NEW_HASHED_PASSWORD_HERE"'
)
WHERE user_data->>'username' = 'username_here';
```

Use Python to generate the hash:
```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
hashed = pwd_context.hash("new_password")
print(hashed)
```

## 🎨 UI Features

### Login Page
- Role selection dropdown (Admin/Customer)
- Username and password fields
- Password visibility toggle
- Default credentials display
- Auto-fill on role selection (for demo)
- Session persistence check

### Dashboard
- User info display with role badge
- Secure logout functionality
- Customer selection dropdown
- Search and filter functionality
- Inline editing
- Modal for adding new entries
- Loading indicators
- Real-time change history updates

## 🔒 Security Features

1. **Password Security:**
   - Bcrypt hashing with salt
   - Passwords never stored in plain text

2. **JWT Authentication:**
   - Token-based authentication
   - 8-hour token expiration
   - Automatic token validation

3. **API Protection:**
   - All data endpoints require authentication
   - Authorization header validation
   - Session timeout handling

4. **Frontend Security:**
   - Token storage in localStorage
   - Automatic redirect on unauthorized access
   - Session validation on page load

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Test connection
psql -U postgres -d postgres
```

### Module Not Found Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

### Port Already in Use
```bash
# Change port in main.py
uvicorn.run(app, host="0.0.0.0", port=8001)
```

### Token Expired Issues
- Clear browser localStorage
- Login again
- Check token expiration time in main.py

## 📝 Future Enhancements

- [ ] Separate Admin and Customer dashboards
- [ ] User profile management
- [ ] Password reset functionality
- [ ] Email notifications
- [ ] Audit log viewer
- [ ] Export data to Excel/PDF
- [ ] Multi-factor authentication
- [ ] Remember me functionality
- [ ] API rate limiting

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review the logs in the terminal
3. Verify database connections
4. Check browser console for errors

## 📄 License

This project is for internal use. All rights reserved.

---

**Version:** 1.3.0  
**Last Updated:** 2024  
**Author:** HMDA Development Team