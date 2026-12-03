
frappe.ui.form.on('Item', {
  setup(frm) {
    // Item ID is never typed by the user
    frm.toggle_display('naming_series', false);
    frm.set_df_property('item_code', 'reqd', 0);
    frm.set_df_property('item_code', 'read_only', 1);
    frm.set_df_property('item_code', 'label', __('Item ID'));
    frm.set_df_property(
      'item_code',
      'description',
      __('Auto-generated on save as YYYY.MM.DD.###### — you do not enter this.')
    );
  },
  refresh(frm) {
    frm.set_df_property('item_code', 'reqd', 0);
    frm.set_df_property('item_code', 'read_only', 1);
    frm.toggle_display('naming_series', false);

    if (frm.doc.custom_minimum_stock) {
      frm.set_df_property(
        'custom_minimum_stock',
        'description',
        __('Persistent low-stock alert when available qty is at or below this value')
      );
    }

    if (frm.is_new()) {
      // Ensure client-side mandatory check does not block Save
      if (frm.fields_dict.item_code) {
        frm.fields_dict.item_code.df.reqd = 0;
        frm.fields_dict.item_code.refresh();
      }
      // Clear any leftover placeholder so server can assign
      if (frm.doc.item_code && !/^\d{4}\.\d{2}\.\d{2}\.\d{6}$/.test(frm.doc.item_code)) {
        frm.set_value('item_code', '');
      }
      frm.dashboard.set_headline_alert(
        __('Item ID is automatic (YYYY.MM.DD.######). Just fill the name and save.'),
        'blue'
      );
    }
  },
  before_save(frm) {
    frm.set_df_property('item_code', 'reqd', 0);
    if (frm.is_new() && frm.doc.item_code && !/^\d{4}\.\d{2}\.\d{2}\.\d{6}$/.test(frm.doc.item_code)) {
      frm.doc.item_code = '';
    }
  }
});
