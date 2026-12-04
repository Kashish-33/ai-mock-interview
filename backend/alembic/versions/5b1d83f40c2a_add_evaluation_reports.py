"""add interview evaluations and reports

Revision ID: 5b1d83f40c2a
Revises: 9c4a71d2e6f0
Create Date: 2026-12-04 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5b1d83f40c2a"
down_revision: Union[str, Sequence[str], None] = "9c4a71d2e6f0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "interview_reports",
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("strengths", sa.JSON(), nullable=False),
        sa.Column("improvements", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "overall_score BETWEEN 0 AND 10",
            name="ck_interview_reports_overall_score",
        ),
        sa.ForeignKeyConstraint(
            ["session_id"], ["interview_sessions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("session_id"),
    )
    op.create_table(
        "question_evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("technical_accuracy", sa.Integer(), nullable=False),
        sa.Column("depth", sa.Integer(), nullable=False),
        sa.Column("clarity", sa.Integer(), nullable=False),
        sa.Column("relevance", sa.Integer(), nullable=False),
        sa.Column("communication", sa.Integer(), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("strengths", sa.JSON(), nullable=False),
        sa.Column("improvements", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "technical_accuracy BETWEEN 0 AND 10",
            name="ck_question_evaluations_technical_accuracy",
        ),
        sa.CheckConstraint(
            "depth BETWEEN 0 AND 10", name="ck_question_evaluations_depth"
        ),
        sa.CheckConstraint(
            "clarity BETWEEN 0 AND 10", name="ck_question_evaluations_clarity"
        ),
        sa.CheckConstraint(
            "relevance BETWEEN 0 AND 10", name="ck_question_evaluations_relevance"
        ),
        sa.CheckConstraint(
            "communication BETWEEN 0 AND 10",
            name="ck_question_evaluations_communication",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"], ["interview_questions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "question_id", name="uq_question_evaluations_question_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("question_evaluations")
    op.drop_table("interview_reports")
