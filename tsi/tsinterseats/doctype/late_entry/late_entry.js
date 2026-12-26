// Copyright (c) 2023, Abdulla P I and contributors
// For license information, please see license.txt

frappe.ui.form.on('Late Entry', {
	onload(frm) {
		// Clear date prefilled from list filters / route options so a stale
		// date is never carried into a new application
		if (frm.is_new() && frappe.route_options && 'permission_date' in frappe.route_options) {
			frm.set_value('permission_date', null);
			delete frappe.route_options.permission_date;
		}
	},
});
