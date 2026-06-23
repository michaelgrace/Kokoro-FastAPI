"""Add ragflow_chat_id to knowledge_bases table for RAGFlow Chat API integration."""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = 'c1d2e3f4a5b6'
down_revision = '59a10c7c7a19'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Add ragflow_chat_id column to knowledge_bases table
    op.add_column('knowledge_bases', sa.Column('ragflow_chat_id', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_knowledge_bases_ragflow_chat_id'), 'knowledge_bases', ['ragflow_chat_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_knowledge_bases_ragflow_chat_id'), table_name='knowledge_bases')
    op.drop_column('knowledge_bases', 'ragflow_chat_id')
