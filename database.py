import sqlite3
import json
import datetime

def init_db():
    db = sqlite3.connect('database.db')
    db.cursor().execute('''CREATE TABLE IF NOT EXISTS history (
    model_id TEXT PRIMARY KEY,
    data_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    train_name TEXT NOT NULL,
    target TEXT NOT NULL,
    rows INTEGER NOT NULL,
    features INTEGER NOT NULL,
    best_model TEXT NOT NULL,
    results TEXT NOT NULL,
    session_id TEXT NOT NULL)''')

    db.commit()
    db.close()


def save_history(model_id, data_id,  train_name, target, rows, features, best_model,results, session_id):
    db = sqlite3.connect('database.db')
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    res_js = json.dumps( results
    )
    db.cursor().execute('''
    INSERT INTO history(model_id, data_id, created_at, train_name, target, rows, features, best_model, results , session_id)
    VALUES(?,?,?,?,?,?,?,?,?,?)
    ''', (model_id, data_id, created_at, train_name, target, rows, features, best_model, res_js, session_id))

    db.commit()

    db.close()


def get_history(session_id):
    db = sqlite3.connect('database.db')
    db.row_factory = sqlite3.Row

    history = db.cursor().execute('''
    SELECT * FROM history WHERE session_id = ? ORDER BY created_at DESC''' , (session_id,)).fetchall()


    db.close()
    return history



def get_model(model_id,session_id):
    db = sqlite3.connect('database.db')
    db.row_factory = sqlite3.Row


    model = db.cursor().execute('''
    SELECT * FROM history
    WHERE model_id = ? AND session_id = ?''' , (model_id,session_id,)).fetchone()

    db.close()
    return model


def get_last(session_id,data_id):
    db = sqlite3.connect('database.db')
    db.row_factory = sqlite3.Row

    model = db.cursor().execute('''
    SELECT * FROM history WHERE session_id = ? AND data_id = ? ORDER BY created_at DESC LIMIT 1 ''' , (session_id,data_id,)).fetchone()


    db.close()
    return model
