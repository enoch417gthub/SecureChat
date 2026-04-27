import socket
import threading
import time

class NetworkManager:
    """Handles TCP socket communication"""
    
    def __init__(self, my_ip, my_port, peer_ip, peer_port):
        self.my_ip = my_ip
        self.my_port = my_port
        self.peer_ip = peer_ip
        self.peer_port = peer_port
        self.socket = None
        self.connected = False
        self.receive_callback = None
        self.receive_thread = None
        self.running = False
        self.is_server = False
    
    def start_server(self):
        """Start TCP server to listen for incoming connections"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.my_ip, self.my_port))
            self.server_socket.listen(1)
            self.server_socket.settimeout(1.0)
            return True
        except Exception as e:
            print(f"Server start error: {e}")
            return False
    
    def accept_connection(self):
        """Accept an incoming connection"""
        try:
            client_socket, addr = self.server_socket.accept()
            self.socket = client_socket
            self.connected = True
            return True
        except socket.timeout:
            return False
        except Exception as e:
            print(f"Accept error: {e}")
            return False
    
    def connect_to_peer(self):
        """Connect to peer as client"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(3.0)  # 3 second timeout
            self.socket.connect((self.peer_ip, self.peer_port))
            self.connected = True
            return True
        except Exception as e:
            print(f"Connect error: {e}")
            return False
    
    def send_packet(self, packet):
        """Send a packet over TCP"""
        if not self.connected or not self.socket:
            return False
        
        try:
            # Send length prefix (4 bytes) then packet
            length = len(packet)
            self.socket.sendall(length.to_bytes(4, 'big'))
            self.socket.sendall(packet)
            return True
        except Exception as e:
            print(f"Send error: {e}")
            self.connected = False
            return False
    
    def receive_packet(self):
        """Receive a packet over TCP"""
        if not self.connected or not self.socket:
            return None
        
        try:
            # Receive length prefix
            length_data = self.socket.recv(4)
            if len(length_data) < 4:
                return None
            
            length = int.from_bytes(length_data, 'big')
            
            # Increased buffer size for PEM keys (up to 500 bytes is safe)
            # PEM public keys are typically ~160-200 bytes, but we'll allocate more
            if length > 10000:  # Sanity check - reject ridiculously large packets
                print(f"Packet too large: {length} bytes")
                return None
            
            # Receive packet
            packet = b''
            self.socket.settimeout(5.0)
            while len(packet) < length:
                chunk = self.socket.recv(min(length - len(packet), 4096))
                if not chunk:
                    return None
                packet += chunk
            
            self.socket.settimeout(None)  # Reset timeout
            return packet
        except socket.timeout:
            print("Receive timeout")
            return None
        except Exception as e:
            print(f"Receive error: {e}")
            self.connected = False
            return None
    
    def start_receiving(self, callback):
        """Start background thread to receive messages"""
        self.receive_callback = callback
        self.running = True
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()
    
    def _receive_loop(self):
        """Background receive loop"""
        while self.running and self.connected:
            packet = self.receive_packet()
            if packet:
                if self.receive_callback:
                    self.receive_callback(packet)
            elif self.connected:
                time.sleep(0.05)
    
    def close(self):
        """Close the connection"""
        self.running = False
        self.connected = False
        if hasattr(self, 'socket') and self.socket:
            try:
                self.socket.close()
            except:
                pass
        if hasattr(self, 'server_socket') and self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass