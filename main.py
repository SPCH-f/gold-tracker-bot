import os
import yfinance as yf
import requests
import gspread
from datetime import datetime
from dotenv import load_dotenv

# ==========================================
# 1. ตั้งค่าพื้นฐาน (Configuration)
# ==========================================
load_dotenv()
LINE_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
LINE_USER_ID = os.getenv("LINE_USER_ID")

# ชื่อไฟล์ Google Sheets ที่เราสร้างไว้ (เปลี่ยนให้ตรงกับของน้องนะครับ)
SHEET_NAME = "Gold_Price_Database" 
# ชื่อไฟล์กุญแจ JSON ที่โหลดมาจาก Google Cloud
CREDENTIALS_FILE = "google_creds.json" 

# ==========================================
# 2. ฟังก์ชันดึงและวิเคราะห์ข้อมูล (Data Extraction & Transformation)
# ==========================================
def get_market_data():
    try:
        # ดึงข้อมูลย้อนหลัง 1 เดือน สำหรับหา SMA 20
        gold = yf.Ticker("GC=F")
        gold_hist = gold.history(period="1mo")
        
        usd_thb = yf.Ticker("USDTHB=X")
        thb_hist = usd_thb.history(period="1d")

        if len(gold_hist) < 2 or thb_hist.empty:
            print("ไม่พบข้อมูลที่เพียงพอจาก Yahoo Finance")
            return None

        # ดึงราคาปัจจุบัน สูงสุด ต่ำสุด และราคาเมื่อวาน
        current_gold = gold_hist['Close'].iloc[-1]
        high_gold = gold_hist['High'].iloc[-1]
        low_gold = gold_hist['Low'].iloc[-1]
        yesterday_gold = gold_hist['Close'].iloc[-2]
        
        # คำนวณ SMA 20 และ % การเปลี่ยนแปลง
        gold_sma20 = gold_hist['Close'].mean() 
        change_pct = ((current_gold - yesterday_gold) / yesterday_gold) * 100

        # วิเคราะห์แนวโน้มระยะกลาง
        if current_gold > yesterday_gold and current_gold > gold_sma20:
            trend = "🟢 ขาขึ้น (Up-trend)"
        elif current_gold < yesterday_gold and current_gold < gold_sma20:
            trend = "🔴 ขาลง (Down-trend)"
        else:
            trend = "🟡 ไซด์เวย์ (Sideway)"

        current_thb = thb_hist['Close'].iloc[-1]
        thai_gold_price = (current_gold * current_thb * 0.473) / 0.965

        # ส่งข้อมูลกลับไปเป็น Dictionary เพื่อความเป็นระเบียบ
        return {
            "current_gold": current_gold,
            "high_gold": high_gold,
            "low_gold": low_gold,
            "change_pct": change_pct,
            "trend": trend,
            "current_thb": current_thb,
            "thai_gold_price": thai_gold_price
        }
    except Exception as e:
        print(f"เกิดข้อผิดพลาดในการดึงข้อมูล: {e}")
        return None

# ==========================================
# 3. ฟังก์ชันส่ง LINE (Notification)
# ==========================================
def send_line_message(message):
    url = "https://api.line.me/v2/bot/message/push"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_TOKEN}"
    }
    data = {
        "to": LINE_USER_ID,
        "messages": [{"type": "text", "text": message}]
    }
    try:
        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 200:
            print("✅ ส่งการแจ้งเตือนเข้า LINE สำเร็จ!")
        else:
            print(f"❌ ส่ง LINE ไม่สำเร็จ Error: {response.text}")
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาดในการส่ง LINE: {e}")

# ==========================================
# 4. ฟังก์ชันบันทึกลง Google Sheets (Database)
# ==========================================
def save_to_google_sheets(data, date_str, time_str):
    try:
        # ยืนยันตัวตนด้วยไฟล์ JSON
        gc = gspread.service_account(filename=CREDENTIALS_FILE)
        sh = gc.open(SHEET_NAME)
        worksheet = sh.get_worksheet(0) # เลือกชีตแผ่นแรก
        
        # จัดเตรียมข้อมูลให้เป็น List (เพื่อให้ตรงกับคอลัมน์ใน Sheets)
        row_to_insert = [
            date_str,                                 # A: Date
            time_str,                                 # B: Time
            data['trend'],                            # C: Trend
            round(data['current_gold'], 2),           # D: Current Gold
            round(data['high_gold'], 2),              # E: High Gold
            round(data['low_gold'], 2),               # F: Low Gold
            round(data['current_thb'], 2),            # G: USD/THB
            round(data['thai_gold_price'], 0)         # H: Thai Gold Price
        ]
        
        # สั่งเพิ่มแถวใหม่ต่อท้ายข้อมูลเดิม (Append)
        worksheet.append_row(row_to_insert)
        print("✅ บันทึกข้อมูลลง Google Sheets สำเร็จ!")
        
    except FileNotFoundError:
        print(f"❌ ไม่พบไฟล์ {CREDENTIALS_FILE} กรุณาตรวจสอบว่าวางไฟล์ไว้ถูกที่")
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาดในการบันทึก Google Sheets: {e}")

# ==========================================
# 5. จุดเริ่มต้นการทำงานหลัก (Main Execution)
# ==========================================
if __name__ == "__main__":
    print("กำลังวิเคราะห์ข้อมูลตลาด...")
    market_data = get_market_data()
    
    if market_data:
        # ดึงวันและเวลาปัจจุบัน
        now = datetime.now()
        today_date = now.strftime("%d/%m/%Y")
        current_time = now.strftime("%H:%M")
        
        sign = "+" if market_data['change_pct'] > 0 else ""
        
        # 5.1 จัดรูปแบบข้อความส่งเข้า LINE
        msg = (
            f"🔔 อัปเดตทองคำ {today_date} เวลา {current_time} น.\n"
            f"📊 แนวโน้ม: {market_data['trend']}\n"
            f"------------------------\n"
            f"📈 ปัจจุบัน: {market_data['current_gold']:,.2f} USD/oz ({sign}{market_data['change_pct']:.2f}%)\n"
            f"🔺 สูงสุด: {market_data['high_gold']:,.2f} USD/oz\n"
            f"🔻 ต่ำสุด: {market_data['low_gold']:,.2f} USD/oz\n"
            f"------------------------\n"
            f"💵 เงินบาท: {market_data['current_thb']:.2f} ฿/USD\n"
            f"💰 ทองไทย: ~{market_data['thai_gold_price']:,.0f} บาท"
        )
        
        print("\n" + msg + "\n")
        
        # 5.2 เรียกใช้งานฟังก์ชันทั้ง 2 ระบบ
        send_line_message(msg)
        save_to_google_sheets(market_data, today_date, current_time)