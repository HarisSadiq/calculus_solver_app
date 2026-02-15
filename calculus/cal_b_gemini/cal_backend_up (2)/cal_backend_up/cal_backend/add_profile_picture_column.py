"""
Migration script to add profile_picture column to users table.
Run this once to update the database schema.
"""
from database import engine
from sqlalchemy import text

def add_profile_picture_column():
    """Add profile_picture column to users table if it doesn't exist"""
    try:
        with engine.connect() as connection:
            # Check if column already exists
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='users' AND column_name='profile_picture'
            """)
            
            result = connection.execute(check_query)
            if result.fetchone():
                print("Column 'profile_picture' already exists in users table.")
                return
            
            # Add the column
            alter_query = text("""
                ALTER TABLE users 
                ADD COLUMN profile_picture TEXT
            """)
            
            connection.execute(alter_query)
            connection.commit()
            print("Successfully added 'profile_picture' column to users table!")
            
    except Exception as e:
        print(f"Error adding column: {e}")
        raise

if __name__ == "__main__":
    print("Adding profile_picture column to users table...")
    add_profile_picture_column()
    print("Migration completed!")
