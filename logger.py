import os
import json
from datetime import datetime

class AuditLogger:
    """Handles cryptographic audit logging to .txt files"""
    
    def __init__(self, log_dir=r"C:\SecureChat\logs"):
        self.log_dir = log_dir
        self._ensure_log_directory()
    
    def _ensure_log_directory(self):
        """Create log directory if it doesn't exist"""
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
    
    def _get_timestamp(self):
        """Get current timestamp for filename and logging"""
        return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    
    def _get_readable_timestamp(self):
        """Get human-readable timestamp for log entry"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def log_send(self, plaintext, aes_key, hmac_key, iv, ciphertext, gcm_tag, hmac_value):
        """Log a sent message with all cryptographic details"""
        timestamp = self._get_timestamp()
        filename = os.path.join(self.log_dir, f"send_log_{timestamp}.txt")
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("SECURECHAT - SENDER AUDIT LOG\n")
            f.write("=" * 80 + "\n\n")
            
            f.write(f"Timestamp: {self._get_readable_timestamp()}\n")
            f.write(f"Event Type: SEND\n\n")
            
            f.write("-" * 40 + "\n")
            f.write("MESSAGE DETAILS\n")
            f.write("-" * 40 + "\n")
            f.write(f"Plaintext: {plaintext}\n\n")
            
            f.write("-" * 40 + "\n")
            f.write("CRYPTOGRAPHIC MATERIALS\n")
            f.write("-" * 40 + "\n")
            f.write(f"AES Key (256-bit / 32 bytes): {aes_key.hex()}\n")
            f.write(f"HMAC Key (256-bit / 32 bytes): {hmac_key.hex()}\n")
            f.write(f"IV / Nonce (12 bytes): {iv.hex()}\n")
            f.write(f"Ciphertext: {ciphertext.hex()}\n")
            f.write(f"GCM Authentication Tag (16 bytes): {gcm_tag.hex()}\n")
            f.write(f"HMAC-SHA256 Value (32 bytes): {hmac_value.hex()}\n\n")
            
            f.write("-" * 40 + "\n")
            f.write("VERIFICATION\n")
            f.write("-" * 40 + "\n")
            f.write(f"HMAC Verified: PASS (computed during send)\n")
            
            f.write("\n" + "=" * 80 + "\n")
            f.write("END OF LOG\n")
        
        return filename
    
    def log_receive(self, plaintext, aes_key, hmac_key, iv, ciphertext, gcm_tag, 
                    received_hmac, hmac_verified, success, error_msg=None):
        """Log a received message with all cryptographic details"""
        timestamp = self._get_timestamp()
        filename = os.path.join(self.log_dir, f"recv_log_{timestamp}.txt")
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("SECURECHAT - RECEIVER AUDIT LOG\n")
            f.write("=" * 80 + "\n\n")
            
            f.write(f"Timestamp: {self._get_readable_timestamp()}\n")
            f.write(f"Event Type: RECEIVE\n\n")
            
            f.write("-" * 40 + "\n")
            f.write("CRYPTOGRAPHIC MATERIALS\n")
            f.write("-" * 40 + "\n")
            f.write(f"AES Key (256-bit / 32 bytes): {aes_key.hex()}\n")
            f.write(f"HMAC Key (256-bit / 32 bytes): {hmac_key.hex()}\n")
            f.write(f"IV / Nonce (12 bytes): {iv.hex()}\n")
            f.write(f"Ciphertext: {ciphertext.hex()}\n")
            f.write(f"GCM Authentication Tag (16 bytes): {gcm_tag.hex()}\n")
            f.write(f"Received HMAC Value (32 bytes): {received_hmac.hex()}\n\n")
            
            f.write("-" * 40 + "\n")
            f.write("VERIFICATION\n")
            f.write("-" * 40 + "\n")
            f.write(f"HMAC Verified: {hmac_verified}\n")
            
            if success:
                f.write(f"Decrypted Text: {plaintext}\n")
            else:
                f.write(f"Error: {error_msg}\n")
            
            f.write("\n" + "=" * 80 + "\n")
            f.write("END OF LOG\n")
        
        return filename