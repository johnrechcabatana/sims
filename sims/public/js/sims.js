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

	// Guard: on some Frappe versions / first paint, current_route is still null
	let route = [];
	try {
		route = frappe.get_route() || [];
	} catch (e) {
		route = [];
	}
	if (!Array.isArray(route)) {
		route = [];
	}

	// Avoid frappe.get_route_str() when router.current_route is null (throws .join on null)
	const route_str = route.length ? route.join("/") : "";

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
