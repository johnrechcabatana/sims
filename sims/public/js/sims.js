// SIMS global desk helpers
frappe.provide("sims");

sims.STATUS_COLORS = {
	Draft: "orange",
	Submitted: "blue",
	"Ready for Withdrawal": "yellow",
	Released: "green",
	Expired: "red",
	Cancelled: "gray",
};

/**
 * On desk load, send the user to their assigned SIMS workspace.
 * Uses bootinfo.sims_home_workspace set by sims.boot.boot_session.
 */
$(document).on("app_ready", function () {
	const workspace = frappe.boot && frappe.boot.sims_home_workspace;
	if (!workspace) {
		return;
	}

	const route = frappe.get_route() || [];
	const route_str = frappe.get_route_str() || "";

	// Redirect only from bare /app or generic Workspaces home
	const is_generic_home =
		!route.length ||
		!route[0] ||
		route_str === "Workspaces" ||
		(route[0] === "Workspaces" && !route[1]);

	if (!is_generic_home) {
		return;
	}

	localStorage.current_page = workspace;
	localStorage.is_current_page_public = "true";
	frappe.set_route("Workspaces", workspace);
});
