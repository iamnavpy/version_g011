# HMDA Data Management System

A FastAPI-based REST API for managing HMDA (Home Mortgage Disclosure Act) form data with inline editing capabilities and React integration support.

## ✨ Features

- 🔄 **CRUD Operations** - Full create, read, update, delete functionality
- ✏️ **Inline Editing** - Edit cells directly in the HTML table
- 📝 **Change Tracking** - Automatic logging of all data modifications
- 🔐 **Data Validation** - Pydantic models ensure data integrity
- 🌐 **CORS Support** - Ready for React/frontend integration
- 📊 **Bulk Operations** - Update multiple records at once
- 🎯 **RESTful Design** - Clean, predictable API endpoints
- 📚 **Auto-Documentation** - Swagger UI and ReDoc included
- ✅ **Comprehensive Testing** - Automated test suite included

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- PostgreSQL database
- pip package manager

### Installation

1. **Clone or download the files**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure database:**

Edit `main.py` and update the database configuration:

```python
DB_CONFIG = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "your_username",
    "password": "your_password",
    "port": 5432,
}
```

4. **Set up your database table:**

Create the required table in PostgreSQL:

```sql
CREATE SCHEMA IF NOT EXISTS SMA_TABLES;

CREATE TABLE SMA_TABLES.HMDA_form_tab (
    id SERIAL PRIMARY KEY,
    field_label TEXT,
    data_field_number TEXT,
    encapture_extraction_field_code TEXT,
    loan_originated TEXT,
    denied TEXT,
    withdrawn TEXT,
    file_closed_for_incompleteness TEXT,
    approved_not_accepted TEXT,
    comments TEXT,
    change_log TIMESTAMP,
    customer_name TEXT,
    cust_u_id TEXT,
    cust_created_date TEXT,
    record_update_date TIMESTAMP
);
```

5. **Create templates directory:**
```bash
mkdir templates
cp table.html templates/
```

6. **Run the server:**
```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## 📖 Usage

### Access Points

- **API Documentation (Swagger):** http://localhost:8000/docs
- **Alternative Docs (ReDoc):** http://localhost:8000/redoc
- **HTML Table View:** http://localhost:8000/data
- **API Root:** http://localhost:8000

### Upload Excel Data

1. Place your Excel file in the project directory as `sample_file_11-2-26.xlsx`
2. POST to `/upload` endpoint:

```bash
curl -X POST http://localhost:8000/upload
```

Or visit http://localhost:8000/upload in your browser

### Testing the API

Run the comprehensive test suite:

```bash
python test_api.py
```

This will test all endpoints, validation, error handling, and CORS configuration.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/data` | Get all records (JSON) |
| GET | `/api/data/{id}` | Get single record |
| PUT | `/api/update/{id}` | Update single field |
| PUT | `/api/bulk-update` | Update multiple records |
| DELETE | `/api/delete/{id}` | Delete a record |
| POST | `/upload` | Import Excel data |
| GET | `/data` | View HTML table |

## 🔄 Example API Calls

### Get All Data
```bash
curl http://localhost:8000/api/data
```

### Update a Field
```bash
curl -X PUT http://localhost:8000/api/update/1 \
  -H "Content-Type: application/json" \
  -d '{"field_label": "New Value"}'
```

### Bulk Update
```bash
curl -X PUT http://localhost:8000/api/bulk-update \
  -H "Content-Type: application/json" \
  -d '[
    {"id": 1, "comments": "Updated comment 1"},
    {"id": 2, "comments": "Updated comment 2"}
  ]'
```

## ⚛️ React Integration

### Install Axios
```bash
npm install axios
```

### Create API Service (api.js)
```javascript
import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
});

export const hmdaAPI = {
  getAllData: () => api.get('/api/data'),
  getRow: (id) => api.get(`/api/data/${id}`),
  updateField: (id, field, value) => 
    api.put(`/api/update/${id}`, { [field]: value }),
  bulkUpdate: (updates) => api.put('/api/bulk-update', updates),
  deleteRow: (id) => api.delete(`/api/delete/${id}`),
};
```

### Use in React Component
```javascript
import { useState, useEffect } from 'react';
import { hmdaAPI } from './api';

function HMDATable() {
  const [data, setData] = useState([]);

  useEffect(() => {
    hmdaAPI.getAllData()
      .then(res => setData(res.data))
      .catch(err => console.error(err));
  }, []);

  const handleUpdate = async (id, field, value) => {
    await hmdaAPI.updateField(id, field, value);
    // Update local state
  };

  return (
    // Your table JSX
  );
}
```

See `API_DOCUMENTATION.md` for complete React examples.

## 📁 Project Structure

```
.
├── main.py                  # FastAPI application
├── table.html               # HTML table template
├── templates/               # Jinja2 templates directory
│   └── table.html          # (copy table.html here)
├── test_api.py             # API testing suite
├── requirements.txt         # Python dependencies
├── API_DOCUMENTATION.md    # Complete API docs
└── README.md               # This file
```

## 🛠️ Key Features Explained

### Change Tracking
Every update automatically records:
- **comments**: Description of what changed (old → new value)
- **change_log**: Timestamp of the change
- **record_update_date**: Date of last update

### Validation
- Pydantic models ensure data integrity
- Only valid field names accepted
- Only one field updated per request (prevents data conflicts)
- Row existence verified before updates

### Error Handling
- Consistent error responses
- Proper HTTP status codes
- Detailed error messages
- Database rollback on failures

### CORS Configuration
Pre-configured for React development servers:
- `http://localhost:3000` (Create React App)
- `http://localhost:5173` (Vite)

Add more origins as needed in `main.py`.

## 🧪 Testing

The test suite checks:
- ✅ Health check functionality
- ✅ Data retrieval (all records and single row)
- ✅ Update operations
- ✅ Error handling (404, 400 responses)
- ✅ Validation (invalid fields, multiple fields)
- ✅ Bulk operations
- ✅ CORS headers
- ✅ Data consistency

## 🔒 Security Considerations

**Before production deployment:**

1. Add authentication (JWT, OAuth2)
2. Enable HTTPS
3. Implement rate limiting
4. Use environment variables for credentials
5. Add input sanitization
6. Enable SQL injection protection
7. Set up logging and monitoring

## 📝 Notes

- The HTML interface uses contenteditable cells for inline editing
- Changes are saved automatically on blur (clicking away from cell)
- Press Enter to save, Escape to cancel edits
- Use Ctrl+F to search the table
- Visual feedback for save status (yellow → green/red)

## 🤝 Contributing

This is a foundational implementation ready for:
- Additional validation rules
- More complex business logic
- Enhanced security features
- Performance optimizations
- Additional API endpoints

## 📄 License

This project is provided as-is for development purposes.

## 🆘 Troubleshooting

**Database connection failed:**
- Verify PostgreSQL is running
- Check credentials in DB_CONFIG
- Ensure database and schema exist

**CORS errors in React:**
- Verify React dev server port matches CORS config
- Check browser console for specific error
- Add your origin to `allow_origins` in main.py

**Import errors:**
- Run `pip install -r requirements.txt`
- Verify Python version is 3.8+

**Template not found:**
- Ensure `templates/` directory exists
- Verify `table.html` is in `templates/` folder

## 📧 Support

For issues:
1. Check the API documentation at `/docs`
2. Run the test suite: `python test_api.py`
3. Review server logs in terminal

---

**Built with FastAPI** 🚀
