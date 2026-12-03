frappe.pages['sg-import-items'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Import Items'),
		single_column: true
	});
	wrapper.sg_import_items = new sims.SGImportItemsPage(page, wrapper);
};

sims = window.sims || {};

sims.SGImportItemsPage = class SGImportItemsPage {
	constructor(page, wrapper) {
		this.page = page;
		this.wrapper = $(wrapper).find('.layout-main-section');
		this.file_url = null;
		this.csv_text = null;
		this.make();
	}

	make() {
		this.wrapper.html(`
			<div class="sims-import-app">
				<div class="sims-panel" style="margin-bottom:14px;">
					<h4 style="margin-top:0;">${__('Import Items from Excel / CSV')}</h4>
					<p class="text-muted" style="margin-bottom:10px;">
						${__('Use this when you have many items to add. Download the template, fill it in Excel, save as CSV, then upload here.')}
					</p>
					<ol style="padding-left:18px;margin-bottom:12px;">
						<li>${__('Click')} <b>${__('Download Template')}</b></li>
						<li>${__('Open the file in Excel and fill one item per row')}</li>
						<li>${__('Save / Export as CSV (Comma Separated Values)')}</li>
						<li>${__('Upload the CSV, Preview, then Import')}</li>
					</ol>
					<div class="sims-import-actions" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
						<button class="btn btn-default sims-download-template">${__('Download Template')}</button>
						<label class="btn btn-primary" style="margin:0;">
							${__('Choose CSV File')}
							<input type="file" accept=".csv,text/csv" class="sims-file-input" style="display:none;">
						</label>
						<span class="sims-file-name text-muted">${__('No file selected')}</span>
					</div>
					<div style="margin-top:12px;">
						<label style="font-weight:normal;">
							<input type="checkbox" class="sims-update-existing">
							${__('Update existing items if FSN / Part Number already exists')}
						</label>
					</div>
					<div style="margin-top:12px;display:flex;gap:8px;">
						<button class="btn btn-default sims-preview" disabled>${__('Preview')}</button>
						<button class="btn btn-primary sims-import" disabled>${__('Import Items')}</button>
					</div>
				</div>

				<div class="sims-panel sims-help" style="margin-bottom:14px;">
					<h5 style="margin-top:0;">${__('Column guide')}</h5>
					<div class="alert alert-info" style="margin-bottom:10px;">
						<b>${__('Item ID')}</b>: ${__('auto-generated as')} <code>YYYY.MM.DD.######</code>
						${__('(example: 2026.12.03.000001). Do not use SKU text as the Item ID.')}
					</div>
					<div class="small">
						<b>item_name</b> — ${__('required, display name / nomenclature')}<br>
						<b>item_group</b> — ${__('optional, default Products')}<br>
						<b>stock_uom</b> — ${__('optional, default Nos')}<br>
						<b>valuation_rate</b> — ${__('optional unit value / price')}<br>
						<b>custom_part_number</b> — ${__('FSN / NSN / Assigned Code (put old SKU text here)')}<br>
						<b>custom_condition</b> — New / Used / Serviceable / Non-Serviceable / Expired<br>
						<b>custom_source</b> — Local / Foreign<br>
						<b>custom_minimum_stock</b> — ${__('low-stock alert quantity')}<br>
						<b>opening_qty</b> — ${__('optional; posts stock in if greater than 0')}<br>
						<b>warehouse</b> — ${__('optional; uses SIMS Settings Import Opening Warehouse if blank')}
					</div>
				</div>

				<div class="sims-preview-box"></div>
				<div class="sims-result-box" style="margin-top:12px;"></div>
			</div>
		`);

		this.wrapper.on('click', '.sims-download-template', () => this.download_template());
		this.wrapper.on('change', '.sims-file-input', (e) => this.on_file(e));
		this.wrapper.on('click', '.sims-preview', () => this.preview());
		this.wrapper.on('click', '.sims-import', () => this.do_import());
	}

	set_busy(busy) {
		this.wrapper.find('button, input, label.btn').prop('disabled', !!busy);
		if (!busy) {
			const ready = !!(this.csv_text || this.file_url);
			this.wrapper.find('.sims-preview, .sims-import').prop('disabled', !ready);
		}
	}

	download_template() {
		frappe.call({
			method: 'sims.api.item_import.download_template',
			freeze: true,
			freeze_message: __('Preparing template...'),
			callback: (r) => {
				const msg = r.message || {};
				const blob = new Blob([msg.content || ''], { type: 'text/csv;charset=utf-8;' });
				const url = URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = msg.filename || 'sims_item_import_template.csv';
				document.body.appendChild(a);
				a.click();
				document.body.removeChild(a);
				URL.revokeObjectURL(url);
				frappe.show_alert({ message: __('Template downloaded'), indicator: 'green' });
			}
		});
	}

	on_file(e) {
		const file = e.target.files && e.target.files[0];
		this.csv_text = null;
		this.file_url = null;
		this.wrapper.find('.sims-preview-box, .sims-result-box').empty();
		if (!file) {
			this.wrapper.find('.sims-file-name').text(__('No file selected'));
			this.wrapper.find('.sims-preview, .sims-import').prop('disabled', true);
			return;
		}
		this.wrapper.find('.sims-file-name').text(file.name);
		const reader = new FileReader();
		reader.onload = () => {
			this.csv_text = reader.result;
			this.wrapper.find('.sims-preview, .sims-import').prop('disabled', false);
		};
		reader.onerror = () => {
			frappe.msgprint(__('Could not read the file. Please try again.'));
		};
		reader.readAsText(file);
	}

	preview() {
		if (!this.csv_text) {
			frappe.msgprint(__('Please choose a CSV file first.'));
			return;
		}
		this.set_busy(true);
		frappe.call({
			method: 'sims.api.item_import.preview_import',
			args: { content: this.csv_text },
			callback: (r) => {
				this.set_busy(false);
				this.render_preview(r.message || {});
			},
			error: () => this.set_busy(false)
		});
	}

	render_preview(data) {
		const rows = data.rows || [];
		const errors = data.errors || [];
		let html = `
			<div class="sims-panel">
				<h5 style="margin-top:0;">${__('Preview')}</h5>
				<p class="small">
					${__('Rows')}: <b>${data.total_rows || 0}</b> ·
					${__('New')}: <b>${data.new_count || 0}</b> ·
					${__('Already exist')}: <b>${data.existing_count || 0}</b>
				</p>
		`;
		if (errors.length) {
			html += `<div class="alert alert-warning">${errors.map(e => frappe.utils.escape_html(e)).join('<br>')}</div>`;
		}
		if (!rows.length) {
			html += `<div class="text-muted">${__('No valid rows found.')}</div></div>`;
			this.wrapper.find('.sims-preview-box').html(html);
			return;
		}
		html += `
			<div style="overflow:auto;max-height:360px;">
			<table class="table table-bordered table-condensed" style="margin:0;font-size:12px;">
				<thead>
					<tr>
						<th>${__('Line')}</th>
						<th>${__('Item ID')}</th>
						<th>${__('Item Name')}</th>
						<th>${__('FSN / Part')}</th>
						<th>${__('Group')}</th>
						<th>${__('Unit Value')}</th>
						<th>${__('Opening Qty')}</th>
						<th>${__('Status')}</th>
					</tr>
				</thead>
				<tbody>
					${rows.map(row => `
						<tr>
							<td>${row.line}</td>
							<td>${frappe.utils.escape_html(row.assigned_id || row.item_code || __('(auto)'))}</td>
							<td>${frappe.utils.escape_html(row.item_name || '')}</td>
							<td>${frappe.utils.escape_html(row.custom_part_number || '')}</td>
							<td>${frappe.utils.escape_html(row.item_group || '')}</td>
							<td>${format_currency(row.valuation_rate || 0)}</td>
							<td>${row.opening_qty || 0}</td>
							<td>${row.exists ? __('Exists') : __('New')}</td>
						</tr>
					`).join('')}
				</tbody>
			</table>
			</div>
			</div>
		`;
		this.wrapper.find('.sims-preview-box').html(html);
	}

	do_import() {
		if (!this.csv_text) {
			frappe.msgprint(__('Please choose a CSV file first.'));
			return;
		}
		const update_existing = this.wrapper.find('.sims-update-existing').is(':checked') ? 1 : 0;
		frappe.confirm(
			__('Import items now? This will create new items from your CSV.'),
			() => {
				this.set_busy(true);
				frappe.call({
					method: 'sims.api.item_import.import_items',
					args: {
						content: this.csv_text,
						update_existing
					},
					freeze: true,
					freeze_message: __('Importing items...'),
					callback: (r) => {
						this.set_busy(false);
						this.render_result(r.message || {});
					},
					error: () => this.set_busy(false)
				});
			}
		);
	}

	render_result(data) {
		const s = data.summary || {};
		const errors = data.errors || [];
		let html = `
			<div class="sims-panel">
				<h5 style="margin-top:0;">${__('Import result')}</h5>
				<p>
					${__('Created')}: <b>${s.created || 0}</b> ·
					${__('Updated')}: <b>${s.updated || 0}</b> ·
					${__('Skipped')}: <b>${s.skipped || 0}</b> ·
					${__('Opening stock entries')}: <b>${s.stock_entries || 0}</b>
				</p>
		`;
		if ((data.created || []).length) {
			html += `<div class="small"><b>${__('Created')}:</b> ${data.created.map(c => frappe.utils.escape_html(c)).join(', ')}</div>`;
		}
		if ((data.updated || []).length) {
			html += `<div class="small"><b>${__('Updated')}:</b> ${data.updated.map(c => frappe.utils.escape_html(c)).join(', ')}</div>`;
		}
		if ((data.skipped || []).length) {
			html += `<div class="small text-muted"><b>${__('Skipped (already exist)')}:</b> ${data.skipped.map(c => frappe.utils.escape_html(c)).join(', ')}</div>`;
		}
		if (errors.length) {
			html += `<div class="alert alert-warning" style="margin-top:10px;">${errors.map(e => frappe.utils.escape_html(e)).join('<br>')}</div>`;
		}
		html += `
			<div style="margin-top:10px;">
				<a class="btn btn-default btn-sm" href="/app/item">${__('Open Item List')}</a>
			</div>
			</div>
		`;
		this.wrapper.find('.sims-result-box').html(html);
		frappe.show_alert({
			message: __('Import finished: {0} created', [s.created || 0]),
			indicator: (s.errors || 0) ? 'orange' : 'green'
		});
	}
};
