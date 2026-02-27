from fastapi import FastAPI, Request, Body, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="HMDA Data Management API",
    description="API for managing Customer Requirement Portal form data with persistent change history",
    version="1.2.1"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="templates")

DB_CONFIG = {
    "host": "localhost",
    "dbname": "postgres",
    "user": "postgres",
    "password": "NewPassword123!",
    "port": 5432,
}

# ==============================
# DATABASE HELPERS
# ==============================

def get_db_connection():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except psycopg2.Error as e:
        logger.error(f"Database connection error: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

def execute_query(query: str, params: tuple = None, fetch: bool = False):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute(query, params)
        if fetch:
            result = cursor.fetchall()
            conn.commit()
            return result
        conn.commit()
        return True
    except psycopg2.Error as e:
        if conn: conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# ==============================
# API ENDPOINTS
# ==============================

@app.get("/", response_class=HTMLResponse)
def show_ui(request: Request):
    return templates.TemplateResponse("table.html", {"request": request})

@app.get("/api/customers")
def get_customers():
    query = "SELECT DISTINCT data_field_number FROM SMA_TABLES.HMDA_form_tab WHERE data_field_number IS NOT NULL ORDER BY data_field_number"
    rows = execute_query(query, fetch=True)
    return [row['data_field_number'] for row in rows]

@app.get("/api/data")
def get_data(customer_id: Optional[str] = None):
    query = """
        SELECT id, field_label, data_field_number, encapture_extraction_field_code,
               loan_originated, denied, withdrawn, file_closed_for_incompleteness,
               approved_not_accepted, comments, change_log
        FROM SMA_TABLES.HMDA_form_tab
    """
    params = None
    if customer_id:
        query += " WHERE data_field_number = %s"
        params = (customer_id,)
    
    # Always order by ID to keep the UI Serial Number sequence stable
    query += " ORDER BY id ASC" 
    return execute_query(query, params, fetch=True)

@app.post("/api/add")
async def add_entry(payload: Dict[str, Any]):
    now = datetime.now()
    timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S')
    initial_log = f"[{timestamp_str}] Record created"
    
    query = """
        INSERT INTO SMA_TABLES.HMDA_form_tab (
            field_label, data_field_number, encapture_extraction_field_code,
            loan_originated, denied, withdrawn, file_closed_for_incompleteness,
            approved_not_accepted, comments, change_log, record_update_date
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
    """
    
    params = (
        payload.get('field_label'),
        payload.get('data_field_number'),
        payload.get('encapture_extraction_field_code'),
        payload.get('loan_originated', 'No'),
        payload.get('denied', 'No'),
        payload.get('withdrawn', 'No'),
        payload.get('file_closed_for_incompleteness', 'No'),
        payload.get('approved_not_accepted', 'No'),
        initial_log,
        initial_log,
        now
    )
    
    try:
        execute_query(query, params)
        return {"success": True, "message": "Entry created successfully"}
    except Exception as e:
        logger.error(f"Insert failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/update/{row_id}")
async def update_row(row_id: int, payload: Dict[str, Any]):
    if not payload:
        raise HTTPException(status_code=400, detail="No valid data provided")
    
    # 1. Fetch current record to compare old vs new values
    existing = execute_query(
        "SELECT * FROM SMA_TABLES.HMDA_form_tab WHERE id = %s", 
        (row_id,), fetch=True
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Row not found")

    record = existing[0]
    old_history = record['change_log'] or ""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    changes_text = []
    set_clauses = []
    params = []

    # 2. Compare each field in the payload to the existing record
    for field, new_value in payload.items():
        if field in ['change_log', 'comments', 'id']: continue 
        
        old_value = str(record.get(field, "")).strip()
        new_value_str = str(new_value).strip()

        # Only log if the value actually changed
        if old_value != new_value_str:
            set_clauses.append(f"{field} = %s")
            params.append(new_value_str)
            # Format: 'field' from 'old' to 'new'
            changes_text.append(f"'{field}' from '{old_value}' to '{new_value_str}'")

    if changes_text:
        # 3. Create the formatted history entry
        new_entry = f"[{timestamp}]: Modified " + ", ".join(changes_text)
        updated_history = f"{old_history}\n{new_entry}".strip()
    else:
        # No changes detected
        return {"success": True, "message": "No changes detected", "new_history": old_history}

    # 4. Prepare parameters for the UPDATE query
    # Append the history to both columns and include the row_id for the WHERE clause
    params.extend([updated_history, updated_history, datetime.now(), row_id])
    
    query = f"""
        UPDATE SMA_TABLES.HMDA_form_tab
        SET {', '.join(set_clauses)},
            comments = %s,
            change_log = %s,
            record_update_date = %s
        WHERE id = %s
    """
    
    execute_query(query, tuple(params))
    
    return {
        "success": True,
        "new_history": updated_history
    }

@app.delete("/api/delete/{row_id}")
async def delete_row(row_id: int):
    execute_query("DELETE FROM SMA_TABLES.HMDA_form_tab WHERE id = %s", (row_id,))
    return {"success": True, "message": f"Deleted row {row_id}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)