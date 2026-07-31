import socket
import threading
import json
import base64
import os
import subprocess  # Required to natively hook into Kali system processes
import customtkinter as ctk

ctk.set_appearance_mode("Dark")
PORT = 4 
BUFFER_SIZE = 4096 * 1024 

class KaliServerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MeshChat (Kali Linux Server)")
        self.geometry("450x650")  
        self.local_archive = {}
        self.build_ui()
        
        threading.Thread(target=self.start_server, daemon=True).start()

    def build_ui(self):
        # 1. Main Chat Area
        self.chat_display = ctk.CTkTextbox(self, width=420, height=430, state="disabled")
        self.chat_display.pack(pady=10, padx=10)
        
        # 2. Live Typing Notification Label
        self.typing_label = ctk.CTkLabel(self, text="", font=("Arial", 11, "italic"))
        self.typing_label.pack(anchor="w", padx=20)
        
        # 3. Horizontal container frame layout
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.pack(fill="x", padx=15, pady=5)

        # 4. Entry field aligned inside the frame
        self.entry_field = ctk.CTkEntry(self.input_frame, width=240, placeholder_text="Type a message...")
        self.entry_field.pack(side="left", padx=(0, 5))
        self.entry_field.bind("<KeyRelease>", self.send_typing_status)

        # 5. ATTACHMENT EXTENSION BUTTON (Calls System Browser) 📎
        self.attach_btn = ctk.CTkButton(self.input_frame, text="📎", width=40, command=self.select_and_send_file)
        self.attach_btn.pack(side="left", padx=5)

        # 6. Send Button aligned inside the frame
        self.send_btn = ctk.CTkButton(self.input_frame, text="Send", width=70, command=self.send_text)
        self.send_btn.pack(side="right")

    def start_server(self):
        try:
            server = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
            server.bind(("8c:c6:81:37:d4:2f", PORT))
            server.listen(1)
            self.log("System: Waiting for Windows connection...\n")
            self.sock, _ = server.accept()
            self.log("System: Connected to Windows machine!\n")
            self.listen_loop()
        except Exception as e:
            self.log(f"System Error: {str(e)}\n")

    def listen_loop(self):
        while True:
            try:
                data = self.sock.recv(BUFFER_SIZE)
                if not data: break
                packet = json.loads(data.decode('utf-8'))
                
                if packet["type"] == "typing":
                    self.typing_label.configure(text="Crush is typing..." if packet["status"] == "active" else "")
                elif packet["type"] == "msg":
                    self.local_archive[packet["id"]] = packet["content"]
                    self.log(f"Crush: {packet['content']}\n")
                elif packet["type"] == "delete":
                    # Fully private delete implementation 
                    target_id = packet["target_id"]
                    if target_id in self.local_archive:
                        del self.local_archive[target_id]
                    self.log(f"System: Message was deleted by sender.\n")
                elif packet["type"] == "file":
                    fb = base64.b64decode(packet["payload"])
                    sp = os.path.join(os.getcwd(), packet["name"])
                    with open(sp, "wb") as f: f.write(fb)
                    self.log(f"System: Received file saved to {sp}\n")
            except: break
        self.log("System: Connection lost.\n")

    def send_packet(self, packet):
        try: 
            raw_json = json.dumps(packet).encode('utf-8')
            # Stream large meme data pieces continuously over the crowded 2.4GHz spectrum
            self.sock.sendall(raw_json) 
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

    def select_and_send_file(self):
        """Launches Thunar natively via Zenity to pick a file, then streams it."""
        self.log("System: Opening native file manager...\n")
        try:
            # Zenity triggers the system-native skin browser pointing to Thunar pathways
            cmd = ["zenity", "--file-selection", "--title=Select a Meme or Audio File"]
            file_path = subprocess.check_output(cmd).decode("utf-8").strip()
            
            if file_path and os.path.exists(file_path):
                filename = os.path.basename(file_path)
                self.log(f"System: Encoding and sending {filename}...\n")
                
                with open(file_path, "rb") as f:
                    encoded_string = base64.b64encode(f.read()).decode('utf-8')
                
                packet = {"type": "file", "name": filename, "payload": encoded_string}
                self.send_packet(packet)
                self.log(f"You sent file: {filename}\n")
                
        except subprocess.CalledProcessError:
            self.log("System: File selection canceled.\n")
        except Exception as e:
            self.log(f"System Error: Failed to send file. {str(e)}\n")

    def send_typing_status(self, event):
        self.send_packet({"type": "typing", "status": "active" if self.entry_field.get() else "idle"})

    def log(self, text):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", text)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

if __name__ == "__main__":
    app = KaliServerApp()
    app.mainloop()

