"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2024-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def upgrade():
    # Создание таблицы users
    op.create_table('users',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('email', sa.String(length=255), nullable=False),
                    sa.Column('hashed_password', sa.String(
                        length=255), nullable=False),
                    sa.Column('full_name', sa.String(
                        length=255), nullable=True),
                    sa.Column('role', sa.Enum('CUSTOMER', 'MANAGER',
                                              'ADMIN', name='userrole'), nullable=True),
                    sa.Column('is_active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=True),
                    sa.Column('updated_at', sa.DateTime(), nullable=True),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)

    # Создание таблицы orders
    op.create_table('orders',
                    sa.Column('id', postgresql.UUID(
                        as_uuid=True), nullable=False),
                    sa.Column('user_id', sa.Integer(), nullable=False),
                    sa.Column('order_number', sa.String(
                        length=50), nullable=True),
                    sa.Column('items', sa.JSON(), nullable=False),
                    sa.Column('total_price', sa.Float(), nullable=False),
                    sa.Column('discount_amount', sa.Float(), nullable=True),
                    sa.Column('final_price', sa.Float(), nullable=False),
                    sa.Column('status', sa.Enum('PENDING', 'PROCESSING', 'PAID', 'SHIPPED',
                                                'DELIVERED', 'CANCELED', 'REFUNDED', name='orderstatus'), nullable=True),
                    sa.Column('shipping_address', sa.JSON(), nullable=True),
                    sa.Column('shipping_method', sa.String(
                        length=100), nullable=True),
                    sa.Column('shipping_cost', sa.Float(), nullable=True),
                    sa.Column('payment_method', sa.String(
                        length=100), nullable=True),
                    sa.Column('payment_status', sa.String(
                        length=50), nullable=True),
                    sa.Column('transaction_id', sa.String(
                        length=100), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=True),
                    sa.Column('updated_at', sa.DateTime(), nullable=True),
                    sa.Column('paid_at', sa.DateTime(), nullable=True),
                    sa.Column('shipped_at', sa.DateTime(), nullable=True),
                    sa.Column('delivered_at', sa.DateTime(), nullable=True),
                    sa.Column('canceled_at', sa.DateTime(), nullable=True),
                    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_index(op.f('ix_orders_created_at'),
                    'orders', ['created_at'], unique=False)
    op.create_index(op.f('ix_orders_order_number'),
                    'orders', ['order_number'], unique=True)
    op.create_index(op.f('ix_orders_status'),
                    'orders', ['status'], unique=False)
    op.create_index(op.f('ix_orders_user_id'),
                    'orders', ['user_id'], unique=False)

    # Создание таблицы order_activities
    op.create_table('order_activities',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('order_id', postgresql.UUID(
                        as_uuid=True), nullable=False),
                    sa.Column('user_id', sa.Integer(), nullable=True),
                    sa.Column('activity_type', sa.String(
                        length=100), nullable=False),
                    sa.Column('description', sa.String(
                        length=500), nullable=True),
                    sa.Column('metadata', sa.JSON(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=True),
                    sa.ForeignKeyConstraint(['order_id'], ['orders.id'], ),
                    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_index(op.f('ix_order_activities_created_at'),
                    'order_activities', ['created_at'], unique=False)
    op.create_index(op.f('ix_order_activities_id'),
                    'order_activities', ['id'], unique=False)
    op.create_index(op.f('ix_order_activities_order_id'),
                    'order_activities', ['order_id'], unique=False)

    # Создание таблицы products
    op.create_table('products',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('sku', sa.String(length=100), nullable=True),
                    sa.Column('name', sa.String(length=255), nullable=False),
                    sa.Column('description', sa.String(
                        length=1000), nullable=True),
                    sa.Column('price', sa.Float(), nullable=False),
                    sa.Column('discount_price', sa.Float(), nullable=True),
                    sa.Column('stock_quantity', sa.Integer(), nullable=True),
                    sa.Column('category', sa.String(
                        length=100), nullable=True),
                    sa.Column('image_url', sa.String(
                        length=500), nullable=True),
                    sa.Column('is_active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=True),
                    sa.Column('updated_at', sa.DateTime(), nullable=True),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_index(op.f('ix_products_id'), 'products', ['id'], unique=False)
    op.create_index(op.f('ix_products_sku'), 'products', ['sku'], unique=True)

    # Создание таблицы audit_logs
    op.create_table('audit_logs',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('user_id', sa.Integer(), nullable=True),
                    sa.Column('action', sa.String(length=100), nullable=False),
                    sa.Column('entity_type', sa.String(
                        length=100), nullable=True),
                    sa.Column('entity_id', sa.String(
                        length=100), nullable=True),
                    sa.Column('details', sa.JSON(), nullable=True),
                    sa.Column('ip_address', sa.String(
                        length=50), nullable=True),
                    sa.Column('user_agent', sa.String(
                        length=500), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=True),
                    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_index(op.f('ix_audit_logs_created_at'),
                    'audit_logs', ['created_at'], unique=False)
    op.create_index(op.f('ix_audit_logs_id'),
                    'audit_logs', ['id'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_audit_logs_id'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_created_at'), table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index(op.f('ix_products_sku'), table_name='products')
    op.drop_index(op.f('ix_products_id'), table_name='products')
    op.drop_table('products')

    op.drop_index(op.f('ix_order_activities_order_id'),
                  table_name='order_activities')
    op.drop_index(op.f('ix_order_activities_id'),
                  table_name='order_activities')
    op.drop_index(op.f('ix_order_activities_created_at'),
                  table_name='order_activities')
    op.drop_table('order_activities')

    op.drop_index(op.f('ix_orders_user_id'), table_name='orders')
    op.drop_index(op.f('ix_orders_status'), table_name='orders')
    op.drop_index(op.f('ix_orders_order_number'), table_name='orders')
    op.drop_index(op.f('ix_orders_created_at'), table_name='orders')
    op.drop_table('orders')

    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
