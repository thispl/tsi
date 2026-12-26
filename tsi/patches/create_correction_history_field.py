import frappe


def execute():
    if frappe.db.exists("Custom Field", {"dt": "Attendance", "fieldname": "correction_history"}):
        return
    frappe.get_doc({
        "doctype": "Custom Field",
        "dt": "Attendance",
        "fieldname": "correction_history",
        "fieldtype": "Table",
        "label": "Correction History",
        "options": "Attendance Correction Log",
        "insert_after": "manually_corrected",
        "read_only": 1,
        "no_copy": 1,
    }).insert(ignore_permissions=True)
