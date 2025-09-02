class Database:
    def __init__(self, db_name):
        """Initialize the database connection."""
        import sqlite3
        self.connection = sqlite3.connect(db_name)
        self.cursor = self.connection.cursor()

    def create_table(self, table_name, columns):
        """Create a table in the database."""
        columns_with_types = ', '.join([f"{col} TEXT" for col in columns])
        query = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_with_types});"
        self.cursor.execute(query)
        self.connection.commit()

    def insert_data(self, table_name, data):
        """Insert data into the specified table."""
        placeholders = ', '.join(['?'] * len(data))
        query = f"INSERT INTO {table_name} VALUES ({placeholders});"
        self.cursor.execute(query, data)
        self.connection.commit()

    def fetch_data(self, table_name):
        """Fetch all data from the specified table."""
        query = f"SELECT * FROM {table_name};"
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def close(self):
        """Close the database connection."""
        self.connection.close()