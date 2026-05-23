import os
import sqlite3
import qrcode

# 💡 PythonAnywhere ရဲ့ mysite folder ထဲမှာပဲ သေချာပေါက် db ဖိုင် ဆောက်စေရန် လမ်းကြောင်းသတ်မှတ်ခြင်း
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'ticket_system.db')

def init_db():
    # 💡 DB_PATH လမ်းကြောင်းအတိုင်း ဖွင့်ခိုင်းခြင်း
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # phone ကော်လံပါဝင်ပြီး status ကို 'Pending' အဖြစ် Default ထားမည့် Table တည်ဆောက်ခြင်း
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            university TEXT,
            ticket_type TEXT,
            phone TEXT,
            screenshot_path TEXT,
            transaction_id TEXT,
            status TEXT DEFAULT 'Pending',
            qr_code_path TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_pending_ticket(user_data, screenshot_path):
    """ ကျောင်းသား တင်လိုက်သော အချက်အလက်နှင့် ပြေစာကို ဒေတာဘေ့စ်ထဲသို့ အရင်သိမ်းဆည်းခြင်း """
    # 💡 DB_PATH လမ်းကြောင်းအတိုင်း ဖွင့်ခိုင်းခြင်း
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO tickets (name, university, ticket_type, phone, screenshot_path, status)
        VALUES (?, ?, ?, ?, ?, 'Pending')
    """, (user_data['name'], user_data['university'], user_data['ticket_type'], user_data['phone'], screenshot_path))
    
    conn.commit()
    conn.close()
    return {"status": "success", "message": "ငွေလွှဲပြေစာ တင်သွင်းမှု အောင်မြင်ပါသည်။ လူကြီးမင်း၏ ပြေစာအား Admin မှ စစ်ဆေးပြီးပါက QR Code လက်မှတ် ထွက်လာမည် ဖြစ်ပါသည်။"}

def approve_ticket_logic(ticket_id, transaction_id):
    """ Admin မှ စစ်ဆေးပြီး အတည်ပြုခလုတ်နှိပ်ပါက QR Code ထုတ်ပေးမည့် Logic """
    # 💡 DB_PATH လမ်းကြောင်းအတိုင်း ဖွင့်ခိုင်းခြင်း
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # ကျောင်းသား ဒေတာကို ပြန်ရှာခြင်း
    cursor.execute("SELECT name, university, ticket_type, phone FROM tickets WHERE id = ?", (ticket_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        return False
        
    name, university, ticket_type, phone = row
    
    # 💡 QR Code သိမ်းမည့် ဖိုင်တွဲကိုပါ Absolute Path ပုံစံဖြင့် တိကျစွာ ဆောက်ခြင်း
    qr_dir = os.path.join(BASE_DIR, 'static', 'qrcodes')
    os.makedirs(qr_dir, exist_ok=True)
    
    qr_filename = f"qr_{ticket_id}.png"
    full_qr_path = os.path.join(qr_dir, qr_filename)
    db_qr_path = f"static/qrcodes/{qr_filename}"
    
    # QR Code အတွင်းထည့်မည့် စာသားတွဲ
    qr_text = f"ID: {ticket_id}\nName: {name}\nUni: {university}\nTicket: {ticket_type}\nPhone: {phone}\nTXID: {transaction_id}\nStatus: Approved"
    
    # QR Code ပုံထုတ်ခြင်း
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(qr_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(full_qr_path)
    
    # ဒေတာဘေ့စ်တွင် Status ကို Approved ပြောင်းပြီး QR လမ်းကြောင်းနှင့် TX ID ထည့်ခြင်း
    cursor.execute("""
        UPDATE tickets 
        SET status = 'Approved', transaction_id = ?, qr_code_path = ? 
        WHERE id = ?
    """, (transaction_id, db_qr_path, ticket_id))
    
    conn.commit()
    conn.close()
    return True