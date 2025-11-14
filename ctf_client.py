import requests
import time
import secrets
import sys

class CTFClient:
    def __init__(self, server_url, team_name):
        self.server_url = server_url
        self.team_name = team_name
        self.client_id = None
        self.flag = secrets.token_hex(16)
        
    def register(self):
        """Register with the CTF server"""
        try:
            response = requests.post(
                f"{self.server_url}/client/register",
                json={"name": self.team_name}
            )
            data = response.json()
            
            if data.get('success'):
                self.client_id = data['client_id']
                print(f"✓ Registered successfully!")
                print(f"  Client ID: {self.client_id}")
                print(f"  Your flag: {self.flag}")
                return True
            else:
                print(f"✗ Registration failed: {data.get('error')}")
                return False
        except Exception as e:
            print(f"✗ Connection error: {e}")
            return False
    
    def send_heartbeat(self):
        """Send heartbeat to server"""
        try:
            response = requests.post(
                f"{self.server_url}/client/heartbeat",
                json={"client_id": self.client_id}
            )
            return response.json().get('success', False)
        except:
            return False
    
    def capture_flag(self, victim_id, victim_flag):
        """Capture flag from another client"""
        try:
            response = requests.post(
                f"{self.server_url}/client/capture_flag",
                json={
                    "attacker_id": self.client_id,
                    "victim_id": victim_id,
                    "flag": victim_flag
                }
            )
            data = response.json()
            
            if data.get('success'):
                print(f"🚩 Flag captured! New score: {data['score']}")
                return True
            else:
                print(f"✗ Failed to capture flag: {data.get('error')}")
                return False
        except Exception as e:
            print(f"✗ Error capturing flag: {e}")
            return False
    
    def run(self):
        """Main client loop"""
        if not self.register():
            return
        
        print("\n" + "="*50)
        print("CTF Client Running")
        print("="*50)
        print("Commands:")
        print("  attack <client_id> <flag> - Capture a flag")
        print("  status                    - Check connection")
        print("  quit                      - Exit client")
        print("="*50 + "\n")
        
        # Start heartbeat in background
        import threading
        def heartbeat_loop():
            while True:
                self.send_heartbeat()
                time.sleep(10)
        
        heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        heartbeat_thread.start()
        
        # Command loop
        while True:
            try:
                cmd = input(f"[{self.team_name}]> ").strip().split()
                
                if not cmd:
                    continue
                
                if cmd[0] == "quit":
                    print("Disconnecting...")
                    break
                
                elif cmd[0] == "status":
                    if self.send_heartbeat():
                        print("✓ Connected to server")
                    else:
                        print("✗ Connection lost")
                
                elif cmd[0] == "attack":
                    if len(cmd) < 3:
                        print("Usage: attack <client_id> <flag>")
                    else:
                        victim_id = cmd[1]
                        victim_flag = cmd[2]
                        self.capture_flag(victim_id, victim_flag)
                
                else:
                    print(f"Unknown command: {cmd[0]}")
                    
            except KeyboardInterrupt:
                print("\nDisconnecting...")
                break
            except Exception as e:
                print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ctf_client.py <team_name> [server_url]")
        print("Example: python ctf_client.py TeamRocket http://localhost:5001")
        sys.exit(1)
    
    team_name = sys.argv[1]
    server_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:5001"
    
    client = CTFClient(server_url, team_name)
    client.run()