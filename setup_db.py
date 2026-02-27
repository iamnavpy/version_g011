import sqlite3
import pandas as pd
import os
from datetime import datetime

DB_FILE = "hmda_data.db"
CSV_FILE = "final_sheet_sma_project.csv"
TEMPLATE_FILE = "new_customer__data.xlsx"

# Customer names
CUSTOMERS = [
    "Shore HMDA Commercial",
    "Shore HMDA Consumer",
    "Shore HMDA Business",
    "Magnolia",
    "Frendsom"
]

def init_db():
    """Initialize SQLite database with schema and sample data"""
    
    # Remove existing database to ensure a clean start
    if os.path.exists(DB_FILE):
        try:
            os.remove(DB_FILE)
            print(f"Removed existing database: {DB_FILE}")
        except PermissionError:
            print(f"Error: Could not delete {DB_FILE}. Ensure no other program is using it.")
            return
    
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        print("=" * 60)
        print("HMDA Database Setup Script (SQLite)")
        print("=" * 60)
        
        # Create table with proper schema
        cursor.execute('''
            CREATE TABLE HMDA_form_tab (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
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
                record_update_date DATETIME
            )
        ''')
        print("✓ Table 'HMDA_form_tab' created successfully.")
        
        # Create customer registry table
        cursor.execute('''
            CREATE TABLE customer_registry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        print("✓ Table 'customer_registry' created successfully.")
        
        # Check if CSV file exists
        if not os.path.exists(CSV_FILE):
            print(f"\n⚠ Warning: {CSV_FILE} not found.")
            print("Creating empty table. You can add data manually through the web interface.")
            conn.commit()
            conn.close()
            print("\n" + "=" * 60)
            print("Setup complete!")
            print("\nNote: Template file for new customers should be named 'new_customer__data.xlsx'")
            print("\nNext steps:")
            print("1. Start the FastAPI server: python main.py")
            print("2. Open your browser to: http://localhost:8000")
            print("3. Create a user account and login")
            print("=" * 60)
            return
        
        # Load data from CSV
        df = pd.read_csv(CSV_FILE)
        print(f"✓ Loaded {len(df)} rows from {CSV_FILE}")
        
        # Insert data for each customer - WITHOUT history entries for initial setup
        records_inserted = 0
        for customer in CUSTOMERS:
            # Register customer
            cursor.execute(
                "INSERT INTO customer_registry (customer_name, created_at) VALUES (?, ?)",
                (customer, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            )
            
            for _, row in df.iterrows():
                # Skip rows with empty first column
                if pd.isna(row.iloc[0]): 
                    continue 
                
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                cursor.execute('''
                    INSERT INTO HMDA_form_tab (
                        customer_name, data_field_number, field_label, 
                        encapture_extraction_field_code, loan_originated, 
                        denied, withdrawn, file_closed_for_incompleteness, 
                        approved_not_accepted, comments, change_log, record_update_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    customer,
                    str(row.iloc[0]) if not pd.isna(row.iloc[0]) else "",
                    str(row.iloc[1]) if not pd.isna(row.iloc[1]) else "",
                    str(row.iloc[2]) if not pd.isna(row.iloc[2]) else "",
                    str(row.iloc[3]) if not pd.isna(row.iloc[3]) else "No",
                    str(row.iloc[4]) if not pd.isna(row.iloc[4]) else "No",
                    str(row.iloc[5]) if not pd.isna(row.iloc[5]) else "No",
                    str(row.iloc[6]) if not pd.isna(row.iloc[6]) else "No",
                    str(row.iloc[7]) if not pd.isna(row.iloc[7]) else "No",
                    "",  # Empty comments - no history for initial setup
                    "",  # Empty change_log - no history for initial setup
                    now
                ))
                records_inserted += 1
        
        conn.commit()
        print(f"✓ Database initialized with {records_inserted} records across {len(CUSTOMERS)} customers.")
        print("\nCustomers created:")
        for customer in CUSTOMERS:
            cursor.execute(
                "SELECT COUNT(*) FROM HMDA_form_tab WHERE customer_name = ?",
                (customer,)
            )
            count = cursor.fetchone()[0]
            print(f"  - {customer}: {count} records")
        
        print("\n✓ All records created WITHOUT initial history entries")
        print("  History will only be added when you modify data through the UI")
        
        # Check for template file
        if os.path.exists(TEMPLATE_FILE):
            print(f"\n✓ Template file '{TEMPLATE_FILE}' found - ready for new customer creation")
        else:
            print(f"\n⚠ Warning: Template file '{TEMPLATE_FILE}' not found")
            print("  Users won't be able to create new customers until this file is added")
        
    except Exception as e:
        print(f"Error during initialization: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()
            print("\nDatabase connection closed.")
    
    print("\n" + "=" * 60)
    print("Setup complete!")
    print("\nNext steps:")
    print("1. Start the FastAPI server: python main.py")
    print("2. Open your browser to: http://localhost:8000")
    print("3. Create a user account and login")
    print("4. Select a customer and start managing data")
    print("5. Use '+ New Customer' in dropdown to create new customers")
    print("\nNote: History tracking will begin when you:")
    print("  • Edit existing rows")
    print("  • Modify any field values")
    print("=" * 60)

if __name__ == "__main__":
    init_db()