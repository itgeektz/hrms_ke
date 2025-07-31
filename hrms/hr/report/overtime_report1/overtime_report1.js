frappe.query_reports["Overtime Report1"] = {
    "filters": [
                {
            "fieldname": "from_date",
            "label": "From Date",
            "fieldtype": "Date",
            "default": frappe.datetime.month_start(),
            "reqd": 0   
        },
        {
            "fieldname": "to_date",
            "label": "To Date",
            "fieldtype": "Date",
            "default": frappe.datetime.month_end(),
            "reqd": 0   
        },
        {
            "fieldname": "employee",
            "label": "Employee",
            "fieldtype": "Link",
            "options": "Employee"
        },
        {
            "fieldname": "shift_type",
            "label": "Shift Type",
            "fieldtype": "Link",
            "options": "Shift Type"
        },
        {
            "fieldname": "remarks",
            "label": "Remarks",
            "fieldtype": "Data"
        },
        {
            "fieldname": "min_total_hours",
            "label": "Min Total Working Hours",
            "fieldtype": "Float"
        },
        {
            "fieldname": "max_total_hours",
            "label": "Max Total Working Hours",
            "fieldtype": "Float"
        },
        {
            "fieldname": "min_overtime",
            "label": "Min Overtime",
            "fieldtype": "Float"
        },
        {
            "fieldname": "max_overtime",
            "label": "Max Overtime",
            "fieldtype": "Float"
        },
        {
            "fieldname": "duration_filter",
            "label": "Minimum Punch Duration (hrs)",
            "fieldtype": "Float"
        }
    ]
}
