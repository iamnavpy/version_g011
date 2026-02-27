from fastapi import FastAPI, Request, Body, HTTPException, Response, Cookie, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import sqlite3
from datetime import datetime
import logging
import json
import os
import re
import hashlib
import secrets
import io

# openpyxl for Excel read/write
try:
    import openpyxl
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

# pandas for reading template
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="HMDA Data Management API",
    description="API for managing HMDA form data with persistent change history",
    version="4.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory="templates")

DB_FILE = "hmda_data.db"
USERS_FILE = "users.json"
SESSIONS_FILE = "sessions.json"
TEMPLATE_FILE = "new customer _data.xlsx"  # Template file for new customers

# Predefined seed customers — dynamic ones are merged at runtime from the DB
SEED_CUSTOMERS = [
    "Shore HMDA Commercial",
    "Shore HMDA Consumer",
    "Shore HMDA Business",
    "Magnolia",
    "Frendsom"
]

EXCEL_COLUMN_MAP = {
    "Data Field Number": "data_field_number",
    "Field Label (HMDA Input Form)": "field_label",
    "Encapture Extraction Field Code": "encapture_extraction_field_code",
    "Loan Originated": "loan_originated",
    "Denied": "denied",
    "Withdrawn": "withdrawn",
    "File Closed for Incompleteness": "file_closed_for_incompleteness",
    "Approved not Accepted": "approved_not_accepted",
    "Comments": "comments",
}

PROTECTED_COLUMNS = [
    'id', 'customer_name', 'data_field_number', 'field_label',
    'encapture_extraction_field_code', 'loan_originated', 'denied',
    'withdrawn', 'file_closed_for_incompleteness', 'approved_not_accepted',
    'comments', 'change_log', 'record_update_date'
]

# ==============================
# USER MANAGEMENT
# ==============================

def init_users_file():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w') as f:
            json.dump({"users": []}, f, indent=2)

def init_sessions_file():
    if not os.path.exists(SESSIONS_FILE):
        with open(SESSIONS_FILE, 'w') as f:
            json.dump({"sessions": {}}, f, indent=2)

