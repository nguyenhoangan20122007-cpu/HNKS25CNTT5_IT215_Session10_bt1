# API hiện tại chạy được nhưng dữ liệu không được lưu vào MySQL vì sau khi thêm sản phẩm vào session bằng db.add(new_product), chương trình chưa gọi db.commit().
# Ngoài ra, sau khi xử lý xong API cũng chưa đóng session bằng db.close(), dễ gây tốn kết nối database.
# Bảng phân tích lỗi
# STT	Hành vi lỗi trong code hiện tại	Hậu quả đối với Database MySQL	Cách khắc phục bằng SQLAlchemy
# 1	Thiếu lệnh db.commit() sau db.add(new_product)	Dữ liệu chỉ được thêm tạm vào Session, chưa được lưu thật vào bảng products trong MySQL	Gọi db.commit() sau khi db.add(new_product)
# 2	Không đóng Session sau khi xử lý xong	Kết nối database không được giải phóng, có thể làm đầy connection pool	Dùng finally: db.close() để luôn đóng Session
# Test case lỗi hiện tại
# Request:
# POST /products
# Body:
# {
#   "sku": "SP001",
#   "name": "Laptop Dell",
#   "price": 15000000
# }
# API trả về:
# {
#   "message": "Product prepared successfully",
#   "data": {
#     "sku": "SP001",
#     "name": "Laptop Dell"
#   }
# }
# Nhưng khi kiểm tra trong MySQL:
# SELECT * FROM products;
# Kết quả là bảng products vẫn trống.
# Nguyên nhân là do thiếu lệnh:
# db.commit()

from fastapi import FastAPI, status
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

class ProductModel(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)


class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float

Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate):
    db = SessionLocal()
    try:
        new_product = ProductModel(
            sku=product.sku,
            name=product.name,
            price=product.price
        )
        db.add(new_product)
        db.commit()
        db.refresh(new_product)
        return {
            "message": "Tạo sản phẩm thành công",
            "data": {
                "id": new_product.id,
                "sku": new_product.sku,
                "name": new_product.name,
                "price": new_product.price
            }
        }
    finally:
        db.close()