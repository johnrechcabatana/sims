
frappe.ui.form.on('Stock Entry', {
  refresh(frm) {
    if (frm.doc.docstatus === 1 && frm.doc.purpose === 'Material Issue') {
      frm.add_custom_button(__('Tally-Out'), () => {
        frm.print_doc('SIMS Tally-Out');
      }, __('SIMS Prints'));
    }
  }
});
