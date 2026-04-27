import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
import threading

class SecureChatGUI:
    """Tkinter GUI for SecureChat"""
    
    def __init__(self, on_send_message, on_connect, on_disconnect, on_config_change):
        self.on_send_message = on_send_message
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self.on_config_change = on_config_change
        
        self.root = tk.Tk()
        self.root.title("SecureChat - Cryptographic Chat Application")
        self.root.geometry("800x600")
        
        self.connected = False
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the user interface"""
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
        help_menu.add_command(label="Cryptographic Info", command=self._show_crypto_info)
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Configuration frame
        config_frame = ttk.LabelFrame(main_frame, text="Network Configuration", padding="10")
        config_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # Profile selection
        ttk.Label(config_frame, text="Profile:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.profile_var = tk.StringVar(value="Home")
        profile_combo = ttk.Combobox(config_frame, textvariable=self.profile_var, 
                                      values=["Home", "College"], state="readonly")
        profile_combo.grid(row=0, column=1, sticky=tk.W)
        profile_combo.bind("<<ComboboxSelected>>", lambda e: self._on_profile_change())
        
        # My IP
        ttk.Label(config_frame, text="My IP Address:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.my_ip_var = tk.StringVar(value="192.168.0.101")
        my_ip_entry = ttk.Entry(config_frame, textvariable=self.my_ip_var, width=20)
        my_ip_entry.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # My Port
        ttk.Label(config_frame, text="My Port:").grid(row=1, column=2, sticky=tk.W, padx=(20, 10), pady=5)
        self.my_port_var = tk.StringVar(value="9999")
        my_port_entry = ttk.Entry(config_frame, textvariable=self.my_port_var, width=10)
        my_port_entry.grid(row=1, column=3, sticky=tk.W, pady=5)
        
        # Peer IP
        ttk.Label(config_frame, text="Peer IP Address:").grid(row=2, column=0, sticky=tk.W, padx=(0, 10), pady=5)
        self.peer_ip_var = tk.StringVar(value="192.168.0.102")
        peer_ip_entry = ttk.Entry(config_frame, textvariable=self.peer_ip_var, width=20)
        peer_ip_entry.grid(row=2, column=1, sticky=tk.W, pady=5)
        
        # Peer Port
        ttk.Label(config_frame, text="Peer Port:").grid(row=2, column=2, sticky=tk.W, padx=(20, 10), pady=5)
        self.peer_port_var = tk.StringVar(value="9999")
        peer_port_entry = ttk.Entry(config_frame, textvariable=self.peer_port_var, width=10)
        peer_port_entry.grid(row=2, column=3, sticky=tk.W, pady=5)
        
        # Connect/Disconnect buttons
        button_frame = ttk.Frame(config_frame)
        button_frame.grid(row=3, column=0, columnspan=4, pady=10)
        
        self.connect_btn = ttk.Button(button_frame, text="Connect", command=self._on_connect_click)
        self.connect_btn.pack(side=tk.LEFT, padx=5)
        
        self.disconnect_btn = ttk.Button(button_frame, text="Disconnect", command=self._on_disconnect_click, state=tk.DISABLED)
        self.disconnect_btn.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_label = ttk.Label(config_frame, text="Status: Not Connected", foreground="red")
        self.status_label.grid(row=4, column=0, columnspan=4, pady=5)
        
        # Chat display area
        chat_frame = ttk.LabelFrame(main_frame, text="Chat Messages", padding="10")
        chat_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        chat_frame.columnconfigure(0, weight=1)
        chat_frame.rowconfigure(0, weight=1)
        
        self.chat_display = scrolledtext.ScrolledText(chat_frame, wrap=tk.WORD, height=15)
        self.chat_display.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.chat_display.config(state=tk.DISABLED)
        
        # Message input area
        input_frame = ttk.Frame(main_frame)
        input_frame.grid(row=2, column=0, sticky=(tk.W, tk.E))
        input_frame.columnconfigure(0, weight=1)
        
        self.message_var = tk.StringVar()
        message_entry = ttk.Entry(input_frame, textvariable=self.message_var)
        message_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        message_entry.bind("<Return>", lambda e: self._on_send())
        
        self.send_btn = ttk.Button(input_frame, text="Send", command=self._on_send, state=tk.DISABLED)
        self.send_btn.grid(row=0, column=1)
        
        # Clear button
        clear_btn = ttk.Button(input_frame, text="Clear Chat", command=self._clear_chat)
        clear_btn.grid(row=0, column=2, padx=(10, 0))
    
    def _on_profile_change(self):
        """Handle profile change"""
        profile = self.profile_var.get()
        if profile == "Home":
            self.my_ip_var.set("192.168.0.101")
            self.peer_ip_var.set("192.168.0.102")
        else:  # College
            self.my_ip_var.set("172.16.14.50")
            self.peer_ip_var.set("172.16.14.51")
        
        if self.on_config_change:
            self.on_config_change(profile)
    
    def _on_connect_click(self):
        """Handle connect button click"""
        try:
            my_ip = self.my_ip_var.get()
            my_port = int(self.my_port_var.get())
            peer_ip = self.peer_ip_var.get()
            peer_port = int(self.peer_port_var.get())
            
            self.connect_btn.config(state=tk.DISABLED)
            self.status_label.config(text="Status: Connecting...", foreground="orange")
            
            # Start connection in background thread
            threading.Thread(target=self._do_connect, 
                           args=(my_ip, my_port, peer_ip, peer_port),
                           daemon=True).start()
        except ValueError:
            messagebox.showerror("Error", "Invalid port number")
            self.connect_btn.config(state=tk.NORMAL)
            self.status_label.config(text="Status: Not Connected", foreground="red")
    
    def _do_connect(self, my_ip, my_port, peer_ip, peer_port):
        """Perform connection in background"""
        success = self.on_connect(my_ip, my_port, peer_ip, peer_port)
        
        def update_ui():
            if success:
                self.connected = True
                self.status_label.config(text="Status: Connected - Secure Channel Established", foreground="green")
                self.disconnect_btn.config(state=tk.NORMAL)
                self.send_btn.config(state=tk.NORMAL)
                self.add_system_message("✓ Connected securely. ECDH key exchange completed.")
                self.add_system_message("✓ AES-256-GCM and HMAC-SHA256 ready.")
            else:
                self.status_label.config(text="Status: Connection Failed", foreground="red")
                self.connect_btn.config(state=tk.NORMAL)
                messagebox.showerror("Connection Error", "Failed to establish secure connection")
        
        self.root.after(0, update_ui)
    
    def _on_disconnect_click(self):
        """Handle disconnect button click"""
        self.on_disconnect()
        self.connected = False
        self.status_label.config(text="Status: Not Connected", foreground="red")
        self.connect_btn.config(state=tk.NORMAL)
        self.disconnect_btn.config(state=tk.DISABLED)
        self.send_btn.config(state=tk.DISABLED)
        self.add_system_message("Disconnected from peer.")
    
    def _on_send(self):
        """Handle send button click"""
        message = self.message_var.get().strip()
        if not message:
            return
        
        if not self.connected:
            messagebox.showwarning("Not Connected", "Please connect to a peer first")
            return
        
        self.message_var.set("")
        success = self.on_send_message(message)
        
        if success:
            self.add_message("Me", message)
        else:
            messagebox.showerror("Send Error", "Failed to send message")
            self.add_system_message("✗ Failed to send message")
    
    def add_message(self, sender, message):
        """Add a message to the chat display"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"\n[{sender}]: {message}\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def add_received_message(self, message):
        """Add a received message to the chat display"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"\n[Peer]: {message}\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def add_system_message(self, message):
        """Add a system message to the chat display"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, f"\n[* SYSTEM *]: {message}\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def _clear_chat(self):
        """Clear the chat display"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def _show_about(self):
        """Show about dialog"""
        about_text = """SecureChat - Cryptographic Chat Application
        
Version: 1.0
Purpose: Educational demonstration of cryptographic protocols

Cryptographic Features:
• ECDH (P-256) for key exchange
• AES-256-GCM for encryption
• HMAC-SHA256 for authentication
• HKDF for key derivation

All cryptographic operations are logged to:
C:\\SecureChat\\logs\\

For educational use only."""
        messagebox.showinfo("About SecureChat", about_text)
    
    def _show_crypto_info(self):
        """Show cryptographic information"""
        info_text = """Cryptographic Algorithms in Use

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Key Exchange (ECDH)
• Curve: P-256 (secp256r1)
• Key Size: 256-bit private, 65-byte public
• Output: 32-byte shared secret

Key Derivation (HKDF)
• Hash: SHA-256
• Output: 64 bytes (32 for AES, 32 for HMAC)

Encryption (AES-256-GCM)
• Key: 256-bit
• IV: 12-byte random per message
• Auth Tag: 16-byte

Authentication (HMAC-SHA256)
• Key: 256-bit
• Output: 32-byte MAC

All logs saved to: C:\\SecureChat\\logs\\"""
        messagebox.showinfo("Cryptographic Information", info_text)
    
    def run(self):
        """Run the GUI main loop"""
        self.root.mainloop()