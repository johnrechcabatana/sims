
frappe.listview_settings['Item'] = frappe.listview_settings['Item'] || {};

frappe.listview_settings['Item'].onload = function (listview) {
	const can_import = frappe.user.has_role('Supply Group Operator')
		|| frappe.user.has_role('SIMS Admin')
		|| frappe.user.has_role('System Manager');
	if (!can_import) {
		return;
	}
	listview.page.add_inner_button(__('Import Items (CSV)'), () => {
		frappe.set_route('sg-import-items');
	});
};
