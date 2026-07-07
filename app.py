from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import MySQLdb.cursors
import subprocess  # Import subprocess to execute external scripts

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'root'
app.config['MYSQL_DB'] = 'user_auth'
app.config['MYSQL_PORT'] = 3307  # Ensure this is an integer

mysql = MySQL(app)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
        account = cursor.fetchone()
        if account:
            session['loggedin'] = True
            session['id'] = account['id']
            session['username'] = account['username']
            session['role'] = account['role']

            # Redirect to aa.py execution if user is logged in
            if account['role'] == 'admin':
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('execute_aa'))
        else:
            flash('Incorrect username/password!')
    return render_template('login.html')

@app.route('/execute_aa')
def execute_aa():
    if 'loggedin' in session:
        try:
            # Run the Tkinter-based emotion detection system
            subprocess.Popen(['python', 'emotion_music_system.py'])  # Replace with actual path to the Tkinter script
            return render_template('aa.html', username=session['username'])
        except Exception as e:
            return f"Error running the emotion detection script: {str(e)}"
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        cursor = mysql.connection.cursor()
        cursor.execute('INSERT INTO users (username, password, role) VALUES (%s, %s, %s)', (username, password, role))
        mysql.connection.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/admin')
def admin():
    if 'loggedin' in session and session['role'] == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT id, username FROM users WHERE role = "client"')
        clients = cursor.fetchall()
        return render_template('admin.html', clients=clients)
    return redirect(url_for('login'))

@app.route('/delete/<int:id>', methods=['POST'])
def delete(id):
    if 'loggedin' in session and session['role'] == 'admin':
        cursor = mysql.connection.cursor()
        cursor.execute('DELETE FROM users WHERE id = %s', (id,))
        mysql.connection.commit()
        flash('Client deleted successfully!')
    return redirect(url_for('admin'))

@app.route('/logout')
def logout():
    session.clear()  # Clears all session data
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
