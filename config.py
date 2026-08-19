# config.py
import os

class Config:
    # Update these values to match your local PostgreSQL setup
    DB_HOST = "10.5.18.102"
    DB_NAME = "23CS10082"  # The name of your database
    DB_USER = "23CS10082"     # Your PostgreSQL username (usually 'postgres')
    DB_PASS = "23CS10082"     # Your PostgreSQL password
    
    # Secret key for session management (Flash messages)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-for-maisql-project'
