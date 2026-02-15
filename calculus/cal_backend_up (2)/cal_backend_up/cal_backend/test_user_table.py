"""Test script to verify users table structure"""
from database import engine
from sqlalchemy import text

try:
    with engine.connect() as connection:
        result = connection.execute(text("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name='users' 
            ORDER BY ordinal_position
        """))
        
        print("Users table columns:")
        for row in result:
            print(f"  - {row[0]}: {row[1]}")
            
        # Check specifically for profile_picture
        check_result = connection.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='users' AND column_name='profile_picture'
        """))
        
        if check_result.fetchone():
            print("\n[OK] profile_picture column exists!")
        else:
            print("\n[ERROR] profile_picture column does NOT exist!")
            
except Exception as e:
    print(f"Error: {e}")
