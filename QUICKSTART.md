# 🚀 Quick Start Guide

## Get Up and Running in 5 Minutes

### Step 1: Install Dependencies (2 minutes)
```bash
pip install -r requirements.txt
```

### Step 2: Setup Database (2 minutes)

**Option A - Using psql command line:**
```bash
psql -U postgres -f database_setup.sql
```

**Option B - Using pgAdmin or any PostgreSQL client:**
- Open the `database_setup.sql` file
- Execute all commands

**Option C - Manual Setup:**
```sql
-- Connect to PostgreSQL
psql -U postgres

-- Run the setup script
\i database_setup.sql
```

### Step 3: Configure Database Connection (30 seconds)

Edit `main.py` line 42-48:
```python
DB_CONFIG = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "postgres",
    "password": "YOUR_PASSWORD_HERE",  # <-- Change this
    "port": 5432,
}
```

### Step 4: Update Security Key (30 seconds)

Edit `main.py` line 17:
```python
SECRET_KEY = "your-secure-secret-key-here"  # <-- Change this
```

Generate a secure key:
```python
import secrets
print(secrets.token_urlsafe(32))
```

### Step 5: Run the Application (10 seconds)
```bash
python main.py
```

### Step 6: Login (10 seconds)

Open browser: http://localhost:8000

**Default Credentials:**
- **Admin:** admin / admin123
- **Customer:** customer / customer123

---

## 📋 Checklist

- [ ] Install Python dependencies
- [ ] Setup PostgreSQL database
- [ ] Update database password in main.py
- [ ] Update SECRET_KEY in main.py
- [ ] Run the application
- [ ] Access login page
- [ ] Test login with default credentials

---

## 🆘 Quick Troubleshooting

### Can't connect to database?
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Start PostgreSQL if needed
sudo systemctl start postgresql
```

### Port 8000 already in use?
Change port in `main.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8001)
```

### Module not found?
```bash
pip install -r requirements.txt --upgrade
```

### Can't login?
- Check database has users: 
```sql
SELECT user_data->>'username', user_data->>'role' 
FROM SMA_TABLES.customer_login_credential;
```
- Clear browser localStorage and try again
- Check browser console for errors

---

## 📞 Need Help?

1. Check the main README.md for detailed documentation
2. Review the troubleshooting section
3. Check application logs in terminal
4. Verify database connection and data

---

## 🎯 Next Steps After Setup

1. **Change Default Passwords** - Create new users with secure passwords
2. **Add Your Data** - Import your HMDA form data
3. **Customize** - Modify the UI to match your needs
4. **Secure** - Update SECRET_KEY for production use

Enjoy using the HMDA Data Management System! 🎉