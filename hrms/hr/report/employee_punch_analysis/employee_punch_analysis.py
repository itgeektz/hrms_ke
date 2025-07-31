import frappe
from datetime import datetime, timedelta, time
from collections import defaultdict
from frappe.utils import getdate

def execute(filters=None):
    columns = get_columns()
    data = []

    if not filters or not filters.get("from_date") or not filters.get("to_date"):
        frappe.throw("Please set both From Date and To Date filters.")

    punch_filters = {
        "time": ["between", [
            filters["from_date"] + " 00:00:00",
            filters["to_date"] + " 23:59:59"
        ]]
    }

    if filters.get("employee"):
        punch_filters["employee"] = filters["employee"]

    punch_data = frappe.get_all(
        "Employee Checkin",
        fields=["employee", "employee_name", "time"],
        filters=punch_filters,
        order_by="employee asc, time asc"
    )

    punch_data = [frappe._dict(d) for d in punch_data]

    shift_assignments = frappe.get_all(
        "Shift Assignment",
        fields=["employee", "shift_type", "start_date", "end_date"]
    )

    shift_map = {}
    shift_hours_map = {}
    for s in shift_assignments:
        if not (s.start_date and s.end_date):
            continue

        shift_type_doc = frappe.get_doc("Shift Type", s.shift_type)
        start_time = shift_type_doc.start_time
        end_time = shift_type_doc.end_time

        if isinstance(start_time, timedelta):
            start_time = (datetime.min + start_time).time()
        if isinstance(end_time, timedelta):
            end_time = (datetime.min + end_time).time()

        start_time = start_time or time(0, 0)
        end_time = end_time or time(0, 0)

        shift_start = datetime.combine(getdate(), start_time)
        if start_time < end_time:
            shift_end = datetime.combine(getdate(), end_time)
        else:
            shift_end = datetime.combine(getdate() + timedelta(days=1), end_time)

        shift_duration = shift_end - shift_start
        shift_hours = round(shift_duration.total_seconds() / 3600, 2)

        current = s.start_date
        while current <= s.end_date:
            date_str = current.strftime('%Y-%m-%d')
            shift_map[(s.employee, date_str)] = s.shift_type
            shift_hours_map[(s.employee, date_str)] = shift_hours
            current += timedelta(days=1)

    grouped = defaultdict(list)
    total_working = defaultdict(lambda: {"total": timedelta(), "name": ""})

    for row in punch_data:
        date_key = row.time.strftime('%Y-%m-%d')
        grouped[(row.employee, date_key)].append((row.time, row.employee_name))

    for (emp, date), punches in grouped.items():
        punches.sort()
        total = timedelta()
        shift_type = shift_map.get((emp, date), "Not Assigned")
        shift_hours = shift_hours_map.get((emp, date), 0)
        employee_name = punches[0][1] if punches else ""

        for i in range(0, len(punches)-1, 2):
            punch_in = punches[i][0]
            punch_out = punches[i+1][0]
            duration = punch_out - punch_in
            duration_hours = round(duration.total_seconds() / 3600, 2)

            if filters.get("duration_filter") and duration_hours < float(filters["duration_filter"]):
                continue

            total += duration
            data.append([
                emp,
                employee_name,
                date,
                frappe.utils.format_time(punch_in),
                frappe.utils.format_time(punch_out),
                str(duration)[:-3],
                shift_type,
                "",
                "",
                ""
            ])

        if len(punches) % 2 == 1:
            last_punch = punches[-1][0]
            data.append([
                emp,
                employee_name,
                date,
                frappe.utils.format_time(last_punch),
                "MISSING",
                "--",
                shift_type,
                "Missing punch-out",
                "",
                ""
            ])

        daily_hours = total.total_seconds() / 3600

        if filters.get("min_total_hours") and daily_hours < float(filters["min_total_hours"]):
            continue
        if filters.get("max_total_hours") and daily_hours > float(filters["max_total_hours"]):
            continue

        overtime = max(daily_hours - shift_hours, 0)

        if filters.get("min_overtime") and overtime < float(filters["min_overtime"]):
            continue
        if filters.get("max_overtime") and overtime > float(filters["max_overtime"]):
            continue

        total_working[emp]["total"] += total
        total_working[emp]["name"] = employee_name

        data.append([
            emp, employee_name, date, "", "", "", shift_type, "Total working hours", f"{daily_hours:.2f}", f"{overtime:.2f}"
        ])

    for emp, entry in total_working.items():
        total_hours_period = entry["total"].total_seconds() / 3600
        data.append([
            emp, entry["name"], "", "", "", "", "", "Total Hours in Period", f"{total_hours_period:.2f}", ""
        ])

    return columns, data

def get_columns():
    return [
        {"label": "Employee", "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": "Employee Name", "fieldname": "employee_name", "fieldtype": "Data", "width": 120},
        {"label": "Date", "fieldname": "date", "fieldtype": "Date", "width": 90},
        {"label": "Punch In", "fieldname": "punch_in", "fieldtype": "Time", "width": 90},
        {"label": "Punch Out", "fieldname": "punch_out", "fieldtype": "Time", "width": 90},
        {"label": "Duration (HH:MM)", "fieldname": "duration", "fieldtype": "Data", "width": 100},
        {"label": "Shift Type", "fieldname": "shift_type", "fieldtype": "Link", "options": "Shift Type", "width": 120},
        {"label": "Remarks", "fieldname": "remarks", "fieldtype": "Data", "width": 120},
        {"label": "Total Working Hours", "fieldname": "total_hours", "fieldtype": "Float", "width": 130},
        {"label": "Overtime (Hours)", "fieldname": "overtime", "fieldtype": "Float", "width": 120},
    ]
