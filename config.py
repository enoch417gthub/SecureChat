import socket

class Config:
    # Default settings
    DEFAULT_PORT = 9999
    
    # Network profiles
    NETWORK_PROFILES = {
        "Home": {
            "ip_range": "192.168.0.x",
            "example_my": "192.168.0.101",
            "example_peer": "192.168.0.102"
        },
        "College": {
            "ip_range": "172.16.14.x",
            "example_my": "172.16.14.50",
            "example_peer": "172.16.14.51"
        }
    }
    
    # Log directory
    LOG_DIR = r"C:\SecureChat\logs"
    
    # Buffer size for socket
    BUFFER_SIZE = 65536

def get_local_ip():
    """Get local machine's IP address"""
    try:
        # Create a socket to determine local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"