import os
import hashlib
import hmac
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend

class CryptoManager:
    """Manages all cryptographic operations for SecureChat"""
    
    def __init__(self):
        self.private_key = None
        self.public_key = None
        self.peer_public_key = None
        self.shared_secret = None
        self.aes_key = None
        self.hmac_key = None
        self.session_established = False
    
    def generate_ecdh_keypair(self):
        """Generate ECDH key pair using P-256 curve"""
        self.private_key = ec.generate_private_key(
            ec.SECP256R1(),  # P-256 curve
            default_backend()
        )
        self.public_key = self.private_key.public_key()
        return self.public_key
    
    def get_public_key_bytes(self):
        """Get uncompressed public key bytes (65 bytes: 0x04 + x + y)"""
        # Use the correct serialization method for public key
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint
        )
    
    def load_peer_public_key(self, peer_public_key_bytes):
        """Load peer's public key from bytes"""
        try:
            # Try X962 format first
            self.peer_public_key = ec.EllipticCurvePublicKey.from_encoded_point(
                ec.SECP256R1(),
                peer_public_key_bytes
            )
        except:
            # Fallback to PEM format
            self.peer_public_key = serialization.load_der_public_key(
                peer_public_key_bytes,
                backend=default_backend()
            )
    
    def compute_shared_secret(self):
        """Compute shared secret using ECDH"""
        if not self.private_key or not self.peer_public_key:
            raise Exception("Keys not initialized for ECDH")
        
        # Compute shared secret (returns bytes)
        self.shared_secret = self.private_key.exchange(
            ec.ECDH(),
            self.peer_public_key
        )
        return self.shared_secret
    
    def derive_keys_from_secret(self, shared_secret=None):
        """Derive AES and HMAC keys using HKDF"""
        secret = shared_secret or self.shared_secret
        if not secret:
            raise Exception("No shared secret available")
        
        # HKDF to derive two 32-byte keys
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=64,  # 32 bytes for AES + 32 bytes for HMAC
            salt=None,
            info=b"securechat-key-derivation",
            backend=default_backend()
        )
        
        derived_keys = hkdf.derive(secret)
        self.aes_key = derived_keys[:32]   # First 32 bytes: AES-256 key
        self.hmac_key = derived_keys[32:]  # Last 32 bytes: HMAC key
        
        self.session_established = True
        return self.aes_key, self.hmac_key
    
    def encrypt_message(self, plaintext):
        """Encrypt message using AES-256-GCM"""
        if not self.aes_key:
            raise Exception("No session key established")
        
        # Generate random 12-byte IV (never reused)
        iv = os.urandom(12)
        
        # Convert plaintext to bytes if string
        if isinstance(plaintext, str):
            plaintext = plaintext.encode('utf-8')
        
        # Create AES-GCM cipher
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.GCM(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Encrypt
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        gcm_tag = encryptor.tag  # 16-byte authentication tag
        
        return iv, ciphertext, gcm_tag
    
    def decrypt_message(self, iv, ciphertext, gcm_tag):
        """Decrypt message using AES-256-GCM"""
        if not self.aes_key:
            raise Exception("No session key established")
        
        # Create AES-GCM cipher
        cipher = Cipher(
            algorithms.AES(self.aes_key),
            modes.GCM(iv, gcm_tag),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        # Decrypt
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Decode from UTF-8
        if isinstance(plaintext, bytes):
            plaintext = plaintext.decode('utf-8')
        
        return plaintext
    
    def compute_hmac(self, data):
        """Compute HMAC-SHA256 for the given data"""
        if not self.hmac_key:
            raise Exception("No HMAC key established")
        
        h = hmac.new(self.hmac_key, data, hashlib.sha256)
        return h.digest()
    
    def verify_hmac(self, data, received_hmac):
        """Verify HMAC-SHA256"""
        expected_hmac = self.compute_hmac(data)
        return hmac.compare_digest(expected_hmac, received_hmac)
    
    def build_packet(self, plaintext):
        """
        Build packet: [IV (12)] + [Ciphertext] + [GCM Tag (16)] + [HMAC (32)]
        """
        iv, ciphertext, gcm_tag = self.encrypt_message(plaintext)
        
        # Build data for HMAC: IV + Ciphertext + GCM Tag
        hmac_data = iv + ciphertext + gcm_tag
        hmac_value = self.compute_hmac(hmac_data)
        
        # Assemble packet
        packet = iv + ciphertext + gcm_tag + hmac_value
        
        return packet, iv, ciphertext, gcm_tag, hmac_value
    
    def parse_packet(self, packet):
        """
        Parse packet and verify HMAC, then decrypt
        Returns: (plaintext, success, error_message)
        """
        if len(packet) < 12 + 16 + 32:  # Minimum size check
            return None, False, "Packet too short"
        
        # Extract components
        iv = packet[:12]
        # Ciphertext length = total - 12(IV) - 16(tag) - 32(HMAC)
        ciphertext = packet[12:-48]
        gcm_tag = packet[-48:-32]
        received_hmac = packet[-32:]
        
        # Verify HMAC
        hmac_data = iv + ciphertext + gcm_tag
        if not self.verify_hmac(hmac_data, received_hmac):
            return None, False, "HMAC verification failed - message may be tampered"
        
        # Decrypt
        try:
            plaintext = self.decrypt_message(iv, ciphertext, gcm_tag)
            return plaintext, True, "Success"
        except Exception as e:
            return None, False, f"Decryption failed: {str(e)}"