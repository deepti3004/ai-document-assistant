import sqlite3

# Connect to the existing SQLite database
connection = sqlite3.connect("chat_history.db")

cursor = connection.cursor()

# Check existing columns in the messages table
cursor.execute("PRAGMA table_info(messages)")

columns = [column[1] for column in cursor.fetchall()]

# Add sources column only if it does not already exist
if "sources" not in columns:
    cursor.execute(
        "ALTER TABLE messages ADD COLUMN sources JSON"
    )

    connection.commit()
    print("Sources column added successfully!")

else:
    print("Sources column already exists.")
    
for column in cursor.fetchall():
    print(column[1])

# Close database connection
connection.close()
