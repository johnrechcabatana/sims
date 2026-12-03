
frappe.ui.form.on('Material Request', {
  refresh(frm) {
    if (frm.doc.docstatus === 1) {
      frm.add_custom_button(__('Requisition Attachment'), () => {
        frm.print_doc('SIMS Requisition Attachment');
      }, __('SIMS Prints'));
      frm.add_custom_button(__('RIS'), () => frm.print_doc('SIMS RIS'), __('SIMS Prints'));
      frm.add_custom_button(__('ITR'), () => frm.print_doc('SIMS ITR'), __('SIMS Prints'));
      frm.add_custom_button(__('PTR'), () => frm.print_doc('SIMS PTR'), __('SIMS Prints'));
    }
  }
});
