import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
import threading
import time
from tkinter import *
from tkinter import messagebox

cred = credentials.Certificate("./omegle-84523-firebase-adminsdk-fbsvc-11a5d99692.json")
firebase_admin.initialize_app(cred)
db = firestore.client()



name = ""
room_id = ""
chat_running = False

window = Tk()
window.geometry("600x500")
window.title("Omegle Chat")

title = Label(window, font=("Arial", 50), text="Omegle")
title.pack(pady=10)

username_label = Label(window, text="Enter your username:")
username_label.pack()

username_entry = Entry(window, width=40)
username_entry.pack(pady=5)

chat_display = Text(window, height=20, width=70, state='disabled')
chat_display.pack(pady=10)

message_entry = Entry(window, width=50)
message_entry.pack()
message_entry.config(state='disabled')  # Disabled until room is ready

# Get number of rooms
collection_ref = db.collection("Room")
count_query = collection_ref.count()
query_result = count_query.get()
document_count = query_result[0][0].value

roomName = "Room" + str(document_count + 1)




# Send a message
def send_message(event=None):
    running = True
    while running:
      
      global name, room_id
      text = message_entry.get().strip()
      
      if text.lower() == "exit":
        print("...")
        messagebox.showinfo("Info", "The User Has Left the Chat! LEAVE!")
        print("test")

        
        db.collection("Room").document(room_id).delete()
        db.collection("RoomeSpace").document(room_id).delete()
        exit()
        
      if not text:
          return

      message_data = {
          'username': name,
          'text': text,
          'timestamp': datetime.utcnow()
      }
      db.collection("Room").document(room_id).collection("Messages").add(message_data)
      message_entry.delete(0, END)

      


# Listen for messages
def listen_to_messages(room_id):
    messages_ref = db.collection("Room").document(room_id).collection("Messages").order_by("timestamp")

    def on_snapshot(col_snapshot, changes, read_time):
        for change in changes:
            if change.type.name == 'ADDED':
                data = change.document.to_dict()
                timestamp = data['timestamp'].strftime("%H:%M:%S")
                display_text = f"[{timestamp}] {data['username']}: {data['text']}\n"
                chat_display.config(state='normal')
                chat_display.insert(END, display_text)
                chat_display.config(state='disabled')
                chat_display.see(END)

    messages_ref.on_snapshot(on_snapshot)


# Start chat
def start_chat():
    global room_id
    listen_thread = threading.Thread(target=listen_to_messages, args=(room_id,))
    listen_thread.daemon = True
    listen_thread.start()
    message_entry.config(state='normal')
    message_entry.bind("<Return>", send_message)


# Check for an available rooms
def check_empty_room():
    global room_id

    

    docs = db.collection("RoomeSpace").where('Num', '==', 1).stream()
    for doc in docs:
        room_id = doc.id
        db.collection("RoomeSpace").document(room_id).update({'Num': 2})
        start_chat()
        return

    room_id = roomName
    db.collection("RoomeSpace").document(room_id).set({'Num': 1})
    db.collection("Room").document(room_id).set({'createdBy': name})

    chat_display.config(state='normal')
    chat_display.insert(END, "No room found. Waiting for another user to join...\n")
    chat_display.config(state='disabled')

    def wait_for_partner():
        global room_id
        room_doc_ref = db.collection("RoomeSpace").document(room_id)
        
        while True:
            doc = room_doc_ref.get()
            if doc.exists and doc.to_dict().get('Num') == 2:
                chat_display.config(state='normal')
                chat_display.insert(END, "A user has joined. You can start chatting.\n")
                chat_display.config(state='disabled')
                start_chat()
                break
            time.sleep(1)

    wait_thread = threading.Thread(target=wait_for_partner)
    wait_thread.daemon = True
    wait_thread.start()


def submit_username(event=None):
    global name
    name = username_entry.get().strip()
    if not name:
        return
    username_entry.config(state='disabled')
    check_empty_room()



username_entry.bind("<Return>", submit_username)

window.mainloop()
