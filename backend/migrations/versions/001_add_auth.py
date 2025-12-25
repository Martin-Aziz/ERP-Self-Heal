"""Add authentication and user attribution

Revision ID: 001_add_auth
Revises: 
Create Date: 2024-01-15

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_add_auth'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('auth0_id', sa.String(length=128), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('roles', postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('auth0_id'),
        sa.UniqueConstraint('email')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    op.create_index(op.f('ix_users_auth0_id'), 'users', ['auth0_id'], unique=True)

    # Add user attribution columns to audit_events table
    op.add_column('audit_events', sa.Column('user_id', sa.Integer(), nullable=True))
    op.add_column('audit_events', sa.Column('user_email', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_audit_events_user_id'), 'audit_events', ['user_id'], unique=False)
    op.create_foreign_key('fk_audit_events_user_id', 'audit_events', 'users', ['user_id'], ['id'])


def downgrade() -> None:
    # Remove user attribution from audit_events
    op.drop_constraint('fk_audit_events_user_id', 'audit_events', type_='foreignkey')
    op.drop_index(op.f('ix_audit_events_user_id'), table_name='audit_events')
    op.drop_column('audit_events', 'user_email')
    op.drop_column('audit_events', 'user_id')

    # Drop users table
    op.drop_index(op.f('ix_users_auth0_id'), table_name='users')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
