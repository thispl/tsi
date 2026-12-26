import frappe


def execute():
    if frappe.db.exists("Custom Field", {"dt": "Attendance", "fieldname": "manually_corrected"}):
        return
    frappe.get_doc({
        "doctype": "Custom Field",
        "dt": "Attendance",
        "fieldname": "manually_corrected",
        "fieldtype": "Check",
        "label": "Manually Corrected",
        "insert_after": "attendance_regularize",
        "read_only": 0,
        "no_copy": 1,
        "description": "Set when the attendance is corrected manually. The scheduled job will not overwrite manually corrected records.",
    }).insert(ignore_permissions=True)
