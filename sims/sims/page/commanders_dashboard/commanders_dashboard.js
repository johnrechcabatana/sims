
frappe.pages['commanders-dashboard'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Commander Dashboard'),
		single_column: true
	});
	wrapper.cmd_dash = new sims.CommanderDashboard(page, wrapper);
};

sims = window.sims || {};

sims.CommanderDashboard = class CommanderDashboard {
	constructor(page, wrapper) {
		this.page = page;
		this.wrapper = $(wrapper).find('.layout-main-section');
		this.make();
		this.refresh();
	}

	make() {
		this.wrapper.html(`
			<div class="sims-commander">
				<div class="text-right"><button class="btn btn-default btn-sm sims-refresh">${__('Refresh')}</button></div>
				<div class="sims-kpi-row"></div>
				<div class="row" style="margin-top:20px;">
					<div class="col-md-6"><h5>${__('Open Requisitions (FIFO)')}</h5><div class="sims-open-req"></div></div>
					<div class="col-md-6"><h5>${__('Low Stock')}</h5><div class="sims-low"></div></div>
				</div>
			</div>
		`);
		this.wrapper.on('click', '.sims-refresh', () => this.refresh());
	}

	refresh() {
		frappe.call({
			method: 'sims.api.inventory.get_inventory_summary',
			callback: (r) => {
				const s = r.message || {};
				this.wrapper.find('.sims-kpi-row').html(`
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Inventory Value')}</div><div class="sims-kpi-value">${format_currency(s.inventory_value || 0)}</div></div>
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Items')}</div><div class="sims-kpi-value">${s.total_items || 0}</div></div>
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Low Stock')}</div><div class="sims-kpi-value">${s.low_stock || 0}</div></div>
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Open Requests')}</div><div class="sims-kpi-value">${s.open_requisitions || 0}</div></div>
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Near Expiry')}</div><div class="sims-kpi-value">${s.near_expiry || 0}</div></div>
					<div class="sims-kpi"><div class="sims-kpi-label">${__('Released')}</div><div class="sims-kpi-value">${s.released || 0}</div></div>
				`);
			}
		});
		frappe.call({
			method: 'sims.api.issue.get_queue',
			callback: (r) => {
				// Commander may lack SG role — fallback to list
			},
			error: () => {}
		});
		frappe.call({
			method: 'frappe.client.get_list',
			args: {
				doctype: 'Material Request',
				filters: {docstatus: 1, custom_sims_status: ['in', ['Submitted', 'Ready for Withdrawal']]},
				fields: ['name', 'custom_client', 'custom_validity_status', 'custom_sims_status', 'creation'],
				order_by: 'creation asc',
				limit_page_length: 20
			},
			callback: (r) => {
				const rows = r.message || [];
				this.wrapper.find('.sims-open-req').html(rows.map(row => `
					<div class="sims-req-row">
						<a href="/app/material-request/${encodeURIComponent(row.name)}">${frappe.utils.escape_html(row.name)}</a>
						<span class="small text-muted"> — ${frappe.utils.escape_html(row.custom_client || '')} | ${frappe.utils.escape_html(row.custom_validity_status || '')}</span>
					</div>
				`).join('') || `<div class="text-muted">${__('None')}</div>`);
			}
		});
		frappe.call({
			method: 'sims.api.inventory.get_low_stock_items',
			args: {limit: 20},
			callback: (r) => {
				const rows = r.message || [];
				this.wrapper.find('.sims-low').html(rows.map(row => `
					<div class="sims-req-row"><b>${frappe.utils.escape_html(row.item_code)}</b> — ${row.actual_qty} / ${row.minimum_stock}</div>
				`).join('') || `<div class="text-muted">${__('None')}</div>`);
			}
		});
	}
};
