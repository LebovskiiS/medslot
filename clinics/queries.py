from .models import Doctor


def doctors_with_availability(city, since, until):
    """Doctors in a city ordered by how many free slots they have in [since, until).

    Annotates each doctor with `free_slots`. Written as raw SQL because the
    ORM version produced a subquery per row on Postgres.
    """
    return Doctor.objects.raw(
        """
        SELECT d.*, COUNT(s.id) AS free_slots
        FROM clinics_doctor d
        JOIN clinics_clinic c ON c.id = d.clinic_id
        JOIN appointments_slot s ON s.doctor_id = d.id
        WHERE c.city = %s
          AND c.is_active = %s
          AND s.is_booked = %s
          AND s.starts_at >= %s AND s.starts_at < %s
        GROUP BY d.id
        ORDER BY free_slots DESC, d.last_name
        """,
        [city, True, False, since, until],
    )
