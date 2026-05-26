# Gold Tracker Bot

ระบบซอฟต์แวร์อัตโนมัติสำหรับดึงข้อมูล วิเคราะห์แนวโน้ม แจ้งเตือนผ่านแอปพลิเคชัน LINE และบันทึกข้อมูลราคาทองคำลงใน Google Sheets โดยระบบถูกออกแบบมาให้ทำงานแบบ End-to-End Data Pipeline และขับเคลื่อนด้วยระบบทำงานอัตโนมัติผ่าน GitHub Actions

## คุณสมบัติของระบบ
1. การดึงข้อมูล (Data Extraction): ดึงข้อมูลราคาทองคำโลก (XAU/USD) และอัตราแลกเปลี่ยนเงินบาท (USD/THB) จาก Yahoo Finance API ย้อนหลัง 1 เดือน
2. การประมวลผลข้อมูล (Data Transformation): คำนวณราคาทองคำแท่งไทย (ความบริสุทธิ์ 96.5%) และวิเคราะห์แนวโน้มราคาด้วยเส้นค่าเฉลี่ยเคลื่อนที่พื้นฐาน 20 วัน (SMA 20)
3. การแจ้งเตือน (Notification): ส่งรายงานข้อมูลราคาทองคำ แนวโน้มประจำวัน และราคาสูงสุด-ต่ำสุดระหว่างวัน ไปยังผู้ใช้ผ่าน LINE Messaging API (Push Message)
4. ฐานข้อมูล (Data Storage): บันทึกข้อมูลประวัติราคาและผลการวิเคราะห์ลงใน Google Sheets เพื่อใช้เป็นฐานข้อมูลในการประมวลผลระยะยาว
5. การทำงานอัตโนมัติ (Automation): ทำงานอัตโนมัติทุกวันจันทร์ถึงวันศุกร์ เวลา 08:00 น. ผ่านระบบ GitHub Actions

## โครงสร้างไฟล์ในโครงการ
```text
gold-tracker-bot/
├── .github/
│   └── workflows/
│       └── run_bot.yml       # ไฟล์กำหนดค่าการทำงานอัตโนมัติของ GitHub Actions
├── venv/                     # สภาพแวดล้อมจำลอง (Virtual Environment)
├── .env                      # ไฟล์เก็บรหัสลับและค่าคอนฟิก (ซ่อนผ่าน .gitignore)
├── .gitignore                # ไฟล์ระบุชื่อไฟล์ที่ไม่ต้องการนำขึ้น GitHub
├── google_creds.json         # ไฟล์สิทธิ์การเข้าถึงบริการ Google Cloud (ซ่อนผ่าน .gitignore)
├── main.py                   # ซอร์สโค้ดหลักของระบบ
└── requirements.txt          # รายการไลบรารีที่จำเป็นต้องใช้ในระบบ 
```


## ขั้นตอนการเตรียมข้อมูลและการรับโทเค็น

### 1. การกำหนดค่า LINE Messaging API
1. เข้าสู่ระบบ LINE Developers Console ด้วยบัญชีผู้ใช้ LINE
2. สร้าง Provider และสร้าง Channel ประเภท Messaging API
3. ไปที่แท็บ "Messaging API" เลื่อนลงมาด้านล่างสุดในหัวข้อ "Channel access token" กดปุ่ม "Issue" เพื่อรับรหัสโทเค็นระยะยาว (Channel Access Token)
4. ไปที่แท็บ "Basic settings" เลื่อนลงมาที่หัวข้อ "Your user ID" เพื่อคัดลอกรหัสประจำตัวผู้ใช้สำหรับการรับข้อความแจ้งเตือน

### 2. การกำหนดค่า Google Cloud Console และ Google Sheets
1. เปิดหน้า Google Sheets สร้างชีตใหม่และตั้งชื่อไฟล์ (ตัวอย่าง: Gold_Price_Database)
2. กำหนดหัวตารางในแถวที่ 1 (Row 1) ตั้งแต่คอลัมน์ A ถึง H ดังนี้:
   `Date` | `Time` | `Trend` | `Current Gold` | `High Gold` | `Low Gold` | `USD/THB` | `Thai Gold Price`
3. เข้าสู่ระบบ Google Cloud Console
4. สร้างโครงการใหม่ (Create Project)
5. เปิดใช้งาน API โดยค้นหาและกดปุ่ม "Enable" ให้กับบริการต่อไปนี้:
   - Google Sheets API
   - Google Drive API
