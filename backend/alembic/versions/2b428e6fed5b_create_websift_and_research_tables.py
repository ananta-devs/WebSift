"""create_websift_and_research_tables

Revision ID: 2b428e6fed5b
Revises: 
Create Date: 2026-11-23 10:23:43.648239

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2b428e6fed5b'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Existing URL scraping tables (v1.2.0)
    op.create_table(
        'jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=False),
        sa.Column('mode', sa.String(length=16), nullable=False),
        sa.Column('status', sa.String(length=24), nullable=False),
        sa.Column('http_status', sa.Integer(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('error_code', sa.String(length=64), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('result_data', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'job_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('job_id', sa.String(length=36), nullable=False),
        sa.Column('stage', sa.String(length=32), nullable=False),
        sa.Column('message', sa.String(length=512), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['job_id'], ['jobs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_job_events_job_id'), 'job_events', ['job_id'], unique=False)

    # 2. Topic research tables (v1.3.0)
    op.create_table(
        'research_jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('query', sa.String(length=512), nullable=False),
        sa.Column('normalized_query', sa.String(length=512), nullable=False),
        sa.Column('provider', sa.String(length=32), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('category', sa.String(length=32), nullable=False),
        sa.Column('language', sa.String(length=16), nullable=False),
        sa.Column('time_range', sa.String(length=16), nullable=True),
        sa.Column('requested_source_limit', sa.Integer(), nullable=False),
        sa.Column('mode', sa.String(length=16), nullable=False),
        sa.Column('candidates_found', sa.Integer(), nullable=True),
        sa.Column('sources_selected', sa.Integer(), nullable=True),
        sa.Column('sources_scraped', sa.Integer(), nullable=True),
        sa.Column('sources_failed', sa.Integer(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('error_code', sa.String(length=64), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('result_data', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'research_job_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('job_id', sa.String(length=36), nullable=False),
        sa.Column('stage', sa.String(length=32), nullable=False),
        sa.Column('message', sa.String(length=512), nullable=False),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['job_id'], ['research_jobs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_research_job_events_job_id'), 'research_job_events', ['job_id'], unique=False)

    op.create_table(
        'search_candidates',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('research_job_id', sa.String(length=36), nullable=False),
        sa.Column('title', sa.String(length=512), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=False),
        sa.Column('normalized_url', sa.String(length=2048), nullable=False),
        sa.Column('domain', sa.String(length=255), nullable=False),
        sa.Column('snippet', sa.Text(), nullable=True),
        sa.Column('provider', sa.String(length=32), nullable=False),
        sa.Column('source_engine', sa.String(length=32), nullable=True),
        sa.Column('original_rank', sa.Integer(), nullable=False),
        sa.Column('language', sa.String(length=16), nullable=True),
        sa.Column('published_at', sa.String(length=64), nullable=True),
        sa.Column('provider_fetched_at', sa.DateTime(), nullable=True),
        sa.Column('is_selected', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['research_job_id'], ['research_jobs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_search_candidates_research_job_id'), 'search_candidates', ['research_job_id'], unique=False)

    op.create_table(
        'research_sources',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('research_job_id', sa.String(length=36), nullable=False),
        sa.Column('source_identifier', sa.String(length=16), nullable=False),
        sa.Column('title', sa.String(length=512), nullable=False),
        sa.Column('original_url', sa.String(length=2048), nullable=False),
        sa.Column('final_url', sa.String(length=2048), nullable=True),
        sa.Column('canonical_url', sa.String(length=2048), nullable=True),
        sa.Column('domain', sa.String(length=255), nullable=False),
        sa.Column('author', sa.String(length=255), nullable=True),
        sa.Column('published_at', sa.String(length=64), nullable=True),
        sa.Column('retrieved_at', sa.DateTime(), nullable=False),
        sa.Column('search_provider', sa.String(length=32), nullable=False),
        sa.Column('original_rank', sa.Integer(), nullable=False),
        sa.Column('search_snippet', sa.Text(), nullable=True),
        sa.Column('scraping_status', sa.String(length=32), nullable=False),
        sa.Column('extraction_method', sa.String(length=32), nullable=True),
        sa.Column('robots_decision', sa.String(length=32), nullable=True),
        sa.Column('http_status', sa.Integer(), nullable=True),
        sa.Column('extraction_error', sa.Text(), nullable=True),
        sa.Column('extracted_data', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['research_job_id'], ['research_jobs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_research_sources_research_job_id'), 'research_sources', ['research_job_id'], unique=False)

    op.create_table(
        'evidence_passages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('research_job_id', sa.String(length=36), nullable=False),
        sa.Column('source_id', sa.Integer(), nullable=True),
        sa.Column('citation_identifier', sa.String(length=16), nullable=False),
        sa.Column('passage_text', sa.Text(), nullable=False),
        sa.Column('relevance_score', sa.Integer(), nullable=False),
        sa.Column('section_heading', sa.String(length=255), nullable=True),
        sa.Column('paragraph_index', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['research_job_id'], ['research_jobs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_id'], ['research_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_evidence_passages_research_job_id'), 'evidence_passages', ['research_job_id'], unique=False)
    op.create_index(op.f('ix_evidence_passages_source_id'), 'evidence_passages', ['source_id'], unique=False)


def downgrade() -> None:
    op.drop_table('evidence_passages')
    op.drop_table('research_sources')
    op.drop_table('search_candidates')
    op.drop_table('research_job_events')
    op.drop_table('research_jobs')
    op.drop_table('job_events')
    op.drop_table('jobs')
