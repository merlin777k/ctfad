from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from datetime import datetime
import secrets
import threading
import time

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
socketio = SocketIO(app, cors_allowed_origins="*")

# Store connected clients
clients = {}
# Store flags captured
flags_captured = []

class Client:
    def __init__(self, client_id, name, ip):
        self.id = client_id
        self.name = name
        self.ip = ip
        self.status = 'up'
        self.last_heartbeat = datetime.now()
        self.score = 0
        self.flags_taken = 0
        self.flags_lost = 0

def check_client_status():
    """Background thread to check client heartbeats"""
    while True:
        time.sleep(5)
        current_time = datetime.now()
        for client_id, client in clients.items():
            time_diff = (current_time - client.last_heartbeat).seconds
            old_status = client.status
            client.status = 'up' if time_diff < 15 else 'down'
            
            if old_status != client.status:
                socketio.emit('client_update', get_clients_data())
        time.sleep(5)

def get_clients_data():
    """Get formatted client data for dashboard"""
    return [{
        'id': c.id,
        'name': c.name,
        'ip': c.ip,
        'status': c.status,
        'score': c.score,
        'flags_taken': c.flags_taken,
        'flags_lost': c.flags_lost,
        'last_seen': c.last_heartbeat.strftime('%H:%M:%S')
    } for c in clients.values()]

# Routes
@app.route('/')
def admin_dashboard():
    """Admin dashboard page"""
    return render_template('dashboard.html')

@app.route('/client/register', methods=['POST'])
def register_client():
    """Register a new client"""
    data = request.json
    client_id = secrets.token_hex(8)
    
    client = Client(
        client_id=client_id,
        name=data.get('name', 'Unknown'),
        ip=request.remote_addr
    )
    
    clients[client_id] = client
    socketio.emit('client_update', get_clients_data())
    
    return jsonify({
        'success': True,
        'client_id': client_id,
        'message': 'Registered successfully'
    })

@app.route('/client/heartbeat', methods=['POST'])
def heartbeat():
    """Client heartbeat endpoint"""
    data = request.json
    client_id = data.get('client_id')
    
    if client_id in clients:
        clients[client_id].last_heartbeat = datetime.now()
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'Client not found'}), 404

@app.route('/client/capture_flag', methods=['POST'])
def capture_flag():
    """Capture flag from another client"""
    data = request.json
    attacker_id = data.get('attacker_id')
    victim_id = data.get('victim_id')
    flag = data.get('flag')
    
    if attacker_id not in clients or victim_id not in clients:
        return jsonify({'success': False, 'error': 'Invalid client'}), 404
    
    attacker = clients[attacker_id]
    victim = clients[victim_id]
    
    attacker.score += 10
    attacker.flags_taken += 1
    victim.score = max(0, victim.score - 5)
    victim.flags_lost += 1
    
    flags_captured.append({
        'attacker': attacker.name,
        'victim': victim.name,
        'flag': flag,
        'time': datetime.now().strftime('%H:%M:%S')
    })
    
    socketio.emit('client_update', get_clients_data())
    socketio.emit('flag_captured', flags_captured[-1])
    
    return jsonify({'success': True, 'score': attacker.score})

@app.route('/api/clients', methods=['GET'])
def get_clients():
    """Get all clients data"""
    return jsonify(get_clients_data())

@app.route('/api/flags', methods=['GET'])
def get_flags():
    """Get all captured flags"""
    return jsonify(flags_captured)

# WebSocket events
@socketio.on('connect')
def handle_connect():
    emit('client_update', get_clients_data())
    emit('flags_update', flags_captured)

if __name__ == '__main__':
    # Start background thread for checking client status
    monitor_thread = threading.Thread(target=check_client_status, daemon=True)
    monitor_thread.start()
    
    print("=" * 50)
    print("CTF Attack-Defense Server Starting...")
    print("=" * 50)
    print("Admin Dashboard: http://localhost:5001")
    print("=" * 50)
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5001)