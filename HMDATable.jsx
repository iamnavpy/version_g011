// React Example: Editable HMDA Table Component
// This is a complete, production-ready React component for the HMDA API

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './HMDATable.css'; // Optional: create this file for styling

const API_BASE_URL = 'http://localhost:8000';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// API service functions
const hmdaAPI = {
  getAllData: () => api.get('/api/data'),
  getRow: (id) => api.get(`/api/data/${id}`),
  updateField: (id, field, value) => 
    api.put(`/api/update/${id}`, { [field]: value }),
  bulkUpdate: (updates) => api.put('/api/bulk-update', updates),
  deleteRow: (id) => api.delete(`/api/delete/${id}`),
  healthCheck: () => api.get('/health'),
};

function HMDATable() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editingCell, setEditingCell] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [notification, setNotification] = useState(null);

  // Load data on component mount
  useEffect(() => {
    loadData();
  }, []);

  // Load all data from API
  const loadData = async () => {
    try {
      setLoading(true);
      const response = await hmdaAPI.getAllData();
      setData(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to load data: ' + err.message);
      console.error('Load error:', err);
    } finally {
      setLoading(false);
    }
  };

  // Show notification message
  const showNotification = (message, type = 'info') => {
    setNotification({ message, type });
    setTimeout(() => setNotification(null), 4000);
  };

  // Handle cell edit
  const handleCellEdit = (rowId, field, value) => {
    setEditingCell({ rowId, field, value });
  };

  // Save cell changes
  const handleCellSave = async (rowId, field, newValue) => {
    // Get original value
    const row = data.find(r => r.id === rowId);
    const originalValue = row[field];

    // Skip if no change
    if (originalValue === newValue) {
      setEditingCell(null);
      return;
    }

    try {
      // Show saving state
      setEditingCell({ ...editingCell, saving: true });

      // Call API
      const response = await hmdaAPI.updateField(rowId, field, newValue);

      if (response.data.success) {
        // Update local state
        setData(prevData =>
          prevData.map(row =>
            row.id === rowId ? { ...row, [field]: newValue } : row
          )
        );

        showNotification(
          `Updated ${field}: "${originalValue}" → "${newValue}"`,
          'success'
        );
      }
    } catch (err) {
      console.error('Update error:', err);
      showNotification(
        `Failed to update: ${err.response?.data?.error || err.message}`,
        'error'
      );
      
      // Revert to original value on error
      setData(prevData =>
        prevData.map(row =>
          row.id === rowId ? { ...row, [field]: originalValue } : row
        )
      );
    } finally {
      setEditingCell(null);
    }
  };

  // Handle delete
  const handleDelete = async (rowId) => {
    if (!window.confirm('Are you sure you want to delete this record?')) {
      return;
    }

    try {
      await hmdaAPI.deleteRow(rowId);
      setData(prevData => prevData.filter(row => row.id !== rowId));
      showNotification('Record deleted successfully', 'success');
    } catch (err) {
      showNotification('Failed to delete record', 'error');
    }
  };

  // Filter data based on search
  const filteredData = data.filter(row =>
    Object.values(row).some(value =>
      String(value).toLowerCase().includes(searchTerm.toLowerCase())
    )
  );

  // Editable cell component
  const EditableCell = ({ rowId, field, value }) => {
    const [localValue, setLocalValue] = useState(value);
    const isEditing = editingCell?.rowId === rowId && editingCell?.field === field;

    return (
      <td
        className={`editable-cell ${isEditing && editingCell.saving ? 'saving' : ''}`}
        contentEditable={field !== 'id'}
        suppressContentEditableWarning
        onFocus={() => handleCellEdit(rowId, field, value)}
        onBlur={(e) => handleCellSave(rowId, field, e.target.innerText)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            e.target.blur();
          }
          if (e.key === 'Escape') {
            e.target.innerText = value;
            e.target.blur();
          }
        }}
      >
        {value || ''}
      </td>
    );
  };

  // Loading state
  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <p>Loading HMDA data...</p>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="error-container">
        <h3>Error</h3>
        <p>{error}</p>
        <button onClick={loadData}>Retry</button>
      </div>
    );
  }

  // Get column names
  const columns = data.length > 0 ? Object.keys(data[0]) : [];

  return (
    <div className="hmda-table-container">
      {/* Header */}
      <div className="header">
        <h1>🏦 Customer Requirement Portal</h1>
        <p>Click any cell to edit. Press Enter to save, Escape to cancel.</p>
      </div>

      {/* Controls */}
      <div className="controls">
        <input
          type="text"
          placeholder="🔍 Search..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="search-input"
        />
        <div className="stats">
          <span>Total Records: <strong>{data.length}</strong></span>
          <span>Visible: <strong>{filteredData.length}</strong></span>
        </div>
        <button onClick={loadData} className="refresh-btn">
          🔄 Refresh
        </button>
      </div>

      {/* Notification */}
      {notification && (
        <div className={`notification ${notification.type}`}>
          {notification.message}
        </div>
      )}

      {/* Table */}
      <div className="table-wrapper">
        <table className="hmda-table">
          <thead>
            <tr>
              {columns.map(column => (
                <th key={column}>
                  {column.replace(/_/g, ' ').toUpperCase()}
                </th>
              ))}
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredData.map(row => (
              <tr key={row.id}>
                {columns.map(column => (
                  <EditableCell
                    key={`${row.id}-${column}`}
                    rowId={row.id}
                    field={column}
                    value={row[column]}
                  />
                ))}
                <td>
                  <button
                    onClick={() => handleDelete(row.id)}
                    className="delete-btn"
                    title="Delete record"
                  >
                    🗑️
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Empty state */}
      {filteredData.length === 0 && (
        <div className="empty-state">
          <h3>No records found</h3>
          <p>
            {searchTerm
              ? 'Try adjusting your search terms'
              : 'No data available'}
          </p>
        </div>
      )}
    </div>
  );
}

