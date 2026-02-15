"""Create and backfill itinerary days and activities.

Revision ID: 0005_itinerary
Revises: 0004_trips
"""

from datetime import timedelta

import sqlalchemy as sa
from alembic import op

revision = "0005_itinerary"
down_revision = "0004_trips"
branch_labels = None
depends_on = None


def upgrade() -> None:
    trips = sa.table("trips", sa.column("id", sa.Integer), sa.column("start_date", sa.Date),
                     sa.column("end_date", sa.Date))
    connection = op.get_bind()
    invalid_id = connection.execute(
        sa.select(trips.c.id).where(trips.c.end_date < trips.c.start_date).limit(1)
    ).scalar()
    if invalid_id is not None:
        raise ValueError(f"Invalid date range for trip {invalid_id}")

    op.create_table(
        "itinerary_days",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.UniqueConstraint("trip_id", "date", name="uq_itinerary_days_trip_date"),
    )
    op.create_index("ix_itinerary_days_trip_id", "itinerary_days", ["trip_id"])
    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("day_id", sa.Integer(), sa.ForeignKey("itinerary_days.id", ondelete="RESTRICT"),
                  nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("category", sa.Enum("sightseeing", "food", "transport", "accommodation", "other",
                                     name="activity_category", native_enum=False,
                                     create_constraint=True), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=True),
        sa.Column("end_time", sa.Time(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("cost_minor", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
    )
    op.create_index("ix_activities_day_id", "activities", ["day_id"])
    days = sa.table("itinerary_days", sa.column("trip_id", sa.Integer), sa.column("date", sa.Date))
    batch: list[dict[str, object]] = []
    for trip in connection.execution_options(yield_per=500).execute(sa.select(trips)):
        for offset in range((trip.end_date - trip.start_date).days + 1):
            batch.append({"trip_id": trip.id, "date": trip.start_date + timedelta(days=offset)})
            if len(batch) == 500:
                connection.execute(days.insert(), batch)
                batch.clear()
    if batch:
        connection.execute(days.insert(), batch)


def downgrade() -> None:
    op.drop_index("ix_activities_day_id", table_name="activities")
    op.drop_table("activities")
    op.drop_index("ix_itinerary_days_trip_id", table_name="itinerary_days")
    op.drop_table("itinerary_days")