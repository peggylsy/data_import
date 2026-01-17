#!/usr/bin/env python3
# /home/peggy/import_data/data_script.py
# ========== 第1步：仅导入系统库（无任何Django相关代码） ==========
import os
import sys
import csv
from datetime import date, timedelta

# ========== 第2步：强制配置Django环境（核心，必须在模型导入前） ==========
# 1. 设定项目根目录（脚本所在目录 = 项目根目录）
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
# 把项目根目录加入Python搜索路径（让Python能找到import_data配置文件夹）
sys.path.insert(0, PROJECT_ROOT)
# 2. 强制设置DJANGO_SETTINGS_MODULE环境变量（清空旧值，避免干扰）
os.environ.pop("DJANGO_SETTINGS_MODULE", None)
os.environ["DJANGO_SETTINGS_MODULE"] = "import_data.settings"
# 3. 初始化Django（这一步完成后，Django才加载所有配置）
try:
    import django
    django.setup()
    print("✅ Django 环境初始化成功！")
except Exception as e:
    print(f"❌ Django 初始化失败：{str(e)}")
    sys.exit(1)

# ========== 第3步：现在才能导入Django模型（这是关键！） ==========
try:
    from data_app.models import Customer, Product, Order
    print("✅ 成功导入data_app模型！")
except ImportError as e:
    print(f"❌ 模型导入失败：{str(e)}")
    sys.exit(1)

# ========== 第4步：导入第三方库 + 编写业务逻辑 ==========
from faker import Faker
fake = Faker()

# 数据清洗函数
def clean_data():
    Customer.objects.filter(email__exact="").delete()
    Product.objects.filter(price__lt=0).delete()
    print("✅ 数据清洗完成！")

# 数据格式化函数
def format_data():
    for customer in Customer.objects.all():
        if customer.phone and not customer.phone.startswith("+852"):
            customer.phone = f"+852{customer.phone.lstrip('0')}"
            customer.save()
    print("✅ 数据格式化完成！")

# 生成测试数据
def generate_dummy_data():
    # 生成25个Customer
    for _ in range(25):
        Customer.objects.create(
            name=fake.name(),
            email=fake.email(),
            phone=fake.phone_number() [ :50]
        )
    # 生成30个Product
    categories = ["Electronics", "Clothing", "Home", "Books", "Sports"]
    for _ in range(30):
        Product.objects.create(
            name=fake.word().title(),
            price=round(fake.random_int(min=10, max=1000), 2),
            category=fake.random_element(categories),
            stock_quantity=fake.random_int(min=0, max=500)
        )
    # 生成40个Order
    customers = Customer.objects.all()
    products = Product.objects.all()
    for _ in range(40):
        customer = fake.random_element(customers)
        product = fake.random_element(products)
        quantity = fake.random_int(min=1, max=10)
        Order.objects.create(
            customer=customer,
            product=product,
            quantity=quantity,
            total_amount=product.price * quantity
        )
    print("✅ 测试数据生成完成！")

# 导出CSV
def export_to_csv(model, filename):
    with open(filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([field.name for field in model._meta.fields])
        for obj in model.objects.all():
            writer.writerow([getattr(obj, field.name) for field in model._meta.fields])
    print(f"✅ 数据导出到 {filename} 完成！")

# ========== 第5步：执行主逻辑 ==========
if __name__ == "__main__":
    # 先验证INSTALLED_APPS是否包含data_app
    from django.conf import settings
    if "data_app" not in settings.INSTALLED_APPS:
        print("❌ 错误：data_app未添加到settings.py的INSTALLED_APPS！")
        sys.exit(1)
    
    # 执行数据操作
    generate_dummy_data()
    clean_data()
    format_data()
    export_to_csv(Customer, "customers.csv")
    export_to_csv(Product, "products.csv")
    export_to_csv(Order, "orders.csv")
    print("\n🎉 所有操作完成！")
