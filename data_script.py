import os
import sys
import csv
from datetime import date, time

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
    print("✅ import data_app success！")
except ImportError as e:
    print(f"❌ import data_app fail：{str(e)}")
    sys.exit(1)

from faker import Faker
fake = Faker()

def clear_all_data():
    """(clear Customer、Product、Order all data）"""
    try:
        # （Order depands on Customer/Product，delete Order first）
        Order.objects.all().delete()
        Product.objects.all().delete()
        Customer.objects.all().delete()
        print("✅ clear data success！")
    except Exception as e:
        print(f"❌ clear data fail：{str(e)}")
        sys.exit(1)

def format_customer_phone():
    """(format phone no)"""
    for customer in Customer.objects.all():
        if customer.phone and not customer.phone.startswith("+852"):
            # format phone no, remove start from 0
            customer.phone = f"+852{customer.phone.lstrip('0')}"
            customer.save()
    print("✅ formated phone number！")

def generate_dummy_data():
    """(generate data）"""
    # create 25 customers
    for _ in range(25):
        Customer.objects.create(
            name=fake.name(),
            email=fake.email(),
            phone=fake.phone_number()[:16]  # limited phone no.
        )
    
    # create 30 product
    categories = ["Electronics", "Clothing", "Home", "Books", "Sports"]
    for _ in range(30):
        Product.objects.create(
            name=fake.word().title(),
            price=round(fake.random_int(min=10, max=1000), 2),
            category=fake.random_element(categories),
            stock_quantity=fake.random_int(min=0, max=500)
        )
    
    # create 40 orders
    customers = Customer.objects.all()
    products = Product.objects.all()
    if customers and products:  # avoid empty record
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
    else:
        print("⚠️ customer / product data empty, by pass create order")
    
    print("✅ data imported！")

def export_to_csv(model, filename):
    """export CSV file"""
    try:
        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            # Name
            writer.writerow([field.name for field in model._meta.fields])
            # data
            for obj in model.objects.all():
                writer.writerow([getattr(obj, field.name) for field in model._meta.fields])
        print(f"✅ export {filename} success！")
    except Exception as e:
        print(f"❌ export {filename} fail：{str(e)}")

if __name__ == "__main__":
    # verify data_app INSTALLED_APPS
    from django.conf import settings
    if "data_app" not in settings.INSTALLED_APPS:
        print("❌ fail：data_app not found in  settings.py  INSTALLED_APPS ！")
        sys.exit(1)
    
    
    # clear data -> import data -> format data -> export file
    clear_all_data()       
    generate_dummy_data()  
    format_customer_phone()
    export_to_csv(Customer, "customers.csv")
    export_to_csv(Product, "products.csv")
    export_to_csv(Order, "orders.csv")
    
    print("\n🎉 all complete！")