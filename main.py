"""
PHẦN 1: PHÂN TÍCH & ĐỀ XUẤT ĐA GIẢI PHÁP
1. Phân tích Input / Output:
   - Input: student_id (int) truyền qua Path Parameter (URL).
   - Output Thành công (200 OK): Trả về JSON thông báo kèm dữ liệu học viên đã xóa.
   - Output Thất bại (404 Not Found): Trả về JSON thông báo "Học viên không tồn tại trong hệ thống".

2. Đề xuất 2 giải pháp:
   - Giải pháp 1 (ORM-based - Khuyến nghị): Truy vấn tìm object học viên từ DB trước. 
     Nếu có thì truyền object đó vào db.delete() rồi db.commit().
   - Giải pháp 2 (Query-based): Chạy trực tiếp lệnh xóa dựa trên điều kiện ID 
     (ví dụ: db.query(Student).filter(...).delete()).

PHẦN 2: SO SÁNH & LỰA CHỌN
| Tiêu chí | Giải pháp 1 (ORM-based) | Giải pháp 2 (Query-based) |
| :--- | :--- | :--- |
| Độ dễ hiểu | Cao, tường minh từng bước. | Trung bình, thiên về cú pháp truy vấn. |
| Số lượng code | Vừa đủ (Tìm -> Kiểm tra -> Xóa). | Ít hơn 1-2 dòng. |
| Khả năng kiểm soát lỗi | Rất tốt, chủ động bắt lỗi 404 sớm. | Thấp hơn, cần dựa vào số row ảnh hưởng. |
| Kiểm tra tồn tại? | Có, kiểm tra trực tiếp object. | Không tường minh (chỉ biết sau khi chạy xóa). |
| Phù hợp SQLAlchemy | Rất phù hợp với tư duy ORM. | Phù hợp khi cần xóa hàng loạt (Bulk). |
| Tách logic vào Service| Dễ dàng, sạch sẽ. | Được, nhưng khó kiểm soát dữ liệu trả về. |

* CHỐT LỰA CHỌN: GIẢI PHÁP 1. 
Lý do: Giúp kiểm soát chặt chẽ "Bẫy 1" và "Bẫy 2", lấy được chính xác thông tin học viên 
trước khi xóa để trả về cho Client theo đúng yêu cầu Output, chuẩn tư duy làm việc với ORM.
"""

from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "sqlite:///./test_students.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class StudentModel(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)

Base.metadata.create_all(bind=engine)

class StudentResponseData(BaseModel):
    id: int
    full_name: str
    email: str

    class Config:
        from_attributes = True

class DeleteSuccessResponse(BaseModel):
    message: str
    data: StudentResponseData

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def delete_student_service(db: Session, student_id: int):
    student = db.query(StudentModel).filter(StudentModel.id == student_id).first()
    
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Học viên không tồn tại trong hệ thống"
        )
        
    student_data = StudentResponseData.from_orm(student)
    
    db.delete(student)
    
    db.commit()
    
    return student_data

app = FastAPI(title="Student Management API")

@app.delete(
    "/students/{student_id}", 
    response_model=DeleteSuccessResponse,
    status_code=status.HTTP_200_OK
)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    deleted_student = delete_student_service(db, student_id=student_id)
    
    return {
        "message": "Xóa học viên thành công",
        "data": deleted_student
    }

@app.on_event("startup")
def seed_data():
    db = SessionLocal()
    if db.query(StudentModel).count() == 0:
        db.add(StudentModel(id=1, full_name="Nguyen Van A", email="vana@gmail.com"))
        db.add(StudentModel(id=2, full_name="Tran Thi B", email="thib@gmail.com"))
        db.commit()
    db.close()