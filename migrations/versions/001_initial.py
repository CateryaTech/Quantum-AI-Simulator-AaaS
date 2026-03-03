"""initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2025-01-01
"""

from alembic import op
import sqlalchemy as sa

revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # users
    op.create_table('users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('name', sa.String(255)),
        sa.Column('auth0_id', sa.String(255), unique=True),
        sa.Column('role', sa.String(50), default='user'),
        sa.Column('tier', sa.String(50), default='free'),
        sa.Column('stripe_customer_id', sa.String(255)),
        sa.Column('stripe_subscription_id', sa.String(255)),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('sim_count_month', sa.Integer, default=0),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_users_email', 'users', ['email'])

    # simulation_results
    op.create_table('simulation_results',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id')),
        sa.Column('sim_type', sa.String(100)),
        sa.Column('params', sa.JSON),
        sa.Column('results', sa.JSON),
        sa.Column('status', sa.String(50), default='pending'),
        sa.Column('celery_task_id', sa.String(255)),
        sa.Column('execution_time_ms', sa.Float),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_sim_user_id', 'simulation_results', ['user_id'])
    op.create_index('ix_sim_status', 'simulation_results', ['status'])

    # audit_results
    op.create_table('audit_results',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id')),
        sa.Column('simulation_id', sa.String(36), sa.ForeignKey('simulation_results.id'), nullable=True),
        sa.Column('sector', sa.String(100)),
        sa.Column('bias_score', sa.Float),
        sa.Column('fairness_score', sa.Float),
        sa.Column('privacy_score', sa.Float),
        sa.Column('eu_ai_act_compliant', sa.Boolean, default=False),
        sa.Column('gdpr_compliant', sa.Boolean, default=False),
        sa.Column('overall_score', sa.Float),
        sa.Column('detailed_report', sa.JSON),
        sa.Column('recommendations', sa.Text),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_audit_user_id', 'audit_results', ['user_id'])
    op.create_index('ix_audit_sector', 'audit_results', ['sector'])

    # ethical_certificates
    op.create_table('ethical_certificates',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id')),
        sa.Column('audit_id', sa.String(36), sa.ForeignKey('audit_results.id')),
        sa.Column('token_id', sa.Integer),
        sa.Column('tx_hash', sa.String(255)),
        sa.Column('ipfs_hash', sa.String(255)),
        sa.Column('metadata_uri', sa.String(500)),
        sa.Column('blockchain_network', sa.String(100), default='ethereum'),
        sa.Column('minted_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_cert_user_id', 'ethical_certificates', ['user_id'])
    op.create_index('ix_cert_tx_hash', 'ethical_certificates', ['tx_hash'])


def downgrade():
    op.drop_table('ethical_certificates')
    op.drop_table('audit_results')
    op.drop_table('simulation_results')
    op.drop_table('users')