6. ไปที่เมนู "IAM & Admin" เลือกหัวข้อ "Service Accounts"
7. คลิก "Create Service Account" ตั้งชื่อและดำเนินขั้นตอนจนเสร็จสิ้น
8. คลิกที่อีเมลของ Service Account ที่สร้างขึ้น ไปที่แท็บ "Keys" กดปุ่ม "Add Key" เลือก "Create new key" แล้วเลือกรูปแบบ "JSON" ระบบจะดาวน์โหลดไฟล์สิทธิ์ลงเครื่องคอมพิวเตอร์
9. เปิดไฟล์ JSON ที่ดาวน์โหลดมา คัดลอกอีเมลในหัวข้อ `client_email`
10. กลับไปที่ Google Sheets ที่สร้างไว้ กดปุ่ม "แชร์" (Share) แล้ววางอีเมลของ Service Account กำหนดสิทธิ์เป็น "ผู้แก้ไข" (Editor) แล้วกดส่ง

---

## ขั้นตอนการติดตั้งและการใช้งานบนเครื่องคอมพิวเตอร์ (Local Setup)

### 1. การจัดเตรียมสภาพแวดล้อม
ทำการติดตั้งไลบรารีตามที่กำหนดไว้ในไฟล์ `requirements.txt` โดยเปิด Terminal และรันคำสั่งดังต่อไปนี้:

```bash
# เปิดใช้งาน Virtual Environment (สำหรับ Windows)
venv\Scripts\activate

# เปิดใช้งาน Virtual Environment (สำหรับ macOS/Linux)
source venv/bin/activate

# ติดตั้งไลบรารีทั้งหมด
pip install -r requirements.txt
```

### 2. การกำหนดค่าไฟล์สภาพแวดล้อม (.env)
สร้างไฟล์ชื่อ `.env` ไว้ที่โฟลเดอร์ราก (Root) ของโปรเจค และกรอกข้อมูลต่อไปนี้:
```text
LINE_CHANNEL_ACCESS_TOKEN=ระบุ_Channel_Access_Token_ของท่าน
LINE_USER_ID=ระบุ_User_ID_ของท่าน
```

### 3. การจัดวางไฟล์สิทธิ์ Google Cloud
นำไฟล์ JSON ที่ดาวน์โหลดมาจาก Google Cloud Console มาวางไว้ที่โฟลเดอร์รากของโปรเจค และเปลี่ยนชื่อไฟล์เป็น `google_creds.json`

### 4. การตรวจสอบตัวแปรในโค้ดหลัก
เปิดไฟล์ `main.py` และตรวจสอบให้แน่ใจว่าตัวแปรต่อไปนี้ตรงกับชื่อไฟล์จริง:
```python
SHEET_NAME = "Gold_Price_Database" 
CREDENTIALS_FILE = "google_creds.json"
```

### 5. การสั่งรันระบบด้วยตนเอง
```bash
python main.py
```

---

## ขั้นตอนการตั้งเวลาทำงานอัตโนมัติ (GitHub Actions Automation)

เนื่องจากระบบไม่อนุญาตให้นำไฟล์ความลับ (`.env` และ `google_creds.json`) ขึ้นสู่สาธารณะ จึงต้องกำหนดค่าระบบความปลอดภัยบน GitHub ดังนี้:

### 1. การกำหนดค่า Repository Secrets บน GitHub
1. ไปที่ Repository ของโครงการบนเว็บไซต์ GitHub
2. คลิกแท็บ "Settings" -> เมนูด้านซ้ายเลือก "Secrets and variables" -> เลือก "Actions"
3. กดปุ่ม "New repository secret" เพื่อสร้างตัวแปรความลับ 3 ตัวดังต่อไปนี้:
   - **ชื่อตัวแปร:** `LINE_CHANNEL_ACCESS_TOKEN` / **ค่าที่ใส่:** ข้อความโทเค็นจาก LINE
   - **ชื่อตัวแปร:** `LINE_USER_ID` / **ค่าที่ใส่:** ข้อความ User ID จาก LINE
   - **ชื่อตัวแปร:** `GCP_CREDENTIALS` / **ค่าที่ใส่:** คัดลอกข้อความทั้งหมดที่อยู่ภายในไฟล์ `google_creds.json` มาวางทั้งหมด

### 2. การตั้งเวลาทำงานอัตโนมัติ
ระบบจะทำงานโดยอัตโนมัติตามโครงสร้างที่กำหนดในไฟล์ `.github/workflows/run_bot.yml` โดยใช้สคริปต์แบบ Cron Job รันทุกวันจันทร์-ศุกร์ เวลา 01:00 น. เวลาสากล (ตรงกับเวลา 08:00 น. ของประเทศไทย) ผู้ใช้งานสามารถเข้าตรวจสอบสถานะการทำงาน หรือกดรันระบบด้วยตนเองได้ที่แท็บ "Actions" บนหน้าเว็บไซต์ GitHub