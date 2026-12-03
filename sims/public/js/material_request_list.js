
frappe.listview_settings['Material Request'] = {
  add_fields: ['custom_sims_status', 'custom_validity_status', 'custom_client'],
  get_indicator: function(doc) {
    const status = doc.custom_sims_status || doc.status;
    const colors = {
      'Draft': 'orange',
      'Submitted': 'blue',
      'Ready for Withdrawal': 'yellow',
      'Released': 'green',
      'Expired': 'red',
      'Cancelled': 'darkgrey'
    };
    return [__(status), colors[status] || 'blue', 'custom_sims_status,=,' + status];
  }
};
