import frappe
from datetime import datetime, timedelta, time
from collections import defaultdict
from frappe.utils import getdate, get_first_day, get_last_day, nowdate

def execute(filters=None):
    columns = get_columns()
    data = []

    filters = frappe._dict(filters or {})

    if not filters.get("from_date"):
        filters["from_date"] = str(get_first_day(nowdate()))
    if not filters.get("to_date"):
        filters["to_date"] = str(get_last_day(nowdate()))

    punch_filters = {
        "effective_time": ["between", [
            str(filters["from_date"]) + " 00:00:00",
            str(filters["to_date"]) + " 23:59:59"
        ]]
    }

    if filters.get("employee"):
        punch_filters["employee"] = filters["employee"]

    punch_data = frappe.get_all(
        "Employee Checkin",
        fields=["employee", "employee_name", "time", "effective_time", "log_type"],
        filters=punch_filters,
        order_by="employee asc, effective_time asc"
    )

    punch_data = [frappe._dict(d) for d in punch_data]

    shift_assignments = frappe.get_all(
        "Shift Assignment",
        fields=["employee", "shift_type", "start_date", "end_date"]
    )

    shift_hours_map = {}
    shift_type_map = {}
    for s in shift_assignments:
        if not (s.start_date and s.end_date):
            continue

        shift_type_doc = frappe.get_doc("Shift Type", s.shift_type)
        start_time = shift_type_doc.start_time or time(0, 0)
        end_time = shift_type_doc.end_time or time(0, 0)

        if isinstance(start_time, timedelta):
            start_time = (datetime.min + start_time).time()
        if isinstance(end_time, timedelta):
            end_time = (datetime.min + end_time).time()

        shift_start = datetime.combine(getdate(), start_time)
        shift_end = datetime.combine(getdate(), end_time)
        if end_time < start_time:
            shift_end += timedelta(days=1)

        shift_hours = round((shift_end - shift_start).total_seconds() / 3600, 2)

        current = s.start_date
        while current <= s.end_date:
            date_str = current.strftime('%Y-%m-%d')
            shift_hours_map[(s.employee, date_str)] = shift_hours
            shift_type_map[(s.employee, date_str)] = s.shift_type
            current += timedelta(days=1)

    grouped = defaultdict(list)
    total_working = defaultdict(lambda: {"total": timedelta(), "name": ""})

    for row in punch_data:
        punch_dt = row.effective_time or row.time
        employee = row.employee
        shift_date = punch_dt.date()

        prev_date = shift_date - timedelta(days=1)
        current_time = punch_dt.time()
        assign_date = shift_date

        if current_time < time(6, 0):
            has_next_morning_punch = False
            for next_row in punch_data:
                next_dt = next_row.effective_time or next_row.time
                if next_row.employee == employee and next_dt.date() == shift_date and next_dt.time() >= time(7, 0):
                    time_diff = (next_dt - punch_dt).total_seconds() / 60
                    if 0 <= time_diff <= 60:
                        has_next_morning_punch = True
                        break

            if not has_next_morning_punch:
                recent_prev_punches = [p for p in punch_data if p.employee == employee and (p.effective_time or p.time).date() == prev_date]
                last_prev_punch_time = (recent_prev_punches[-1].effective_time or recent_prev_punches[-1].time).time() if recent_prev_punches else None

                if not last_prev_punch_time or last_prev_punch_time >= time(20, 0):
                    assign_date = prev_date

        grouped[(employee, assign_date.strftime('%Y-%m-%d'))].append((punch_dt, row.log_type, row.employee_name))

    for (emp, date), punches in grouped.items():
        punches.sort()
        total = timedelta()
        employee_name = punches[0][2] if punches else ""
        shift_type = shift_type_map.get((emp, date), "")

        for i in range(0, len(punches) - 1, 2):
            punch_in = punches[i][0]
            punch_out = punches[i + 1][0]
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
                duration_hours,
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
        shift_hours = shift_hours_map.get((emp, date), 0)
        overtime = max(daily_hours - shift_hours, 0)

        if filters.get("min_total_hours") and daily_hours < float(filters["min_total_hours"]):
            continue
        if filters.get("max_total_hours") and daily_hours > float(filters["max_total_hours"]):
            continue
        if filters.get("min_overtime") and overtime < float(filters["min_overtime"]):
            continue
        if filters.get("max_overtime") and overtime > float(filters["max_overtime"]):
            continue

        total_working[emp]["total"] += total
        total_working[emp]["name"] = employee_name

        if not any(row for row in data if row[0] == emp and row[2] == date and "Total working hours" in row):
            data.append([
                emp, employee_name, date, "", "", "", shift_type, "Total working hours", f"{daily_hours:.2f}", f"{overtime:.2f}"
            ])

    for emp, entry in total_working.items():
        total_hours_period = entry["total"].total_seconds() / 3600
        total_ot = sum(
            float(row[9]) for row in data
            if row[0] == emp and row[9] not in ("", None) and "Total working hours" in row[7]
        )
        data.append([
            emp, entry["name"], "", "", "", "", "", "Total Hours in Period", f"{total_hours_period:.2f}", f"{total_ot:.2f}"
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
