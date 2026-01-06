from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3
import random
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET', 'dev-secret')
DATABASE = 'game.db'


def get_db_connection():
	conn = sqlite3.connect(DATABASE)
	conn.row_factory = sqlite3.Row
	return conn


def init_db():
	conn = get_db_connection()
	cur = conn.cursor()
	cur.execute(
		'''
		CREATE TABLE IF NOT EXISTS games (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			secret INTEGER NOT NULL,
			attempts INTEGER NOT NULL DEFAULT 0,
			active INTEGER NOT NULL DEFAULT 1,
			created_at TEXT NOT NULL
		)
		'''
	)
	conn.commit()
	conn.close()


def create_game():
	secret = random.randint(1, 100)
	created_at = datetime.utcnow().isoformat()
	conn = get_db_connection()
	cur = conn.cursor()
	cur.execute('INSERT INTO games (secret, attempts, active, created_at) VALUES (?, ?, ?, ?)',
				(secret, 0, 1, created_at))
	game_id = cur.lastrowid
	conn.commit()
	conn.close()
	return game_id


def get_game(game_id):
	conn = get_db_connection()
	game = conn.execute('SELECT * FROM games WHERE id = ?', (game_id,)).fetchone()
	conn.close()
	return game


def update_game_attempt(game_id, attempts, active=None):
	conn = get_db_connection()
	cur = conn.cursor()
	if active is None:
		cur.execute('UPDATE games SET attempts = ? WHERE id = ?', (attempts, game_id))
	else:
		cur.execute('UPDATE games SET attempts = ?, active = ? WHERE id = ?', (attempts, active, game_id))
	conn.commit()
	conn.close()


@app.route('/', methods=['GET', 'POST'])
def index():
	# start a new game if none in session or user requested
	if 'game_id' not in session or request.args.get('new') == '1':
		game_id = create_game()
		session['game_id'] = game_id
		return redirect(url_for('index'))

	game = get_game(session['game_id'])
	if game is None:
		# game not found, create a new one
		game_id = create_game()
		session['game_id'] = game_id
		return redirect(url_for('index'))

	message = None
	result = None

	if request.method == 'POST':
		try:
			guess = int(request.form.get('guess', '').strip())
		except ValueError:
			message = 'Please enter a valid integer.'
			return render_template('index.html', message=message, game=game)

		attempts = game['attempts'] + 1
		secret = game['secret']

		if guess < secret:
			result = 'low'
			message = 'Too low.'
		elif guess > secret:
			result = 'high'
			message = 'Too high.'
		else:
			result = 'correct'
			message = f'Correct! You guessed the number in {attempts} attempts.'
			update_game_attempt(game['id'], attempts, active=0)
			# clear session so user can start a new game
			session.pop('game_id', None)
			return render_template('index.html', message=message, game=None)

		update_game_attempt(game['id'], attempts)
		# reload game state
		game = get_game(game['id'])

	return render_template('index.html', message=message, game=game)
if __name__ == '__main__':
	init_db()
	app.run(debug=True) 

     