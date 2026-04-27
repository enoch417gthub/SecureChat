import os
import sys
import threading
import time
from crypto import CryptoManager
from network import NetworkManager
from logger import AuditLogger
from gui import SecureChatGUI
from config import Config, get_local_ip

class SecureChatApp:
    """Main application class coordinating all components"""
    
    def __init__(self):
        self.crypto = CryptoManager()
        self.logger = AuditLogger()
        self.network = None
        self.gui = None
        self.key_exchange_complete = False
        self.is_server = True
    
    def start(self):
        """Start the application"""
        # Create logs directory if it doesn't exist
        if not os.path.exists(Config.LOG_DIR):
            os.makedirs(Config.LOG_DIR)
        
        # Start GUI
        self.gui = SecureChatGUI(
            on_send_message=self.send_message,
            on_connect=self.establish_connection,
            on_disconnect=self.disconnect,
            on_config_change=self.config_changed
        )
        
        self.gui.run()
    
    def establish_connection(self, my_ip, my_port, peer_ip, peer_port):
        """Establish secure connection with ECDH key exchange"""
        try:
            self.network = NetworkManager(my_ip, my_port, peer_ip, peer_port)
            
            # Start server first
            if not self.network.start_server():
                return False
            
            # Try both: accept incoming OR connect to peer
            connected = False
            attempts = 0
            
            while attempts < 8 and not connected:  # Try for 8 seconds
                # Check for incoming connection
                if self.network.accept_connection():
                    connected = True
                    self.is_server = True
                    print("Connected as SERVER (peer connected to me)")
                    break
                
                # Try to connect to peer
                if self.network.connect_to_peer():
                    connected = True
                    self.is_server = False
                    print("Connected as CLIENT (I connected to peer)")
                    break
                
                attempts += 1
                time.sleep(1)
            
            if not connected:
                return False
            
            # Perform ECDH key exchange
            return self.perform_key_exchange()
        
        except Exception as e:
            print(f"Connection error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def perform_key_exchange(self):
        """Perform ECDH key exchange with peer"""
        try:
            # Generate our key pair
            self.crypto.generate_ecdh_keypair()
            my_public_key = self.crypto.get_public_key_bytes()
            
            print(f"[DEBUG] My public key size: {len(my_public_key)} bytes")
            print(f"[DEBUG] Sending public key...")
            
            # Send our public key
            if not self.network.send_packet(my_public_key):
                print("[DEBUG] Failed to send public key")
                return False
            
            print("[DEBUG] Waiting for peer's public key...")
            
            # Receive peer's public key
            peer_public_key = self.network.receive_packet()
            if not peer_public_key:
                print("[DEBUG] Failed to receive peer's public key")
                return False
            
            print(f"[DEBUG] Received peer's public key: {len(peer_public_key)} bytes")
            
            # Load peer's public key (no length check for PEM)
            self.crypto.load_peer_public_key(peer_public_key)
            
            # Compute shared secret
            self.crypto.compute_shared_secret()
            print("[DEBUG] Shared secret computed")
            
            # Derive AES and HMAC keys
            self.crypto.derive_keys_from_secret()
            print("[DEBUG] AES and HMAC keys derived")
            
            self.key_exchange_complete = True
            
            # Start receiving messages
            self.network.start_receiving(self.on_message_received)
            
            self.gui.add_system_message(f"✓ ECDH key exchange completed using P-256 curve")
            self.gui.add_system_message(f"✓ HKDF derived AES-256 and HMAC-SHA256 keys")
            self.gui.add_system_message(f"✓ Secure channel established")
            
            return True
        
        except Exception as e:
            print(f"Key exchange error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def send_message(self, plaintext):
        """Send an encrypted message"""
        if not self.key_exchange_complete or not self.network:
            return False
        
        try:
            # Build encrypted packet
            packet, iv, ciphertext, gcm_tag, hmac_value = self.crypto.build_packet(plaintext)
            
            # Send packet
            if self.network.send_packet(packet):
                # Log the sent message
                self.logger.log_send(
                    plaintext=plaintext,
                    aes_key=self.crypto.aes_key,
                    hmac_key=self.crypto.hmac_key,
                    iv=iv,
                    ciphertext=ciphertext,
                    gcm_tag=gcm_tag,
                    hmac_value=hmac_value
                )
                print(f"[DEBUG] Message sent: {len(packet)} bytes")
                return True
            
            return False
        
        except Exception as e:
            print(f"Send error: {e}")
            return False
    
    def on_message_received(self, packet):
        """Handle received message"""
        if not self.key_exchange_complete:
            return
        
        print(f"[DEBUG] Received packet: {len(packet)} bytes")
        
        # Parse and decrypt packet
        plaintext, success, error_msg = self.crypto.parse_packet(packet)
        
        # Extract packet components for logging
        if len(packet) >= 12 + 16 + 32:
            iv = packet[:12]
            ciphertext = packet[12:-48]
            gcm_tag = packet[-48:-32]
            received_hmac = packet[-32:]
            
            # Recompute HMAC for verification
            hmac_data = iv + ciphertext + gcm_tag
            hmac_verified = self.crypto.verify_hmac(hmac_data, received_hmac)
            
            # Log the received message
            self.logger.log_receive(
                plaintext=plaintext if success else None,
                aes_key=self.crypto.aes_key,
                hmac_key=self.crypto.hmac_key,
                iv=iv,
                ciphertext=ciphertext,
                gcm_tag=gcm_tag,
                received_hmac=received_hmac,
                hmac_verified="PASS" if hmac_verified else "FAIL",
                success=success,
                error_msg=error_msg if not success else None
            )
        
        if success:
            # Display the message in GUI
            self.gui.add_received_message(plaintext)
            print(f"[DEBUG] Message decrypted: {plaintext}")
        else:
            # Display error
            self.gui.add_system_message(f"⚠ SECURITY WARNING: {error_msg}")
            print(f"[DEBUG] Security warning: {error_msg}")
    
    def disconnect(self):
        """Disconnect from peer"""
        if self.network:
            self.network.close()
        
        self.key_exchange_complete = False
        self.crypto = CryptoManager()  # Reset crypto state
        print("[DEBUG] Disconnected")
    
    def config_changed(self, profile):
        """Handle configuration changes"""
        self.gui.add_system_message(f"Switched to {profile} network profile")

if __name__ == "__main__":
    # Check for cryptography library
    try:
        import cryptography
        print(f"✓ Cryptography library found")
    except ImportError:
        print("=" * 60)
        print("ERROR: cryptography library not installed!")
        print("Please run: pip install cryptography")
        print("=" * 60)
        input("Press Enter to exit...")
        sys.exit(1)
    
    # Run the application
    print("=" * 60)
    print("SecureChat - Cryptographic Chat Application")
    print("=" * 60)
    print("Starting application...")
    app = SecureChatApp()
    app.start()