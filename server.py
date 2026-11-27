# server.py — Бэкенд для игры "Корова на дороге"
# Установка: pip install flask

from flask import Flask, request, jsonify
import hashlib, hmac, json, sqlite3, random
from urllib.parse import parse_qsl

app = Flask(__name__)
BOT_TOKEN = "1780248344:7l_OdST5ew_FkX7cX7VBHI-y_KC0zWUMq6D"
DB = "cow_game.db"

# Множители для 10 прыжков (от 1.0 до 10.0)
MULTIPLIERS = [0, 1.2, 1.5, 2.0, 2.8, 3.8, 5.0, 6.5, 8.0, 10.0]

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS players(
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            stars INTEGER DEFAULT 1000
        );
        CREATE TABLE IF NOT EXISTS active_sessions(
            user_id INTEGER PRIMARY KEY,
            bet INTEGER,
            step INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active'
        );
        """)
        conn.commit()
init_db()

def verify_init_data(init_data: str):
    try:
        parsed = dict(parse_qsl(init_data))
        if "hash" not in parsed: return None
        received_hash = parsed.pop("hash")
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        if calculated_hash == received_hash:
            return json.loads(parsed.get("user", "{}"))
    except Exception:
        pass
    return None

@app.route('/api/start', methods=['POST'])
def start_game():
    data = request.json
    user = verify_init_data(data.get("initData"))
    if not user: return jsonify({"ok": False, "error": "Auth error"}), 403
    
    bet = int(data.get("bet", 100))
    user_id = user["id"]
    
    with db() as conn:
        p = conn.execute("SELECT stars FROM players WHERE user_id=?", (user_id,)).fetchone()
        if not p:
            conn.execute("INSERT INTO players(user_id, username, stars) VALUES(?,?,1000)", (user_id, user.get("username")))
            conn.commit()
            p = conn.execute("SELECT stars FROM players WHERE user_id=?", (user_id,)).fetchone()
            
        if p["stars"] < bet:
            return jsonify({"ok": False, "error": "Недостаточно звезд"})
            
        # Списываем ставку
        conn.execute("UPDATE players SET stars = stars - ? WHERE user_id=?", (bet, user_id))
        # Создаем сессию
        conn.execute("INSERT OR REPLACE INTO active_sessions(user_id, bet, step, status) VALUES(?,?,0,'active')", (user_id, bet))
        conn.commit()
        
    return jsonify({"ok": True, "step": 0, "multiplier": 0, "win_amount": 0})

@app.route('/api/jump', methods=['POST'])
def jump():
    data = request.json
    user = verify_init_data(data.get("initData"))
    if not user: return jsonify({"ok": False}), 403
    
    user_id = user["id"]
    with db() as conn:
        sess = conn.execute("SELECT * FROM active_sessions WHERE user_id=? AND status='active'", (user_id,)).fetchone()
        if not sess:
            return jsonify({"ok": False, "error": "Нет активной игры"})
            
        current_step = sess["step"]
        bet = sess["bet"]
        
        if current_step >= 9: # Дошёл до конца
            return jsonify({"ok": False, "error": "Максимум"})

        # Логика шанса: 75% на успех
        success = random.random() < 0.75 
        
        if success:
            new_step = current_step + 1
            conn.execute("UPDATE active_sessions SET step=? WHERE user_id=?", (new_step, user_id))
            conn.commit()
            return jsonify({"ok": True, "alive": True, "step": new_step, "multiplier": MULTIPLIERS[new_step], "win_amount": int(bet * MULTIPLIERS[new_step])})
        else:
            # Проигрыш
            conn.execute("UPDATE active_sessions SET status='dead' WHERE user_id=?", (user_id,))
            conn.commit()
            return jsonify({"ok": True, "alive": False, "step": current_step, "win_amount": 0})

@app.route('/api/cashout', methods=['POST'])
def cashout():
    data = request.json
    user = verify_init_data(data.get("initData"))
    if not user: return jsonify({"ok": False}), 403
    
    user_id = user["id"]
    with db() as conn:
        sess = conn.execute("SELECT * FROM active_sessions WHERE user_id=? AND status='active'", (user_id,)).fetchone()
        if not sess or sess["step"] == 0:
            return jsonify({"ok": False, "error": "Нечего забирать"})
            
        win_amount = int(sess["bet"] * MULTIPLIERS[sess["step"]])
        
        conn.execute("UPDATE players SET stars = stars + ? WHERE user_id=?", (win_amount, user_id))
        conn.execute("UPDATE active_sessions SET status='finished' WHERE user_id=?", (user_id,))
        conn.commit()
        
        p = conn.execute("SELECT stars FROM players WHERE user_id=?", (user_id,)).fetchone()
        return jsonify({"ok": True, "win_amount": win_amount, "balance": p["stars"]})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
