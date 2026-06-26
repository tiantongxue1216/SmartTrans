# Database Migration Strategy

## Overview

Database migration is a critical process in application development that involves making changes to a database schema while preserving existing data. This document outlines the strategy for managing database migrations in a microservices architecture.

## Migration Types

### Schema Migrations

Schema migrations modify the structure of database tables:

```sql
-- Add a new column
ALTER TABLE users ADD COLUMN email_verified BOOLEAN DEFAULT FALSE;

-- Create an index
CREATE INDEX idx_users_email ON users(email);

-- Add a foreign key constraint
ALTER TABLE orders 
ADD CONSTRAINT fk_orders_user 
FOREIGN KEY (user_id) REFERENCES users(id);
```

### Data Migrations

Data migrations transform existing data without changing the schema:

```sql
-- Populate the new column with existing data
UPDATE users 
SET email_verified = TRUE 
WHERE last_login IS NOT NULL;

-- Split full name into first and last name
UPDATE users 
SET first_name = SPLIT_PART(full_name, ' ', 1),
    last_name = SPLIT_PART(full_name, ' ', 2);
```

## Migration Tools

| Tool | Language | Description |
|------|----------|-------------|
| Flyway | Java | Version-based migrations with SQL or Java |
| Liquibase | Java | XML/YAML/JSON-based migration definitions |
| Alembic | Python | Lightweight migration tool for SQLAlchemy |
| golang-migrate | Go | Simple CLI tool for SQL migrations |

## Zero-Downtime Migration Strategy

For production databases, zero-downtime migrations are essential:

### Phase 1: Expand (Additive Changes Only)

```sql
-- Add new columns (nullable with default values)
ALTER TABLE orders ADD COLUMN tracking_number VARCHAR(100);
ALTER TABLE orders ADD COLUMN shipping_status VARCHAR(50) DEFAULT 'pending';

-- Create new tables
CREATE TABLE order_events (
    id SERIAL PRIMARY KEY,
    order_id INTEGER REFERENCES orders(id),
    event_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Phase 2: Dual Write

```python
def create_order(data: dict) -> Order:
    order = Order(**data)
    db.session.add(order)
    
    # Dual write to new table
    event = OrderEvent(
        order_id=order.id,
        event_type='created'
    )
    db.session.add(event)
    db.session.commit()
    return order
```

### Phase 3: Backfill Data

```sql
-- Backfill existing data into new structure
INSERT INTO order_events (order_id, event_type, created_at)
SELECT id, 'created', created_at FROM orders
WHERE id NOT IN (SELECT order_id FROM order_events WHERE event_type = 'created');
```

### Phase 4: Contract (Remove Old Structure)

```sql
-- Drop old columns after verification period
ALTER TABLE orders DROP COLUMN legacy_status;
DROP TABLE IF EXISTS legacy_orders;
```

## Rollback Procedures

Every migration should include a rollback plan:

```sql
-- Migration: Add email_verified column
ALTER TABLE users ADD COLUMN email_verified BOOLEAN DEFAULT FALSE;

-- Rollback:
-- ALTER TABLE users DROP COLUMN IF EXISTS email_verified;
```

## Testing Migrations

Always test migrations against a staging database before production deployment:

```bash
# Run migrations against staging
python manage.py migrate --database=staging

# Verify data integrity
python manage.py check_data_integrity

# Run application smoke tests
python manage.py test --tag=integration
```

## Best Practices

1. **Always** include a rollback script for every migration
2. **Never** modify a migration that has already been applied to production
3. **Test** migrations on a copy of production data
4. **Use transactions** for migrations that involve multiple statements
5. **Monitor** database performance during and after migration
6. **Schedule** migrations during low-traffic periods
