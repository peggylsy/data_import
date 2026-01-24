import os
import sys
import csv
import re
from datetime import date, time
from django.db.models import Q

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

# Updated CSV file paths
CSV_PATHS = {
    "customer": "customer_raw.csv",
    "product": "product_raw.csv"
}

# Updated Field Mapping for new CSV headers
FIELD_MAPPING = {
    "customer": {
        "Customer Name": "name",
        "Email": "email", 
        "Phone": "phone"
    },
    "product": {
        "Product Name": "name",
        "Price": "price",
        "Category": "category",
        "StockQuantity": "stock_quantity",
        #"dateCreated": "date_created"  # Add dateCreated mapping
    }
}

def clear_all_data():
    """Clear Customer、Product、Order all data"""
    try:
        Order.objects.all().delete()
        Product.objects.all().delete()
        Customer.objects.all().delete()
        print("✅ clear data success！")
    except Exception as e:
        print(f"❌ clear data fail：{str(e)}")
        sys.exit(1)

def format_customer_phone():
    """Format phone no - Fixed non-empty query error"""
    customers = Customer.objects.filter(
        ~Q(phone=""), 
        phone__isnull=False
    )
    for customer in customers:
        if customer.phone and not customer.phone.startswith("+852"):
            clean_phone = re.sub(r'\D', '', customer.phone)
            customer.phone = f"+852{clean_phone.lstrip('0')}"
            customer.save()
    print("✅ formatted phone number！")

def import_customer_from_csv():
    csv_path = CSV_PATHS["customer"]
    if not os.path.exists(csv_path):
        print(f"❌ Customer CSV not found: {csv_path}")
        sys.exit(1)

    imported_count = 0
    mapping = FIELD_MAPPING["customer"]

    try:
        with open(csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            csv_headers = [h.strip() for h in reader.fieldnames]

            required_csv_cols = list(mapping.keys())
            missing_cols = [col for col in required_csv_cols if col not in csv_headers]
            if missing_cols:
                print(f"❌ Missing required columns in Customer CSV: {missing_cols}")
                sys.exit(1)

            for row_num, row in enumerate(reader, start=2):
                try:
                    customer_data = {}
                    for csv_col, model_field in mapping.items():
                        customer_data[model_field] = row[csv_col].strip()

                    if not Customer.objects.filter(email=customer_data["email"]).exists():
                        Customer.objects.create(**customer_data)
                        imported_count += 1
                except Exception as e:
                    print(f"⚠️ Skip Customer row {row_num}: {row} | Error: {str(e)}")
                    continue

        print(f"✅ Imported {imported_count} customers from CSV！")
    except Exception as e:
        print(f"❌ Import Customer CSV fail：{str(e)}")
        sys.exit(1)

def import_product_from_csv():
    """Import Product data from uploaded CSV - FIXED VERSION"""
    csv_path = CSV_PATHS["product"]
    if not os.path.exists(csv_path):
        print(f"❌ Product CSV not found: {csv_path}")
        sys.exit(1)

    imported_count = 0
    mapping = FIELD_MAPPING["product"]

    try:
        with open(csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            csv_headers = [h.strip() for h in reader.fieldnames]

            # Check required columns exist
            required_csv_cols = list(mapping.keys())
            missing_cols = [col for col in required_csv_cols if col not in csv_headers]
            if missing_cols:
                print(f"❌ Missing required columns in Product CSV: {missing_cols}")
                sys.exit(1)

            for row_num, row in enumerate(reader, start=2):
                try:
                    # Skip if no Product Name (not a product row)
                    if not row.get("Product Name", "").strip():
                        continue

                    product_data = {}
                    for csv_col, model_field in mapping.items():
                        raw_value = row[csv_col].strip()
                        
                        # Convert data types
                        if model_field == "price":
                            product_data[model_field] = round(float(raw_value), 2)
                        elif model_field == "stock_quantity":
                            product_data[model_field] = int(raw_value)
                        else:
                            product_data[model_field] = raw_value

                    # Skip if product already exists
                    if not Product.objects.filter(name=product_data["name"]).exists():
                        Product.objects.create(**product_data)
                        imported_count += 1
                    else:
                        print(f"⚠️ Product '{product_data['name']}' already exists, skipping...")
                        
                except Exception as e:
                    print(f"⚠️ Skip Product row {row_num}: {row} | Error: {str(e)}")
                    continue

        print(f"✅ Imported {imported_count} products from CSV！")
    except Exception as e:
        print(f"❌ Import Product CSV fail：{str(e)}")
        sys.exit(1)


def generate_orders_from_imported_data():
    """Generate Orders using imported Customers/Products"""
    customers = Customer.objects.all()
    products = Product.objects.all()

    if not customers or not products:
        print("⚠️ customer / product data empty, by pass create order")
        return

    order_count = 0
    for _ in range(30):
        try:
            customer = customers.order_by('?').first()
            product = products.order_by('?').first()
            quantity = 1
            total_amount = round(product.price * quantity, 2)

            Order.objects.create(
                customer=customer,
                product=product,
                quantity=quantity,
                total_amount=total_amount
            )
            order_count += 1
        except Exception as e:
            print(f"⚠️ Skip Order creation | Error: {str(e)}")
            continue

    print(f"✅ Generated {order_count} orders using imported data！")

def export_to_csv(model, filename):
    """export CSV file"""
    try:
        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([field.name for field in model._meta.fields])
            for obj in model.objects.all():
                writer.writerow([getattr(obj, field.name) for field in model._meta.fields])
        print(f"✅ export {filename} success！")
    except Exception as e:
        print(f"❌ export {filename} fail：{str(e)}")

if __name__ == "__main__":
    from django.conf import settings
    if "data_app" not in settings.INSTALLED_APPS:
        print("❌ fail：data_app not found in settings.py INSTALLED_APPS ！")
        sys.exit(1)
    
    clear_all_data()
    import_customer_from_csv()
    import_product_from_csv()
    generate_orders_from_imported_data()
    format_customer_phone()
    export_to_csv(Customer, "customers.csv")
    export_to_csv(Product, "products.csv")
    export_to_csv(Order, "orders.csv")
    
    print("\n🎉 all complete！")
