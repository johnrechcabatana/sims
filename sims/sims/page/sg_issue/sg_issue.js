
frappe.pages['sg-issue'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Supply Group Issue Desk'),
		single_column: true
	});
	wrapper.sg_issue = new sims.SGIssuePage(page, wrapper);
};

sims = window.sims || {};

sims.SGIssuePage = class SGIssuePage {
	constructor(page, wrapper) {
		this.page = page;
		this.wrapper = $(wrapper).find('.layout-main-section');
		this.current = null;
		this.make();
		this.load_queue();
		this.load_low_stock();
	}

	make() {
		this.wrapper.html(`
			<div class="sims-sg-app">
				<div class="row">
					<div class="col-md-4">
						<h5>${__('FIFO Queue')}</h5>
						<button class="btn btn-default btn-xs sims-refresh-queue">${__('Refresh')}</button>
						<div class="sims-queue" style="margin-top:8px;"></div>
						<hr>
						<h5>${__('Low Stock')}</h5>
						<div class="sims-low-stock"></div>
					</div>
					<div class="col-md-8">
						<div class="sims-toolbar input-group">
							<input type="text" class="form-control sims-serial" placeholder="${__('Enter / scan unified serial number')}">
							<span class="input-group-btn">
								<button class="btn btn-primary sims-retrieve">${__('Retrieve')}</button>
							</span>
						</div>
						<div class="sims-retrieved" style="margin-top:15px;"></div>
					</div>
				</div>
			</div>
		`);
		this.wrapper.on('click', '.sims-refresh-queue', () => {
			this.load_queue();
			this.load_low_stock();
		});
		this.wrapper.on('click', '.sims-retrieve', () => this.retrieve());
		this.wrapper.on('click', '.sims-queue-item', (e) => {
			const name = $(e.currentTarget).data('name');
			this.wrapper.find('.sims-serial').val(name);
			this.retrieve();
		});
		this.wrapper.on('click', '.sims-issue', () => this.issue());
	}

	load_queue() {
		frappe.call({
			method: 'sims.api.issue.get_queue',
			callback: (r) => {
				const rows = r.message || [];
				const html = rows.map(row => `
					<div class="sims-queue-item" data-name="${frappe.utils.escape_html(row.name)}" style="cursor:pointer;padding:8px;border-bottom:1px solid #eee;">
						<b>${frappe.utils.escape_html(row.name)}</b>
						<div class="small text-muted">${frappe.utils.escape_html(row.custom_client || '')} | ${frappe.utils.escape_html(row.custom_validity_status || '')}</div>
					</div>
				`).join('') || `<div class="text-muted">${__('No open requisitions')}</div>`;
				this.wrapper.find('.sims-queue').html(html);
			}
		});
	}

	load_low_stock() {
		frappe.call({
			method: 'sims.api.inventory.get_low_stock_items',
			args: {limit: 20},
			callback: (r) => {
				const rows = r.message || [];
				const html = rows.map(row => `
					<div class="small" style="padding:4px 0;border-bottom:1px solid #f0f0f0;">
						<b>${frappe.utils.escape_html(row.item_code)}</b> — ${row.actual_qty} / min ${row.minimum_stock}
					</div>
				`).join('') || `<div class="text-muted small">${__('No low-stock items')}</div>`;
				this.wrapper.find('.sims-low-stock').html(html);
			}
		});
	}

	retrieve() {
		const serial = this.wrapper.find('.sims-serial').val();
		frappe.call({
			method: 'sims.api.issue.retrieve_requisition',
			args: { serial },
			freeze: true,
			callback: (r) => {
				this.current = r.message;
				this.render_retrieved();
			}
		});
	}

	render_retrieved() {
		const doc = this.current;
		if (!doc) return;
		const rows = (doc.items || []).map(item => `
			<tr>
				<td>${frappe.utils.escape_html(item.item_code)}</td>
				<td>${frappe.utils.escape_html(item.item_name || '')}</td>
				<td>${item.qty}</td>
				<td>${item.available_qty}</td>
				<td>${frappe.utils.escape_html(item.stock_available)}</td>
				<td><input type="number" class="form-control sims-issue-qty" data-item="${frappe.utils.escape_html(item.item_code)}" value="${item.qty}" min="0" step="1"></td>
			</tr>
		`).join('');
		this.wrapper.find('.sims-retrieved').html(`
			<div class="sims-panel">
				<h4>${frappe.utils.escape_html(doc.name)}</h4>
				<div>${__('Client')}: <b>${frappe.utils.escape_html(doc.custom_client || '')}</b>
					| ${__('Unit')}: ${frappe.utils.escape_html(doc.custom_client_unit || '')}
					| ${__('Status')}: ${frappe.utils.escape_html(doc.custom_sims_status || '')}
					| ${__('Validity')}: ${frappe.utils.escape_html(doc.custom_validity_status || '')}
				</div>
				<div class="text-muted small" style="margin:8px 0;">
					${__('Checkout is not approval. Confirm offline authorization before issuing.')}
				</div>
				<table class="table table-bordered table-condensed">
					<thead><tr>
						<th>${__('SKU')}</th><th>${__('Description')}</th><th>${__('Req Qty')}</th>
						<th>${__('Avail')}</th><th>${__('Stock')}</th><th>${__('Issue Qty')}</th>
					</tr></thead>
					<tbody>${rows}</tbody>
				</table>
				<label><input type="checkbox" class="sims-auth-check"> ${__('Offline authorization verified')}</label>
				<div style="margin-top:10px;">
					<button class="btn btn-primary sims-issue">${__('Issue Stock & Print Tally-Out')}</button>
					<a class="btn btn-default" href="/app/material-request/${encodeURIComponent(doc.name)}">${__('Open Requisition')}</a>
				</div>
			</div>
		`);
	}

	issue() {
		if (!this.current) return;
		if (!this.wrapper.find('.sims-auth-check').is(':checked')) {
			frappe.msgprint(__('Confirm offline authorization first.'));
			return;
		}
		const items = [];
		this.wrapper.find('.sims-issue-qty').each(function() {
			items.push({ item_code: $(this).data('item'), qty: parseFloat($(this).val() || 0) });
		});
		frappe.call({
			method: 'sims.api.issue.create_issue',
			args: {
				serial: this.current.name,
				items,
				authority_verified: 1
			},
			freeze: true,
			freeze_message: __('Issuing stock...'),
			callback: (r) => {
				const msg = r.message || {};
				frappe.show_alert({message: __('Issued via {0}', [msg.stock_entry]), indicator: 'green'});
				this.load_queue();
				if (msg.stock_entry) {
					frappe.set_route('Form', 'Stock Entry', msg.stock_entry);
				}
			}
		});
	}
};
