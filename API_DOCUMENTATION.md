# HMDA Data Management API Documentation

## Overview
RESTful API for managing HMDA form data with inline editing capabilities, designed for seamless React integration.

**Base URL:** `http://localhost:8000`

**API Documentation:** `http://localhost:8000/docs` (Swagger UI)

---

## API Endpoints

### 1. Health Check
Check if the API and database are operational.

**Endpoint:** `GET /health`

**Response:**
```json
{
  "status": "healthy",
  "database": "connected"
}
```

---

### 2. Get All Data
Retrieve all HMDA form records.

**Endpoint:** `GET /api/data`

**Response:**
```json
[
  {
    "id": 1,
    "field_label": "Sample Label",
    "data_field_number": "001",
    ...
  }
]
```

---

### 3. Update Single Field
Update one field in a record with automatic change tracking.

**Endpoint:** `PUT /api/update/{row_id}`

**Request Body:**
```json
{
  "field_label": "New Label Value"
}
```

**Success Response (200):**
```json
{
  "success": true,
  "message": "Update successful",
  "row_id": 1,
  "updated_field": "field_label",
  "old_value": "Old Label",
  "new_value": "New Label Value",
  "timestamp": "2025-02-11T10:30:00"
}
```

---

## React Integration

### API Service (api.js)
```javascript
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const hmdaAPI = {
  getAllData: () => api.get('/api/data'),
  getRow: (id) => api.get(`/api/data/${id}`),
  updateField: (id, field, value) => 
    api.put(`/api/update/${id}`, { [field]: value }),
  bulkUpdate: (updates) => api.put('/api/bulk-update', updates),
  deleteRow: (id) => api.delete(`/api/delete/${id}`),
};

export default api;
```

### React Component Example
```javascript
import React, { useState, useEffect } from 'react';
import { hmdaAPI } from './api';

function HMDATable() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const response = await hmdaAPI.getAllData();
      setData(response.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCellUpdate = async (id, field, value) => {
    try {
      await hmdaAPI.updateField(id, field, value);
      setData(prevData =>
        prevData.map(row =>
          row.id === id ? { ...row, [field]: value } : row
        )
      );
    } catch (err) {
      console.error('Update failed:', err);
    }
  };

  if (loading) return <div>Loading...</div>;

  return (
    <table>
      <thead>
        <tr>
          {Object.keys(data[0] || {}).map(key => (
            <th key={key}>{key}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {data.map(row => (
          <tr key={row.id}>
            {Object.entries(row).map(([key, value]) => (
              <td
                key={key}
                contentEditable={key !== 'id'}
                onBlur={(e) => handleCellUpdate(row.id, key, e.target.innerText)}
              >
                {value}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default HMDATable;
```

---

## Setup Instructions

1. **Install dependencies:**
```bash
pip install fastapi uvicorn pandas psycopg2-binary pydantic
```

2. **Configure database in `main.py`**

3. **Create templates directory:**
```bash
mkdir templates
mv table.html templates/
```

4. **Run the server:**
```bash
uvicorn main:app --reload
```

5. **Run tests:**
```bash
python test_api.py
```

See full documentation for complete API reference and advanced features.
