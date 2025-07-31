import frappe
from frappe import _
from datetime import datetime, timedelta

def before_save(doc, method):
    """Auto-set effective_time based on shift and apply early/late trimming logic."""
    if not doc.effective_time and doc.time:
        # Fetch the shift for this employee and date
        shift_type = frappe.get_value("Shift Assignment", {
            "employee": doc.employee,
            "start_date": ["<=", doc.time.date()],
            "end_date": [">=", doc.time.date()]
        }, "shift_type")

        if shift_type:
            shift = frappe.get_doc("Shift Type", shift_type)
            shift_start = shift.start_time
            shift_end = shift.end_time

            # Convert to datetime.time if needed
            if isinstance(shift_start, timedelta):
                shift_start = (datetime.min + shift_start).time()
            if isinstance(shift_end, timedelta):
                shift_end = (datetime.min + shift_end).time()

            punch_datetime = doc.time
            shift_start_dt = datetime.combine(punch_datetime.date(), shift_start)
            shift_end_dt = datetime.combine(punch_datetime.date(), shift_end)

            if shift_start and punch_datetime < shift_start_dt:
                diff = (shift_start_dt - punch_datetime).total_seconds() / 60
                if diff <= 20:
                    doc.effective_time = shift_start_dt
                else:
                    doc.effective_time = punch_datetime + timedelta(minutes=20)

            elif shift_end and punch_datetime > shift_end_dt:
                diff = (punch_datetime - shift_end_dt).total_seconds() / 60
                if diff <= 15:
                    doc.effective_time = shift_end_dt
                else:
                    doc.effective_time = punch_datetime - timedelta(minutes=15)

            else:
                doc.effective_time = punch_datetime
        else:
            # Fallback if no shift is assigned
            doc.effective_time = doc.time
