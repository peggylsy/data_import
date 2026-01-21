import os
import sys
import csv
from datetime import date, timedelta


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)
os.environ.pop("DJANGO_SETTINGS_MODULE", None)
os.environ["DJANGO_SETTINGS_MODULE"] = "import_data.settings"

try:
    import django
    django.setup()
    print("✅ Django success！")
except Exception as e:
    print(f"❌ Django fail：{str(e)}")
    sys.exit(1)

try:
    from data_app.models import Customer, Product, Order
    print("✅ import model data_app success！")
except ImportError as e:
    print(f"❌ 模型导入失败：{str(e)}")
    sys.exit(1)

from faker import Faker
fake = Faker()

def clear_data():
    Customer.objects.filter(email__exact="").delete()
    Product.objects.filter(price__lt=0).delete()
    print("✅ data clear success！")

def format_data():
    for customer in Customer.objects.all():
        if customer.phone and not customer.phone.startswith("+852"):
            customer.phone = f"+852{customer.phone.lstrip('0')}"
            customer.save()
    print("✅ data format complete！")

def generate_dummy_data():
    for _ in range(25):
        Customer.objects.create(
            name=fake.name(),
            email=fake.email(),
            phone=fake.phone_number() [ :50]
        )
    categories = ["Electronics", "Clothing", "Home", "Books", "Sports"]
    for _ in range(30):
        Product.objects.create(
            name=fake.word().title(),
            price=round(fake.random_int(min=10, max=1000), 2),
            category=fake.random_element(categories),
            stock_quantity=fake.random_int(min=0, max=500)
        )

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
    print("✅ data test complete！")


def export_to_csv(model, filename):
    with open(filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([field.name for field in model._meta.fields])
        for obj in model.objects.all():
            writer.writerow([getattr(obj, field.name) for field in model._meta.fields])
    print(f"✅ export success {filename} complete！")


if __name__ == "__main__":
    
    from django.conf import settings
    if "data_app" not in settings.INSTALLED_APPS:
        print("❌ 错误：data_app未添加到settings.py的INSTALLED_APPS！")
        sys.exit(1)
    
    
    generate_dummy_data()
    clear_data()
    format_data()
    export_to_csv(Customer, "customers.csv")
    export_to_csv(Product, "products.csv")
    export_to_csv(Order, "orders.csv")
    print("\n🎉 all complete！")
