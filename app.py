import os
import sqlite3
from pathlib import Path
from flask import Flask, abort, g, redirect, render_template, request, url_for


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(DATABASE=os.getenv('DATABASE_PATH', str(Path(app.instance_path) / 'tasks.db')), APP_VERSION=os.getenv('APP_VERSION', 'local'))
    if config:
        app.config.update(config)

    def db():
        if 'db' not in g:
            g.db = sqlite3.connect(app.config['DATABASE'])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(error=None):
        connection = g.pop('db', None)
        if connection is not None:
            connection.close()

    with app.app_context():
        Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)
        db().execute('CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)))')
        db().commit()

    def get_task(task_id):
        task = db().execute('SELECT * FROM tasks WHERE id = ?', (task_id,)).fetchone()
        if task is None:
            abort(404)
        return task

    def get_title():
        title = request.form.get('title', '').strip()
        if not 1 <= len(title) <= 150:
            abort(400, description='Task title must contain 1 to 150 characters.')
        return title

    @app.get('/')
    def index():
        tasks = db().execute('SELECT * FROM tasks ORDER BY id DESC').fetchall()
        completed = sum(t['completed'] for t in tasks)
        return render_template('index.html', tasks=tasks, total=len(tasks), completed=completed, pending=len(tasks)-completed)

    @app.post('/tasks')
    def add_task():
        db().execute('INSERT INTO tasks (title) VALUES (?)', (get_title(),))
        db().commit()
        return redirect(url_for('index'))

    @app.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
    def edit_task(task_id):
        task = get_task(task_id)
        if request.method == 'POST':
            db().execute('UPDATE tasks SET title = ? WHERE id = ?', (get_title(), task_id))
            db().commit()
            return redirect(url_for('index'))
        return render_template('edit.html', task=task)

    @app.post('/tasks/<int:task_id>/toggle')
    def toggle_task(task_id):
        get_task(task_id)
        db().execute('UPDATE tasks SET completed = 1 - completed WHERE id = ?', (task_id,))
        db().commit()
        return redirect(url_for('index'))

    @app.post('/tasks/<int:task_id>/delete')
    def delete_task(task_id):
        get_task(task_id)
        db().execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        db().commit()
        return redirect(url_for('index'))

    @app.get('/health')
    def health():
        db().execute('SELECT id FROM tasks LIMIT 1').fetchall()
        return {'status': 'healthy'}

    @app.get('/version')
    def version():
        return {'version': app.config['APP_VERSION']}

    return app


if __name__ == '__main__':
    create_app().run(host='127.0.0.1', port=5000)
