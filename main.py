from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sqlite3

app = FastAPI()

# ป้องกันปัญหา CORS เพื่อให้หน้าเว็บเรียกใช้ API ได้
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = "database.db"

# ฟังก์ชันสร้างตารางและใส่ข้อมูลตั้งต้น (Company + business type)
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # สร้างตารางประเภทธุรกิจ (type)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS type (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL
    );
    """)
    
    # ใส่ข้อมูลประเภทธุรกิจตั้งต้น (Seed Data)
    cursor.executemany("""
    INSERT OR IGNORE INTO type (id, name) VALUES (?, ?);
    """, [(1, 'ธุรกิจการผลิต'), (2, 'ธุรกิจการค้า'), (3, 'ธุรกิจบริการ')])
    
    # สร้างตารางบริษัท (Company)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Company (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        headcount INTEGER NOT NULL,
        type_id INTEGER NOT NULL,
        FOREIGN KEY (type_id) REFERENCES type(id)
    );
    """)
    
    conn.commit()
    conn.close()

# สั่งให้ระบบเตรียมฐานข้อมูลทันทีที่เปิดเซิร์ฟเวอร์
init_db()

# โครงสร้างสำหรับรับข้อมูลบริษัทจากหน้าเว็บ
class CompanyModel(BaseModel):
    id: str
    name: str
    headcount: int
    type_id: int

# --- RESTful API Endpoints ---

# หน้าแรก: ส่งหน้าเว็บ HTML ไปแสดงผล
@app.get("/")
def read_root():
    return FileResponse("index.html")

# [READ] - ดึงข้อมูลบริษัททั้งหมดมาแสดงในตาราง (ใช้ SQL JOIN เพื่อดึงชื่อประเภทธุรกิจ)
@app.get("/api/companies")
def get_companies():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()  
    cursor.execute("""
        SELECT Company.id, Company.name, Company.headcount, type.name 
        FROM Company 
        JOIN type ON Company.type_id = type.id
    """)
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {"id": r[0], "name": r[1], "headcount": r[2], "type_name": r[3]}
        for r in rows
    ]

# [CREATE] - เพิ่มข้อมูลบริษัทใหม่
@app.post("/api/companies")
def create_company(company: CompanyModel):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Company (id, name, headcount, type_id) VALUES (?, ?, ?, ?)",
            (company.id, company.name, company.headcount, company.type_id)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="รหัสบริษัทนี้มีอยู่แล้วในระบบ")
    finally:
        conn.close()
    return {"message": "เพิ่มข้อมูลสำเร็จ"}

# [UPDATE] - แก้ไขข้อมูลบริษัทเดิม
@app.put("/api/companies/{company_id}")
def update_company(company_id: str, company: CompanyModel):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE Company SET name=?, headcount=?, type_id=? WHERE id=?",
        (company.name, company.headcount, company.type_id, company_id)
    )
    conn.commit()
    conn.close()
    return {"message": "แก้ไขข้อมูลสำเร็จ"}

# [DELETE] - ลบข้อมูลบริษัท
@app.delete("/api/companies/{company_id}")
def delete_company(company_id: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Company WHERE id=?", (company_id,))
    conn.commit()
    conn.close()
    return {"message": "ลบข้อมูลสำเร็จ"}