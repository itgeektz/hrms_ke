import frappe
from frappe import _
from frappe.utils import getdate, flt, formatdate
from frappe.utils import flt



def execute(filters=None):
    if not filters:
        filters = {}

    columns = get_columns()
    data = get_data(filters)

    return columns, data


def get_columns():
    return [
        {"label": _("Month"), "fieldname": "month", "fieldtype": "Data", "width": 80},
        {"label": _("Basic Salary (A)"), "fieldname": "basic_salary", "fieldtype": "Currency", "width": 120},
        {"label": _("Benefits - Non-Cash (B)"), "fieldname": "non_cash_benefits", "fieldtype": "Currency", "width": 120},
        {"label": _("Value of Quarters (C)"), "fieldname": "value_of_quarters", "fieldtype": "Currency", "width": 120},
        {"label": _("Gross Pay (D)"), "fieldname": "gross_pay", "fieldtype": "Currency", "width": 110},
        {"label": _("AHL (E)"), "fieldname": "ahl", "fieldtype": "Currency", "width": 110},
        {"label": _("SHIF (F)"), "fieldname": "shif", "fieldtype": "Currency", "width": 110},
        {"label": _("PRMF (G)"), "fieldname": "prmf", "fieldtype": "Currency", "width": 110},
        {"label": _("Owner Occupied Interest (H)"), "fieldname": "owner_occupied_interest", "fieldtype": "Currency", "width": 110},
        {"label": _("Chargeable Pay (K)"), "fieldname": "chargeable_pay", "fieldtype": "Currency", "width": 110},
        {"label": _("Tax Charged (L)"), "fieldname": "tax_charged", "fieldtype": "Currency", "width": 110},
        {"label": _("Personal Relief (M)"), "fieldname": "personal_relief", "fieldtype": "Currency", "width": 110},
        {"label": _("Insurance Relief (N)"), "fieldname": "insurance_relief", "fieldtype": "Currency", "width": 110},
        {"label": _("PAYE Tax (O)"), "fieldname": "paye", "fieldtype": "Currency", "width": 110},
    ]


def get_data(filters):
    employee = filters.get("employee")
    year = filters.get("year")

    if not (employee and year):
        frappe.throw(_("Please select both Employee and Year"))

    from_date = f"{year}-01-01"
    to_date = f"{year}-12-31"

    salary_slips = frappe.get_all(
        "Salary Slip",
        filters={
            "employee": employee,
            "start_date": ["between", [from_date, to_date]],
            "docstatus": 1
        },
        fields=["name", "start_date", "gross_pay", "total_deduction", "net_pay"],
        order_by="start_date asc"
    )

    monthly_data = []
    for slip in salary_slips:
        slip_doc = frappe.get_doc("Salary Slip", slip.name)

        basic = 0.0
        non_cash = 0.0
        quarters = 0.0
        ahl = 0.0
        shif = 0.0
        prmf = 0.0
        interest = 0.0
        tax = 0.0
        insurance_relief = 0.0

        for comp in slip_doc.earnings:
            if comp.salary_component.lower() == "basic":
                basic += flt(comp.amount)
            elif comp.salary_component.lower() == "non-cash benefit":
                non_cash += flt(comp.amount)
            elif comp.salary_component.lower() == "value of quarters":
                quarters += flt(comp.amount)

        for comp in slip_doc.deductions:
            comp_name = comp.salary_component.lower()
            if comp_name in ["payee"]:
                tax += flt(comp.amount)
            elif "housing levy" in comp_name:
                ahl += flt(comp.amount)
            elif "sha" in comp_name:
                shif += flt(comp.amount)
            elif "prmf" in comp_name:
                prmf += flt(comp.amount)
            elif "interest" in comp_name:
                interest += flt(comp.amount)

        # Standard values
        personal_relief = 2400
        # Assume fixed insurance relief or calculate based on actual components
        insurance_relief = min(5000, tax * 0.15)

        chargeable_pay = slip.gross_pay - (ahl + shif + prmf + interest)
        paye = max(0, tax - personal_relief - insurance_relief)


        monthly_data.append({
            "month": getdate(slip.start_date).strftime('%B'),
            "basic_salary": basic,
            "non_cash_benefits": non_cash,
            "value_of_quarters": quarters,
            "gross_pay": slip.gross_pay,
            "ahl": ahl,
            "shif": shif,
            "prmf": prmf,
            "owner_occupied_interest": interest,
            "chargeable_pay": chargeable_pay,
            "tax_charged": tax,
            "personal_relief": personal_relief,
            "insurance_relief": insurance_relief,
            "paye": paye,
        })

    return monthly_data
