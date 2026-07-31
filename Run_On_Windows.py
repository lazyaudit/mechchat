import socket
import threading
import json
import base64
import os
import customtkinter as ctk

ctk.set_appearance_mode("Light") # Clean layout for you
PORT = 4 
BUFFER_SIZE = 4096 * 1024 

KALI_MAC_ADDRESS = "8C:C6:81:37:D4:2F" 

class WindowsClientApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MeshChat (Windows Client)")
        self.geometry("450x600")
        self.local_archive = {}
        self.build_ui()
        
        # Start client connection thread
        threading.Thread(target=self.connect_to_kali, daemon=True).start()

    def build_ui(self):
        self.chat_display = ctk.CTkTextbox(self, width=420, height=450, state="disabled")
        self.chat_display.pack(pady=10, padx=10)
        self.typing_label = ctk.CTkLabel(self, text="", font=("Arial", 11, "italic"))
        self.typing_label.pack(anchor="w", padx=20)
        self.entry_field = ctk.CTkEntry(self, width=320, placeholder_text="Type a message...")
        self.entry_field.pack(side="left", padx=(15, 5), pady=10)
        self.entry_field.bind("<KeyRelease>", self.send_typing_status)
        self.send_btn = ctk.CTkButton(self, text="Send", width=80, command=self.send_text)
        self.send_btn.pack(side="right", padx=(5, 15), pady=10)

    def connect_to_kali(self):
        try:
            self.log("System: Locating Kali Bluetooth device...\n")
            # Windows alternative socket addressing for classic RFCOMM Bluetooth
            self.sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
            self.sock.connect((KALI_MAC_ADDRESS, PORT))
            self.log("System: Connected to Kali Linux successfully!\n")
            self.listen_loop()
        except Exception as e:
            self.log(f"System Error: Could not connect. Ensure Bluetooth is turned on.\n")

    def listen_loop(self):
        while True:
            try:
                data = self.sock.recv(BUFFER_SIZE)
                if not data: break
                packet = json.loads(data.decode('utf-8'))
                
                if packet["type"] == "typing":
                    self.typing_label.configure(text="Linux User is typing..." if packet["status"] == "active" else "")
                elif packet["type"] == "msg":
                    self.local_archive[packet["id"]] = packet["content"]
                    self.log(f"Linux User: {packet['content']}\n")
                elif packet["type"] == "delete":
                    self.log(f"System: Message backup triggered. Deleted item saved to local logs.\n")
                elif packet["type"] == "file":
                    fb = base64.b64decode(packet["payload"])
                    sp = os.path.join(os.getcwd(), "Received_Memes", packet["name"])
                    with open(sp, "wb") as f: f.write(fb)
                    self.log(f"System: Received meme saved to Received_Memes folder!\n")
            except: break
        self.log("System: Disconnected.\n")

    def send_packet(self, packet):
        try: self.sock.send(json.dumps(packet).encode('utf-8'))
        except: pass

    def send_text(self):
        txt = self.entry_field.get()
        if txt:
            import time
            packet = {"type": "msg", "id": str(int(time.time())), "content": txt}
            self.send_packet(packet)
            self.log(f"You: {txt}\n")
            self.entry_field.delete(0, 'end')
            self.send_packet({"type": "typing", "status": "idle"})

    def send_typing_status(self, event):
        self.send_packet({"type": "typing", "status": "active" if self.entry_field.get() else "idle"})

    def log(self, text):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", text)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

if __name__ == "__main__":
    app = WindowsClientApp()
    app.mainloop()
