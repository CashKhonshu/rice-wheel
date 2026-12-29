// Settings the looks of the rice wheel need. Firefox re-applies this file at every start.
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
user_pref("browser.tabs.allow_transparent_browser", true);
user_pref("widget.transparent-windows", true);
user_pref("widget.gtk.rounded-bottom-corners.enabled", false); // Hyprland rounds the window
user_pref("layout.css.prefers-color-scheme.content-override", 2); // websites follow the system: dark, or light with Ultrawhite
user_pref("ui.systemUsesDarkTheme", ""); // empty on purpose: an earlier version pinned this to dark, a text value switches the pin off
user_pref("layout.css.style-queries.enabled", true); // lets the styles tell the looks apart
