from flask import Flask
from flask_mysqldb import MySQL

mysql = MySQL()

def create_app():
    app = Flask(__name__)
    app.secret_key = 'your_secret_key_here'
    
    # MySQL configuration
    app.config['MYSQL_HOST'] = 'localhost'
    app.config['MYSQL_USER'] = 'root'
    app.config['MYSQL_PASSWORD'] = 'jainsahab'
    app.config['MYSQL_DB'] = 'tourmate'
    
    mysql.init_app(app)
    
    from .routes import main
    app.register_blueprint(main)
    
    return app

