# setup.py - Database initialization script
# Run this file separately to set up sample data

from database.models import SessionLocal, Order
from datetime import datetime

def initialize_sample_data():
    """Initialize database with sample orders for testing"""
    db = SessionLocal()
    
    try:
        # Sample orders for testing the refund system
        sample_orders = [
            {
                "order_id": "ORD123456", 
                "customer_email": "customer1@example.com", 
                "amount": "99.99",
                "status": "completed"
            },
            {
                "order_id": "ORD789012", 
                "customer_email": "customer2@example.com", 
                "amount": "149.99",
                "status": "completed"
            },
            {
                "order_id": "12345678", 
                "customer_email": "customer3@example.com", 
                "amount": "79.99",
                "status": "completed"
            },
            {
                "order_id": "ABC987654", 
                "customer_email": "customer4@example.com", 
                "amount": "199.99",
                "status": "completed"
            },
            # Add some orders with different statuses
            {
                "order_id": "REF001234", 
                "customer_email": "customer5@example.com", 
                "amount": "299.99",
                "status": "refund_requested"
            }
        ]
        
        print("Initializing sample orders...")
        
        for order_data in sample_orders:
            # Check if order already exists
            existing = db.query(Order).filter_by(order_id=order_data["order_id"]).first()
            if not existing:
                order = Order(
                    order_id=order_data["order_id"],
                    customer_email=order_data["customer_email"],
                    amount=order_data["amount"],
                    status=order_data["status"],
                    created_at=datetime.utcnow()
                )
                db.add(order)
                print(f"Added order: {order_data['order_id']}")
            else:
                print(f"Order {order_data['order_id']} already exists, skipping...")
        
        db.commit()
        print(f"\n✅ Successfully initialized {len(sample_orders)} sample orders!")
        print("\nSample orders you can use for testing:")
        print("- ORD123456 (customer1@example.com)")
        print("- ORD789012 (customer2@example.com)")
        print("- 12345678 (customer3@example.com)")
        print("- ABC987654 (customer4@example.com)")
        print("- REF001234 (customer5@example.com) - already refund requested")
        
    except Exception as e:
        print(f"❌ Error initializing sample data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Starting database initialization...")
    initialize_sample_data()
    print("\n🎉 Database setup complete! You can now run the main application.")
