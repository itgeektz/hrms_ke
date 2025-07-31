import frappe
from frappe import _
from frappe.utils import getdate, flt


def execute(filters=None):
    if not filters:
        filters = {}

    columns = get_columns()
    data = get_data(filters)

    return columns, data


def get_columns():
    return [
        {"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 100},
        {"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 140},
        {"label": _("PIN"), "fieldname": "kra_pin", "fieldtype": "Data", "width": 120},
        {"label": _("Month"), "fieldname": "month", "fieldtype": "Data", "width": 80},
        {"label": _("Gross Pay"), "fieldname": "gross_pay", "fieldtype": "Currency", "width": 110},
        {"label": _("PAYE Tax"), "fieldname": "income_tax", "fieldtype": "Currency", "width": 110},
        {"label": _("Total Deductions"), "fieldname": "total_deduction", "fieldtype": "Currency", "width": 110},
        {"label": _("Net Pay"), "fieldname": "net_pay", "fieldtype": "Currency", "width": 110},
    ]

def get_salary_slips(filters):
    return frappe.get_all(
        "Salary Slip",
        filters={
            "employee": filters.get("employee"),
            "company": filters.get("company"),
            "start_date": ["between", [filters.get("from_date"), filters.get("to_date")]],
            "docstatus": 1
        },
        fields=[
            "name", "employee", "employee_name", "start_date", "end_date",
            "gross_pay", "net_pay", "total_deduction", "company"
        ],
        order_by="start_date asc"
    )

def get_data(filters):
    salary_slips = get_salary_slips(filters)

    data = []
    for slip in salary_slips:
        slip_doc = frappe.get_doc("Salary Slip", slip.name)

        income_tax = 0
        for ded in slip_doc.deductions:
            if ded.salary_component.lower() in ["payee", "income tax"]:
                income_tax += flt(ded.amount)

        data.append({
            "employee": slip_doc.employee,
            "employee_name": slip_doc.employee_name,
            "kra_pin": frappe.db.get_value("Employee", slip_doc.employee, "kra_pin"),
            "month": getdate(slip_doc.start_date).strftime('%b'),
            "gross_pay": slip_doc.gross_pay,
            "income_tax": income_tax,
            "total_deduction": slip_doc.total_deduction,
            "net_pay": slip_doc.net_pay,
        })

    return data
