
frappe.pages['sims-cart'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('SIMS Cart Requisition'),
		single_column: true
	});
	wrapper.sims_cart = new sims.CartPage(page, wrapper);
};

sims = window.sims || {};

sims.CartPage = class CartPage {
	constructor(page, wrapper) {
		this.page = page;
		this.wrapper = $(wrapper).find('.layout-main-section');
		this.cart = [];
		this.make();
		this.load_catalog();
		this.load_my_requests();
	}

	make() {
		this.wrapper.html(`
			<div class="sims-cart-app">
				<div class="sims-toolbar row">
					<div class="col-sm-6">
						<input type="text" class="form-control sims-search" placeholder="${__('Search catalog...')}">
					</div>
					<div class="col-sm-6 text-right">
						<button class="btn btn-primary btn-sm sims-checkout">${__('Checkout')}</button>
						<button class="btn btn-default btn-sm sims-refresh">${__('Refresh')}</button>
					</div>
				</div>
				<div class="row" style="margin-top:15px;">
					<div class="col-md-8">
						<h5>${__('Item Catalog')}</h5>
						<div class="sims-catalog"></div>
					</div>
					<div class="col-md-4">
						<h5>${__('Cart')} (<span class="sims-cart-count">0</span>)</h5>
						<div class="sims-cart-lines"></div>
						<hr>
						<div class="form-group">
							<label>${__('Authority (offline)')}</label>
							<textarea class="form-control sims-authority" rows="2"></textarea>
						</div>
						<div class="form-group">
							<label>${__('Purpose')}</label>
							<textarea class="form-control sims-purpose" rows="2"></textarea>
						</div>
						<hr>
						<h5>${__('My Requisitions')}</h5>
						<div class="sims-my-req"></div>
					</div>
				</div>
			</div>
		`);
		this.wrapper.on('click', '.sims-refresh', () => {
			this.load_catalog();
			this.load_my_requests();
		});
		this.wrapper.on('input', '.sims-search', frappe.utils.debounce(() => this.load_catalog(), 400));
		this.wrapper.on('click', '.sims-add', (e) => {
			// Use attr() not data() — jQuery data() mangles IDs like 2026.12.03.000001
			const code = $(e.currentTarget).attr('data-item-code');
			this.add_to_cart(code);
		});
		this.wrapper.on('click', '.sims-remove', (e) => {
			const code = $(e.currentTarget).attr('data-item-code');
			this.cart = this.cart.filter(r => r.item_code !== code);
			this.render_cart();
		});
		this.wrapper.on('change', '.sims-qty', (e) => {
			const code = $(e.currentTarget).attr('data-item-code');
			const qty = parseFloat($(e.currentTarget).val() || 0);
			const row = this.cart.find(r => r.item_code === code);
			if (row) row.qty = qty;
		});
		this.wrapper.on('click', '.sims-checkout', () => this.checkout());
	}

	load_catalog() {
		const search = this.wrapper.find('.sims-search').val();
		frappe.call({
			method: 'sims.api.cart.get_catalog',
			args: { search },
			freeze: true,
			callback: (r) => {
				this.items = r.message || [];
				this.render_catalog();
			},
			error: () => {
				frappe.msgprint({
					title: __('Catalog error'),
					indicator: 'red',
					message: __('Could not load items. Check that your user has Role Profile <b>SIMS Client</b> and that stock Items exist.')
				});
			}
		});
	}

	render_catalog() {
		const html = (this.items || []).map(item => {
			const code = item.item_code || item.name;
			return `
			<div class="sims-item-card">
				<div class="sims-item-img">${item.image ? `<img src="${item.image}">` : ''}</div>
				<div class="sims-item-body">
					<div class="sims-item-title">${frappe.utils.escape_html(item.item_name || code)}</div>
					<div class="text-muted small">${frappe.utils.escape_html(code)}
						${item.custom_part_number ? ' | ' + frappe.utils.escape_html(item.custom_part_number) : ''}
					</div>
					<div class="small">${__('Avail (all warehouses)')}: <b>${item.available_qty}</b> ${frappe.utils.escape_html(item.stock_uom || '')}
						${item.is_low_stock ? ' <span class="indicator-pill red">' + __('Low Stock') + '</span>' : ''}
					</div>
					<div class="small">${__('Unit Value')}: ${format_currency(item.valuation_rate || 0)}</div>
					<button class="btn btn-xs btn-primary sims-add" type="button" data-item-code="${frappe.utils.escape_html(code)}">${__('Add')}</button>
				</div>
			</div>`;
		}).join('') || `<div class="text-muted">${__('No items found. Create stock Items first (Maintain Stock checked).')}</div>`;
		this.wrapper.find('.sims-catalog').html(html);
	}

	add_to_cart(item_code) {
		if (!item_code) {
			frappe.show_alert({ message: __('Missing item code'), indicator: 'red' });
			return;
		}
		const item = (this.items || []).find(i => i.item_code === item_code || i.name === item_code);
		if (!item) {
			frappe.show_alert({ message: __('Item not found in catalog'), indicator: 'orange' });
			return;
		}
		const code = item.item_code || item.name;
		let row = this.cart.find(r => r.item_code === code);
		if (row) row.qty += 1;
		else this.cart.push({
			item_code: code,
			item_name: item.item_name,
			qty: 1,
			uom: item.stock_uom,
			rate: item.valuation_rate
		});
		if (this.cart.length > 40) {
			frappe.msgprint(__('Maximum 40 lines allowed.'));
			this.cart = this.cart.slice(0, 40);
		}
		this.render_cart();
		frappe.show_alert({ message: __('Added {0}', [item.item_name || code]), indicator: 'green' });
	}

	render_cart() {
		this.wrapper.find('.sims-cart-count').text(this.cart.length);
		const html = this.cart.map(r => `
			<div class="sims-cart-row">
				<div><b>${frappe.utils.escape_html(r.item_code)}</b><br><span class="small">${frappe.utils.escape_html(r.item_name || '')}</span></div>
				<input type="number" min="0.01" step="1" class="form-control sims-qty" data-item-code="${frappe.utils.escape_html(r.item_code)}" value="${r.qty}">
				<button class="btn btn-xs btn-danger sims-remove" type="button" data-item-code="${frappe.utils.escape_html(r.item_code)}">×</button>
			</div>
		`).join('') || `<div class="text-muted">${__('Cart is empty')}</div>`;
		this.wrapper.find('.sims-cart-lines').html(html);
	}

	checkout() {
		if (!this.cart.length) {
			frappe.msgprint(__('Cart is empty'));
			return;
		}
		frappe.call({
			method: 'sims.api.cart.checkout',
			args: {
				items: this.cart,
				authority: this.wrapper.find('.sims-authority').val(),
				purpose: this.wrapper.find('.sims-purpose').val()
			},
			freeze: true,
			freeze_message: __('Submitting requisition...'),
			callback: (r) => {
				const msg = r.message || {};
				frappe.show_alert({message: __('Created {0}', [msg.name]), indicator: 'green'});
				this.cart = [];
				this.render_cart();
				this.load_my_requests();
				if (msg.name) {
					frappe.set_route('Form', 'Material Request', msg.name);
				}
			}
		});
	}

	load_my_requests() {
		frappe.call({
			method: 'sims.api.cart.my_requisitions',
			callback: (r) => {
				const rows = r.message || [];
				const html = rows.map(row => `
					<div class="sims-req-row">
						<a href="/app/material-request/${encodeURIComponent(row.name)}"><b>${frappe.utils.escape_html(row.name)}</b></a>
						<div class="small">${frappe.utils.escape_html(row.custom_sims_status || '')}
							| ${frappe.utils.escape_html(row.custom_validity_status || '')}
						</div>
					</div>
				`).join('') || `<div class="text-muted">${__('No requisitions yet')}</div>`;
				this.wrapper.find('.sims-my-req').html(html);
			}
		});
	}
};
