frappe.ui.form.on("Attendance", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus === 2) return;
		frm.add_custom_button(__("Correct Manually"), () => {
			if (frm.doc.docstatus === 1) {
				open_correction_dialog(frm);
			} else {
				unlock_for_correction(frm);
			}
		});
	},
	before_save(frm) {
		if (frm.__manual_correction) {
			frm.doc.manually_corrected = 1;
		}
	},
});

function unlock_for_correction(frm) {
	frm.__manual_correction = true;
	(frm.meta.fields || []).forEach((df) => {
		if (!frappe.model.no_value_type.includes(df.fieldtype)) {
			frm.set_df_property(df.fieldname, "read_only", 0);
		}
	});
	frm.refresh_fields();
	frappe.show_alert({
		message: __(
			"All fields are now editable. Every change will be saved and its history recorded."
		),
		indicator: "orange",
	});
	frm.$wrapper
		.off("change.tsi_correction")
		.on("change.tsi_correction", "input, textarea, select", () => {
			if (frm.__manual_correction && frm.doc.docstatus === 0) {
				frm.doc.manually_corrected = 1;
				frm.save();
			}
		});
}

function open_correction_dialog(frm) {
	const skip_fields = ["naming_series", "amended_from", "manually_corrected"];
	const fields = (frm.meta.fields || [])
		.filter(
			(df) =>
				!frappe.model.no_value_type.includes(df.fieldtype) &&
				!skip_fields.includes(df.fieldname)
		)
		.map((df) => ({
			label: df.label,
			fieldname: df.fieldname,
			fieldtype: df.fieldtype,
			options: df.options,
			default: frm.doc[df.fieldname],
			reqd: 0,
		}));
	const d = new frappe.ui.Dialog({
		title: __("Manually Correct {0}", [frm.doc.name]),
		fields: fields,
		size: "large",
		primary_action_label: __("Save Correction"),
		primary_action(values) {
			frappe.call({
				method: "tsi.custom.correct_attendance",
				args: {
					attendance: frm.doc.name,
					corrected_values: values,
				},
				freeze: true,
				callback() {
					d.hide();
					frm.reload_doc();
				},
			});
		},
	});
	d.show();
}