def load_users():
    init_users_file()
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_users(data):
    with open(USERS_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def load_sessions():
    init_sessions_file()
    with open(SESSIONS_FILE, 'r') as f:
        return json.load(f)

def save_sessions(data):
    with open(SESSIONS_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_session_token() -> str:
    return secrets.token_urlsafe(32)

def verify_session(session_token: Optional[str]) -> Optional[Dict]:
    if not session_token:
        return None
    sessions = load_sessions()
    return sessions.get("sessions", {}).get(session_token)

# ==============================
# DATABASE HELPERS
# ==============================

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        logger.error(f"Database connection error: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

def execute_query(query: str, params: tuple = None, fetch: bool = False):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        if fetch:
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]
            conn.commit()
            return result
        conn.commit()
        return True
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def get_all_columns():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(HMDA_form_tab)")
    cols = cursor.fetchall()
    conn.close()
    return cols

def get_all_customers_from_db() -> List[str]:
    """Merge seed list with any dynamically added customers in the DB."""
    try:
        rows = execute_query(
            "SELECT DISTINCT customer_name FROM HMDA_form_tab ORDER BY customer_name ASC",
            fetch=True
        )
        db_names = [r["customer_name"] for r in rows if r["customer_name"]]
    except Exception:
        db_names = []

    merged = list(SEED_CUSTOMERS)
    for name in db_names:
        if name not in merged:
            merged.append(name)
    return merged

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS HMDA_form_tab (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            data_field_number TEXT,
            field_label TEXT,
            encapture_extraction_field_code TEXT,
            loan_originated TEXT,
            denied TEXT,
            withdrawn TEXT,
            file_closed_for_incompleteness TEXT,
            approved_not_accepted TEXT,
            comments TEXT,
            change_log TEXT,
            record_update_date TEXT
        )
    """)
    # Lightweight registry so new customer names survive even if all their rows
    # are deleted — keeping them visible in the dropdown.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_registry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ==============================
# AUTH ENDPOINTS
# ==============================

@app.get("/", response_class=HTMLResponse)
def redirect_to_login():
    return RedirectResponse(url="/login")

@app.get("/login", response_class=HTMLResponse)
def show_login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/api/login")
async def login(username: str = Body(...), password: str = Body(...)):
    users_data = load_users()
    user = next((u for u in users_data.get("users", []) if u["username"] == username), None)
    
    if not user or user["password"] != hash_password(password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    session_token = create_session_token()
    sessions = load_sessions()
    sessions["sessions"][session_token] = {
        "username": username,
        "role": user.get("role", "user"),
        "created_at": datetime.now().isoformat()
    }
    save_sessions(sessions)
    
    response = JSONResponse(content={
        "success": True,
        "username": username,
        "role": user.get("role", "user")
    })
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=86400,
        samesite="lax"
    )
    return response

@app.post("/api/register")
async def register(username: str = Body(...), password: str = Body(...), role: str = Body("user")):
    users_data = load_users()
    
    if any(u["username"] == username for u in users_data.get("users", [])):
        raise HTTPException(status_code=400, detail="Username already exists")
    
    users_data["users"].append({
        "username": username,
        "password": hash_password(password),
        "role": role,
        "created_at": datetime.now().isoformat()
    })
    save_users(users_data)
    
    return {"success": True, "message": "User registered successfully"}

@app.post("/api/logout")
async def logout(session_token: Optional[str] = Cookie(None)):
    if session_token:
        sessions = load_sessions()
        if session_token in sessions.get("sessions", {}):
            del sessions["sessions"][session_token]
            save_sessions(sessions)
    
    response = JSONResponse(content={"success": True})
    response.delete_cookie("session_token")
    return response

@app.get("/api/check-auth")
async def check_auth(session_token: Optional[str] = Cookie(None)):
    session = verify_session(session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return {"authenticated": True, "username": session["username"], "role": session.get("role", "user")}

# ==============================
# DATA ENDPOINTS
# ==============================

@app.get("/table", response_class=HTMLResponse)
def show_table(request: Request, session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        return RedirectResponse(url="/login")
    return templates.TemplateResponse("table.html", {"request": request})

@app.get("/api/customers")
async def get_customers(session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return {"customers": get_all_customers_from_db()}

@app.get("/api/columns")
async def get_columns(session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    cols = get_all_columns()
    return {"columns": [{"name": col[1], "type": col[2]} for col in cols]}

@app.get("/api/data")
async def get_data(customer_name: Optional[str] = None, session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if not customer_name:
        return {"data": [], "columns": [col[1] for col in get_all_columns()]}
    
    query = "SELECT * FROM HMDA_form_tab WHERE customer_name = ? ORDER BY id ASC"
    data = execute_query(query, (customer_name,), fetch=True)
    columns = [col[1] for col in get_all_columns()]
    
    return {"data": data, "columns": columns}

@app.post("/api/add")
async def add_row(row_data: Dict = Body(...), session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    row_data['record_update_date'] = now
    row_data.setdefault('change_log', '')
    row_data.setdefault('comments', '')
    
    all_cols = [col[1] for col in get_all_columns()]
    cols_to_insert = [c for c in row_data if c in all_cols and c != 'id']
    
    query = f"INSERT INTO HMDA_form_tab ({', '.join(cols_to_insert)}) VALUES ({', '.join(['?']*len(cols_to_insert))})"
    execute_query(query, tuple(row_data[c] for c in cols_to_insert))
    
    return {"success": True, "message": "Row added successfully"}

@app.put("/api/update/{row_id}")
async def update_row(row_id: int, updates: Dict = Body(...), session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    # Get current row
    current = execute_query("SELECT * FROM HMDA_form_tab WHERE id = ?", (row_id,), fetch=True)
    if not current:
        raise HTTPException(status_code=404, detail="Row not found")
    
    current_row = current[0]
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # Build history
    history_entries = []
    for field, new_val in updates.items():
        old_val = current_row.get(field, '')
        if str(old_val) != str(new_val):
            history_entries.append(f"[{now}] {field}: '{old_val}' → '{new_val}'")
    
    new_history = "\n".join(history_entries)
    existing_history = current_row.get('comments', '') or ''
    combined_history = (existing_history + "\n" + new_history).strip() if existing_history else new_history
    
    updates['comments'] = combined_history
    updates['change_log'] = combined_history
    updates['record_update_date'] = now
    
    set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
    query = f"UPDATE HMDA_form_tab SET {set_clause} WHERE id = ?"
    execute_query(query, tuple(list(updates.values()) + [row_id]))
    
    return {"success": True, "message": "Row updated", "new_history": combined_history}

@app.delete("/api/delete/{row_id}")
async def delete_row(row_id: int, session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    execute_query("DELETE FROM HMDA_form_tab WHERE id = ?", (row_id,))
    return {"success": True, "message": "Row deleted"}

@app.post("/api/duplicate/{row_id}")
async def duplicate_row(row_id: int, session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    original = execute_query("SELECT * FROM HMDA_form_tab WHERE id = ?", (row_id,), fetch=True)
    if not original:
        raise HTTPException(status_code=404, detail="Row not found")
    
    row_data = dict(original[0])
    row_data.pop('id', None)
    row_data['record_update_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    all_cols = [col[1] for col in get_all_columns()]
    cols_to_insert = [c for c in row_data if c in all_cols and c != 'id']
    
    query = f"INSERT INTO HMDA_form_tab ({', '.join(cols_to_insert)}) VALUES ({', '.join(['?']*len(cols_to_insert))})"
    execute_query(query, tuple(row_data[c] for c in cols_to_insert))
    
    return {"success": True, "message": "Row duplicated"}

# ==============================
# COLUMN MANAGEMENT
# ==============================

@app.post("/api/add-column")
async def add_column(
    column_name: str = Body(...),
    column_type: str = Body("TEXT"),
    session_token: Optional[str] = Cookie(None)
):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if not column_name:
        raise HTTPException(status_code=400, detail="Column name is required")
    if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', column_name):
        raise HTTPException(status_code=400, detail="Invalid column name.")
    if column_type not in ["TEXT", "INTEGER", "REAL", "DATE"]:
        column_type = "TEXT"

    existing_cols = [col[1] for col in get_all_columns()]
    if column_name in existing_cols:
        raise HTTPException(status_code=400, detail=f"Column '{column_name}' already exists")

    try:
        execute_query(f"ALTER TABLE HMDA_form_tab ADD COLUMN {column_name} {column_type}")
        return {"success": True, "message": f"Column '{column_name}' ({column_type}) added successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/delete-column/{column_name}")
async def delete_column(column_name: str, session_token: Optional[str] = Cookie(None)):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    if column_name in PROTECTED_COLUMNS:
        raise HTTPException(status_code=400, detail=f"Cannot delete protected column '{column_name}'")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA table_info(HMDA_form_tab)")
        columns = cursor.fetchall()
        if column_name not in [c[1] for c in columns]:
            raise HTTPException(status_code=404, detail=f"Column '{column_name}' does not exist")

        new_col_defs, keep_col_names = [], []
        for col in columns:
            cid, name, col_type, notnull, dflt_value, pk = col
            if name == column_name:
                continue
            keep_col_names.append(name)
            col_def = f"{name} {col_type}"
            if pk:
                col_def += " PRIMARY KEY AUTOINCREMENT"
            if notnull and not pk:
                col_def += " NOT NULL"
            if dflt_value is not None and not pk:
                col_def += f" DEFAULT {dflt_value}"
            new_col_defs.append(col_def)

        cursor.execute("PRAGMA foreign_keys = OFF")
        cursor.execute(f"CREATE TABLE HMDA_form_tab_new ({', '.join(new_col_defs)})")
        cursor.execute(f"INSERT INTO HMDA_form_tab_new SELECT {', '.join(keep_col_names)} FROM HMDA_form_tab")
        cursor.execute("DROP TABLE HMDA_form_tab")
        cursor.execute("ALTER TABLE HMDA_form_tab_new RENAME TO HMDA_form_tab")
        cursor.execute("PRAGMA foreign_keys = ON")
        conn.commit()
        return {"success": True, "message": f"Column '{column_name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

# ==============================
# NEW CUSTOMER FUNCTIONALITY
# ==============================

@app.get("/api/template-data")
async def get_template_data(session_token: Optional[str] = Cookie(None)):
    """Get the default template data from Excel file for new customers"""
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if not PANDAS_AVAILABLE:
        raise HTTPException(status_code=500, detail="pandas not installed")
    
    if not os.path.exists(TEMPLATE_FILE):
        raise HTTPException(status_code=404, detail="Template file not found")
    
    try:
        df = pd.read_excel(TEMPLATE_FILE)
        template_data = []
        
        def safe_str(val):
            return str(val).strip() if not pd.isna(val) else ""

        for _, row in df.iterrows():
            # Skip empty rows
            if pd.isna(row.iloc[0]):
                continue
            
            record = {
                "data_field_number": safe_str(row.iloc[0]),
                "field_label": safe_str(row.iloc[1]),
                "encapture_extraction_field_code": safe_str(row.iloc[2]),
                "loan_originated": safe_str(row.iloc[3]) if len(row) > 3 else "",
                "denied": safe_str(row.iloc[4]) if len(row) > 4 else "",
                "withdrawn": safe_str(row.iloc[5]) if len(row) > 5 else "",
                "file_closed_for_incompleteness": safe_str(row.iloc[6]) if len(row) > 6 else "",
                "approved_not_accepted": safe_str(row.iloc[7]) if len(row) > 7 else ""
            }
            template_data.append(record)
        
        return {"success": True, "data": template_data}
    except Exception as e:
        logger.error(f"Error reading template file: {e}")
        raise HTTPException(status_code=500, detail=f"Error reading template: {str(e)}")

@app.post("/api/create-customer")
async def create_customer(
    customer_name: str = Body(...),
    template_data: List[Dict] = Body(...),
    session_token: Optional[str] = Cookie(None)
):
    """Create a new customer with template data"""
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    
    if not customer_name or not customer_name.strip():
        raise HTTPException(status_code=400, detail="Customer name is required")
    
    customer_name = customer_name.strip()
    
    # Check if customer already exists
    existing = execute_query(
        "SELECT COUNT(*) as count FROM HMDA_form_tab WHERE customer_name = ?",
        (customer_name,),
        fetch=True
    )
    
    if existing and existing[0]['count'] > 0:
        raise HTTPException(status_code=400, detail=f"Customer '{customer_name}' already exists")
    
    # Register customer
    try:
        execute_query(
            "INSERT OR IGNORE INTO customer_registry (customer_name, created_at) VALUES (?, ?)",
            (customer_name, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        )
    except:
        pass  # Ignore if already exists
    
    # Insert template data
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    inserted = 0
    
    all_cols = [col[1] for col in get_all_columns()]
    
    for record in template_data:
        # Add required fields
        record['customer_name'] = customer_name
        record['record_update_date'] = now
        record['comments'] = ''
        record['change_log'] = ''
        
        # Filter to only existing columns
        cols_to_insert = [c for c in record if c in all_cols and c != 'id']
        
        try:
            query = f"INSERT INTO HMDA_form_tab ({', '.join(cols_to_insert)}) VALUES ({', '.join(['?']*len(cols_to_insert))})"
            execute_query(query, tuple(record[c] for c in cols_to_insert))
            inserted += 1
        except Exception as e:
            logger.error(f"Error inserting row: {e}")
            continue
    
    return {
        "success": True,
        "message": f"Customer '{customer_name}' created with {inserted} records",
        "inserted": inserted
    }

# ==============================
# EXCEL IMPORT / EXPORT
# ==============================

@app.post("/api/import-excel")
async def import_excel(
    customer_name: str,
    file: UploadFile = File(...),
    session_token: Optional[str] = Cookie(None)
):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not OPENPYXL_AVAILABLE:
        raise HTTPException(status_code=500, detail="openpyxl not installed")
    if not customer_name:
        raise HTTPException(status_code=400, detail="customer_name is required")

    contents = await file.read()
    try:
        wb = load_workbook(filename=io.BytesIO(contents), data_only=True)
        ws = wb.active
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read Excel: {e}")

    header_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), None)
    if not header_row:
        raise HTTPException(status_code=400, detail="No header row found")

    excel_headers = [str(h).strip() if h is not None else "" for h in header_row]
    existing_db_cols = [col[1] for col in get_all_columns()]
    header_to_db, new_cols_to_add = {}, []

    for h in excel_headers:
        if not h:
            continue
        if h in EXCEL_COLUMN_MAP:
            header_to_db[h] = EXCEL_COLUMN_MAP[h]
        else:
            sanitised = re.sub(r'[^a-zA-Z0-9_]', '_', h).strip('_').lower()
            sanitised = re.sub(r'_+', '_', sanitised) or f"col_{len(header_to_db)}"
            if not sanitised[0].isalpha() and sanitised[0] != '_':
                sanitised = '_' + sanitised
            header_to_db[h] = sanitised
            if sanitised not in existing_db_cols and sanitised not in new_cols_to_add:
                new_cols_to_add.append(sanitised)

    for new_col in new_cols_to_add:
        try:
            execute_query(f"ALTER TABLE HMDA_form_tab ADD COLUMN {new_col} TEXT")
            existing_db_cols.append(new_col)
        except Exception as e:
            logger.warning(f"Could not add column '{new_col}': {e}")

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    inserted, skipped = 0, 0

    for row_values in ws.iter_rows(min_row=2, values_only=True):
        if all(v is None or str(v).strip() == "" for v in row_values):
            skipped += 1
            continue

        row_dict = {}
        for i, h in enumerate(excel_headers):
            if not h or h not in header_to_db:
                continue
            db_col = header_to_db[h]
            val = row_values[i] if i < len(row_values) else None
            row_dict[db_col] = str(val).strip() if val is not None else ''

        row_dict.update({'customer_name': customer_name, 'change_log': '',
                         'record_update_date': now})
        row_dict.setdefault('comments', '')

        cols_to_insert = [c for c in row_dict if c in existing_db_cols and c != 'id']
        try:
            execute_query(
                f"INSERT INTO HMDA_form_tab ({', '.join(cols_to_insert)}) "
                f"VALUES ({', '.join(['?']*len(cols_to_insert))})",
                tuple(row_dict[c] for c in cols_to_insert)
            )
            inserted += 1
        except Exception as e:
            logger.error(f"Row insert failed: {e}")
            skipped += 1

    return {
        "success": True,
        "message": f"Import complete. {inserted} rows inserted, {skipped} skipped.",
        "inserted": inserted, "skipped": skipped,
        "new_columns_added": new_cols_to_add
    }


@app.get("/api/export-excel")
def export_excel(
    customer_name: Optional[str] = None,
    session_token: Optional[str] = Cookie(None)
):
    if not verify_session(session_token):
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not OPENPYXL_AVAILABLE:
        raise HTTPException(status_code=500, detail="openpyxl not installed")

    query = "SELECT * FROM HMDA_form_tab"
    params = None
    if customer_name:
        query += " WHERE customer_name = ?"
        params = (customer_name,)
    rows = execute_query(query + " ORDER BY id ASC", params, fetch=True)
    db_cols = get_all_columns()

    reverse_map = {v: k for k, v in EXCEL_COLUMN_MAP.items()}
    label_map = {'id': 'S.No', 'customer_name': 'Customer Name',
                 'change_log': 'Change Log', 'record_update_date': 'Record Update Date'}

    col_headers = [
        label_map.get(col[1]) or reverse_map.get(col[1]) or col[1].replace('_', ' ').title()
        for col in db_cols
    ]

    wb = Workbook()
    ws = wb.active
    ws.title = (customer_name or "All Data")[:31]

    hfont = Font(bold=True, color="FFFFFF", size=11)
    hfill = PatternFill("solid", fgColor="4E73DF")
    halign = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="D3D3D3")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    alt_fill = PatternFill("solid", fgColor="F8F9FC")
    dalign = Alignment(vertical="top", wrap_text=True)

    ws.row_dimensions[1].height = 35
    for ci, header in enumerate(col_headers, 1):
        c = ws.cell(row=1, column=ci, value=header)
        c.font, c.fill, c.alignment, c.border = hfont, hfill, halign, border

    for ri, row in enumerate(rows, 2):
        ws.row_dimensions[ri].height = 20
        fill = alt_fill if ri % 2 == 0 else None
        for ci, col in enumerate(db_cols, 1):
            val = row.get(col[1], '') or ''
            c = ws.cell(row=ri, column=ci, value=val)
            c.alignment, c.border = dalign, border
            if fill:
                c.fill = fill

    for ci, hdr in enumerate(col_headers, 1):
        max_len = len(hdr)
        for ri in range(2, ws.max_row + 1):
            max_len = max(max_len, min(len(str(ws.cell(ri, ci).value or '')), 40))
        ws.column_dimensions[get_column_letter(ci)].width = max_len + 4

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    safe_name = customer_name.replace(' ', '_') if customer_name else 'All'
    filename = f"HMDA_{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)