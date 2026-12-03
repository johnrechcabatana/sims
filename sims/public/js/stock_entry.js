
frappe.ui.form.on('Stock Entry', {
  refresh(frm) {
    if (frm.doc.docstatus === 1 && frm.doc.purpose === 'Material Issue') {
      frm.add_custom_button(__('Tally-Out'), () => {
        frm.print_doc('SIMS Tally-Out');
      }, __('SIMS Prints'));
    }
  },

  purpose(frm) {
    if (frm.doc.purpose === 'Material Issue') {
      (frm.doc.items || []).forEach((row) => {
        frappe.model.set_value(row.doctype, row.name, 'allow_zero_valuation_rate', 1);
      });
    }
  },

  stock_entry_type(frm) {
    if (frm.doc.purpose === 'Material Issue' || frm.doc.stock_entry_type === 'Material Issue') {
      (frm.doc.items || []).forEach((row) => {
        frappe.model.set_value(row.doctype, row.name, 'allow_zero_valuation_rate', 1);
      });
    }
  }
});

frappe.ui.form.on('Stock Entry Detail', {
  items_add(frm, cdt, cdn) {
    if (frm.doc.purpose === 'Material Issue' || frm.doc.stock_entry_type === 'Material Issue') {
      frappe.model.set_value(cdt, cdn, 'allow_zero_valuation_rate', 1);
    }
  },

  item_code(frm, cdt, cdn) {
    if (frm.doc.purpose === 'Material Issue' || frm.doc.stock_entry_type === 'Material Issue') {
      frappe.model.set_value(cdt, cdn, 'allow_zero_valuation_rate', 1);
    }
  }
});
