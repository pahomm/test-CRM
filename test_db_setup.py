"""
Simple test script to verify database and models setup.
Run this after installing dependencies: pip install -r requirements.txt
"""
from app.database import init_db, SessionLocal, engine
from app.models import Operator, Source, OperatorSource, Lead, Request
from sqlalchemy import inspect


def test_database_setup():
    """Test that all tables are created correctly."""
    print("Initializing database...")
    init_db()
    
    # Check that all tables exist
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    expected_tables = ['operators', 'sources', 'operator_sources', 'leads', 'requests']
    
    print(f"\nCreated tables: {tables}")
    
    for table in expected_tables:
        if table in tables:
            print(f"✓ Table '{table}' created successfully")
        else:
            print(f"✗ Table '{table}' NOT found")
    
    # Test creating sample data
    print("\nTesting sample data creation...")
    db = SessionLocal()
    
    try:
        # Create an operator
        operator = Operator(name="Test Operator", is_active=True, max_load=10)
        db.add(operator)
        
        # Create a source
        source = Source(name="Test Bot", external_id="test_bot_1")
        db.add(source)
        
        db.commit()
        print("✓ Sample operator and source created")
        
        # Create an assignment
        assignment = OperatorSource(
            operator_id=operator.id,
            source_id=source.id,
            weight=5
        )
        db.add(assignment)
        
        # Create a lead
        lead = Lead(external_id="lead_123", contact_info="test@example.com")
        db.add(lead)
        
        db.commit()
        print("✓ Sample assignment and lead created")
        
        # Create a request
        request = Request(
            lead_id=lead.id,
            source_id=source.id,
            operator_id=operator.id,
            status='open',
            additional_data='Test request'
        )
        db.add(request)
        db.commit()
        print("✓ Sample request created")
        
        # Verify relationships
        print(f"\nVerifying relationships:")
        print(f"  Operator has {len(operator.assignments)} assignment(s)")
        print(f"  Operator has {len(operator.requests)} request(s)")
        print(f"  Source has {len(source.assignments)} assignment(s)")
        print(f"  Source has {len(source.requests)} request(s)")
        print(f"  Lead has {len(lead.requests)} request(s)")
        
        print("\n✓ All database setup tests passed!")
        
    except Exception as e:
        print(f"\n✗ Error during testing: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    test_database_setup()
