# Updated routes.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from app import mysql
import MySQLdb.cursors
import re

main = Blueprint('main', __name__)

def get_db():
    return mysql.connection

@main.route('/')
def home():
    return render_template('home.html')

@main.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip().replace(" ", "_").lower()
        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor()
        cursor.execute('SELECT * FROM users WHERE email = %s OR username = %s', (email, username))
        account = cursor.fetchone()

        if account:
            flash('Account already exists!')
            return redirect(url_for('main.register'))

        cursor.execute('INSERT INTO users (username, email, password) VALUES (%s, %s, %s)', (username, email, password))

        create_table_query = f"""
            CREATE TABLE `{username}` (
                serial_number INT PRIMARY KEY AUTO_INCREMENT,
                tournament_name VARCHAR(255)
            )
        """
        cursor.execute(create_table_query)

        mysql.connection.commit()
        cursor.close()

        flash('Registration successful!')
        return redirect(url_for('main.login'))

    return render_template('register.html')

@main.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
        user = cursor.fetchone()
        cursor.close()

        if user:
            session['loggedin'] = True
            session['username'] = user['username']
            flash('Logged in successfully!')
            return redirect(url_for('main.user_dashboard', username=user['username']))
        else:
            flash('Incorrect Username or password!')
            return redirect(url_for('main.login'))

    return render_template('login.html')

@main.route('/<username>')
def user_dashboard(username):
    if 'loggedin' in session and session['username'] == username:
        return render_template('dashboard.html', username=session['username'])
    return redirect(url_for('main.login'))

@main.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!')
    return redirect(url_for('main.home'))

@main.route('/my_tournaments')
def my_tournaments():
    if 'loggedin' in session:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM tournaments WHERE created_by = %s', (session['username'],))
        tournaments = cursor.fetchall()
        cursor.close()

        return render_template('my_tournaments.html', tournaments=tournaments)
    return redirect(url_for('main.login'))

@main.route('/<username>/create_new_tournament', methods=['GET', 'POST'])
def create_new_tournament(username):
    if 'loggedin' not in session or session['username'] != username:
        return redirect(url_for('main.login'))

    if request.method == 'POST':
        tournament_name = request.form['name']
        tournament_description = request.form['description']

        cursor = mysql.connection.cursor()
        cursor.execute('INSERT INTO tournaments (name, description, created_by) VALUES (%s, %s, %s)',
                       (tournament_name, tournament_description, username))
        mysql.connection.commit()
        cursor.close()

        flash('Tournament created successfully!')
        return redirect(url_for('main.user_dashboard', username=username))

    return render_template('create_tournament_type.html', username=username)

@main.route('/create_tournament_type', methods=['GET', 'POST'])
def create_tournament_type():
    if 'loggedin' not in session:
        return redirect(url_for('main.login'))

    if request.method == 'POST':
        tournament_type = request.form['type']
        if tournament_type == 'all_in_one':
            return redirect(url_for('main.create_all_in_one_tournament'))
        elif tournament_type == 'grouped':
            return redirect(url_for('main.create_grouped_tournament'))

    return render_template('create_tournament_type.html')

@main.route('/create_all_in_one_tournament', methods=['GET', 'POST'])
def create_all_in_one_tournament():
    if 'loggedin' not in session:
        return redirect(url_for('main.login'))

    if request.method == 'POST':
        try:
            tournament_name = request.form['tournament_name'].strip().replace(" ", "_").lower()
            tournament_type = request.form['tournament_type']
            created_by = session['username']

            players = []
            for i in range(1, 151):
                player = request.form.get(f'player_{i}')
                if player and player.strip() != "":
                    players.append((i, player.strip()))

            if not players:
                flash("Please enter at least one player.", 'danger')
                return redirect(url_for('main.create_all_in_one_tournament'))

            cursor = mysql.connection.cursor()

            cursor.execute('''
                INSERT INTO tournaments (name, type, created_by)
                VALUES (%s, %s, %s)
            ''', (tournament_name, tournament_type, created_by))
            tournament_id = cursor.lastrowid

            cursor.execute(f'''
                CREATE TABLE IF NOT EXISTS tournament_{tournament_id} (
                    serial_number INT PRIMARY KEY,
                    player VARCHAR(255) NOT NULL
                )
            ''')

            for serial, name in players:
                cursor.execute(f'''
                    INSERT INTO tournament_{tournament_id} (serial_number, player)
                    VALUES (%s, %s)
                ''', (serial, name))

            mysql.connection.commit()
            return redirect(url_for('main.tournament_rounds', tournament_id=tournament_id, round_num=1))

        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error creating tournament: {str(e)}", 'danger')
            return redirect(url_for('main.create_all_in_one_tournament'))
        finally:
            cursor.close()

    return render_template('create_all_in_one_tournament.html')

@main.route('/tournament/<int:tournament_id>/round/<int:round_num>', methods=['GET'])
def tournament_rounds(tournament_id, round_num):
    try:
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute(f"SELECT serial_number, player FROM tournament_{tournament_id}")
        players = cursor.fetchall()
        cursor.close()

        players_list = [(player['serial_number'], player['player']) for player in players]
        return render_template('tournament_round.html', tournament_name=f'Tournament {tournament_id}', players=players_list)
    except Exception as e:
        flash(f"Error loading tournament round: {str(e)}", 'danger')
        return redirect(url_for('main.user_dashboard', username=session['username']))

@main.route('/process_round/<tournament_name>', methods=['POST'])
def process_round(tournament_name):
    flash("Round processed successfully (stub).")
    return redirect(url_for('main.user_dashboard', username=session['username']))
@main.route('/create_grouped_tournament', methods=['GET', 'POST'])
def create_grouped_tournament():
    if 'loggedin' not in session:
        return redirect(url_for('main.login'))

    if request.method == 'POST':
        try:
            tournament_name = request.form['tournament_name'].strip().replace(" ", "_").lower()
            group_size = int(request.form['group_size'])
            num_groups = int(request.form['num_groups'])
            created_by = session['username']

            cursor = mysql.connection.cursor()
            cursor.execute('''
                INSERT INTO tournaments (name, type, created_by)
                VALUES (%s, %s, %s)
            ''', (tournament_name, 'grouped', created_by))
            tournament_id = cursor.lastrowid

            cursor.execute(f'''
                CREATE TABLE IF NOT EXISTS grouped_tournament_{tournament_id} (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    group_number INT,
                    player_name VARCHAR(255)
                )
            ''')

            for g in range(1, num_groups + 1):
                for p in range(1, group_size + 1):
                    player_key = f'group_{g}_player_{p}'
                    player_name = request.form.get(player_key)
                    if player_name:
                        cursor.execute(f'''
                            INSERT INTO grouped_tournament_{tournament_id} (group_number, player_name)
                            VALUES (%s, %s)
                        ''', (g, player_name.strip()))

            mysql.connection.commit()
            flash("Grouped tournament created successfully!", "success")
            return redirect(url_for('main.user_dashboard', username=created_by))

        except Exception as e:
            mysql.connection.rollback()
            flash(f"Error creating grouped tournament: {str(e)}", 'danger')
            return redirect(url_for('main.create_grouped_tournament'))

        finally:
            cursor.close()

    return render_template('create_grouped_tournament.html')





