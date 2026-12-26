# Copyright (c) 2023, Abdulla P I and contributors
# For license information, please see license.txt

import frappe
from frappe import _, msgprint
from urllib.request import ftpwrapper
from frappe.model.document import Document
from frappe.utils import get_first_day, get_last_day, format_datetime,get_url_to_form,today,flt
from frappe.utils import time_diff
from dateutil.relativedelta import relativedelta
from datetime import datetime
from tsi.mark_attendance import attendance_sync_allowed, enqueue_attendance_resync
class LateEntry(Document):
    def validate(self):
        # error will be thrown when permission hours exceeds 60 minutes
        if flt(self.late) > 60:
            frappe.throw("Permission Time exceeded 60 minutes")
        total = 0
        count=0
        if isinstance(self.permission_date, str):
            self.permission_date = datetime.strptime(self.permission_date, "%Y-%m-%d").date()
        month_start = get_first_day(self.permission_date)
        month_end = get_last_day(self.permission_date)
        late_permission = frappe.db.get_all('Late Entry',{'employee':self.employee,'docstatus':['!=',2],"permission_date": ('between',(month_start,month_end))},['*'])
        for late in late_permission:
            count+=1
            total+=late.late
        early_permission = frappe.db.get_all('Early Out',{'employee':self.employee,'docstatus':['!=',2],"permission_date": ('between',(month_start,month_end))},['*'])
        for early in early_permission:
            count+=1
            total+=early.out
        # check early out and other late entry applications, error will be thrown when the sum of permission time is greater than 60  	
        if total > 60:
            frappe.throw("Permission Time exceeded 60 minutes")
        # maximum of 2 applications is allowed for late and early applications (each 1)
        if count > 2:
            frappe.throw("Only two Permissions are allowed in a month.Kindly apply for Half Day Leave")

    def on_submit(self):
        if not attendance_sync_allowed(self):
            return
        att_name = self.attendance or frappe.db.exists("Attendance", {
            "employee": self.employee,
            "attendance_date": self.permission_date,
            "docstatus": ["!=", 2],
        })
        if att_name:
            frappe.db.set_value("Attendance", att_name, 'late_entry', 1)
            frappe.db.set_value("Attendance", att_name, 'late_entry_application', self.name)
        # reconcile flags/hours/status promptly, and create + link the
        # attendance row if it does not exist yet
        enqueue_attendance_resync(self.employee, self.permission_date, self.permission_date)
    def on_cancel(self):
        att_name = self.attendance or frappe.db.exists("Attendance", {
            "employee": self.employee,
            "attendance_date": self.permission_date,
            "docstatus": ["!=", 2],
        })
        if att_name:
            frappe.db.set_value("Attendance", att_name, 'late_entry', 0)
            frappe.db.set_value("Attendance", att_name, 'late_entry_hours', "00:00:00")
            frappe.db.set_value("Attendance", att_name, 'late_entry_application', '')
        enqueue_attendance_resync(self.employee, self.permission_date, self.permission_date)


@frappe.whitelist()
def time_difference(in_time_value,corrected_in_time):   
    value = time_diff(in_time_value,corrected_in_time)
    val = value.total_seconds() / 60
    return val

@frappe.whitelist()
def calculate_overall_late_time(employee,late):
    # method calculate the actual and late entry time based on the shift
    data = []
    total = 0
    avaliable_time=0
    month_start = get_first_day(today())
    month_end = get_last_day(today())
    late_permission = frappe.db.get_all('Late Entry',{'employee':employee,'docstatus':['!=',2],"permission_date": ('between',(month_start,month_end))},['*'])
    for late in late_permission:
        total_per_time = frappe.db.get_value('Late Entry',late.name,['late'])
        data.append(int(total_per_time))
    early_permission = frappe.db.get_all('Early Out',{'employee':employee,'docstatus':['!=',2],"permission_date": ('between',(month_start,month_end))},['*'])
    for early in early_permission:
        total_time = frappe.db.get_value('Early Out',early.name,['out'])
        data.append(int(total_time))
        
    total = sum(map(int, [i for i in data if i]))
    total_hours = total
    avaliable_time=60-total
    return total_hours,avaliable_time


@frappe.whitelist()
def in_time(attendance_name):
    value=frappe.db.get_value("Attendance",{"name":attendance_name},['in_time'])
    return value

@frappe.whitelist()
def date_validation(date):
    dayss = today() <date
    return dayss

@frappe.whitelist()
def late(doc, method):
    # Attendance before_insert hook: link an approved Late Entry for this
    # employee+date to the newly created Attendance, so mark_late_early
    # treats it as a sanctioned late arrival instead of an auto Half Day.
    late_entry = frappe.db.get_value(
        "Late Entry",
        {
            "employee": doc.employee,
            "permission_date": doc.attendance_date,
            "docstatus": 1,
            "workflow_state": "Approved",
        },
        "name",
    )
    if late_entry:
        doc.late_entry_application = late_entry
