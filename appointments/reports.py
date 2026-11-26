"""Aggregates for the clinic manager's reports page.

These run on the reporting replica in production, which is why they are
plain SQL instead of ORM chains.
"""
from django.db import connection


def doctor_load(clinic_id, start, end):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT d.id, d.last_name, d.first_name,
                   COUNT(s.id) AS total_slots,
                   COALESCE(SUM(CASE WHEN s.is_booked THEN 1 ELSE 0 END), 0) AS booked_slots
            FROM clinics_doctor d
            LEFT JOIN appointments_slot s
                   ON s.doctor_id = d.id AND s.starts_at >= %s AND s.starts_at < %s
            WHERE d.clinic_id = %s
            GROUP BY d.id, d.last_name, d.first_name
            ORDER BY d.last_name, d.first_name
            """,
            [start, end, clinic_id],
        )
        columns = [col[0] for col in cursor.description]
        rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
    for row in rows:
        row["utilization"] = row["booked_slots"] / row["total_slots"] if row["total_slots"] else 0.0
    return rows


def no_show_summary(clinic_id, start, end):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*),
                   COALESCE(SUM(CASE WHEN a.status = %s THEN 1 ELSE 0 END), 0)
            FROM appointments_appointment a
            JOIN appointments_slot s ON s.id = a.slot_id
            JOIN clinics_doctor d ON d.id = s.doctor_id
            WHERE d.clinic_id = %s
              AND s.starts_at >= %s AND s.starts_at < %s
              AND a.status <> %s
            """,
            ["no_show", clinic_id, start, end, "cancelled"],
        )
        total, no_shows = cursor.fetchone()
    return {"total": total, "no_shows": no_shows, "rate": no_shows / total if total else 0.0}