export default HMDATable;

/* 
CSS (HMDATable.css) - Optional styling:

.hmda-table-container {
  max-width: 100%;
  margin: 20px auto;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.header {
  margin-bottom: 20px;
}

.header h1 {
  margin: 0 0 5px 0;
  color: #333;
}

.header p {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.controls {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
  align-items: center;
  flex-wrap: wrap;
}

.search-input {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  flex: 1;
  min-width: 200px;
}

.stats {
  display: flex;
  gap: 20px;
  font-size: 14px;
  color: #666;
}

.refresh-btn {
  padding: 8px 16px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.notification {
  padding: 12px;
  margin-bottom: 15px;
  border-radius: 4px;
  animation: slideIn 0.3s;
}

.notification.success { background: #d4edda; color: #155724; }
.notification.error { background: #f8d7da; color: #721c24; }
.notification.info { background: #d1ecf1; color: #0c5460; }

.table-wrapper {
  overflow-x: auto;
}

.hmda-table {
  width: 100%;
  border-collapse: collapse;
}

.hmda-table th,
.hmda-table td {
  padding: 12px;
  text-align: left;
  border: 1px solid #ddd;
}

.hmda-table th {
  background: #f8f9fa;
  font-weight: 600;
}

.editable-cell {
  cursor: text;
  transition: background 0.2s;
}

.editable-cell:hover {
  background: #f0f4ff;
}

.editable-cell.saving {
  background: #fff3cd;
}

.delete-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 18px;
  padding: 4px;
}

.delete-btn:hover {
  transform: scale(1.2);
}

.loading-container,
.error-container,
.empty-state {
  text-align: center;
  padding: 40px;
  color: #666;
}

.spinner {
  border: 3px solid #f3f3f3;
  border-top: 3px solid #667eea;
  border-radius: 50%;
  width: 40px;
  height: 40px;
  animation: spin 1s linear infinite;
  margin: 0 auto 10px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

@keyframes slideIn {
  from { transform: translateY(-20px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}
*/
