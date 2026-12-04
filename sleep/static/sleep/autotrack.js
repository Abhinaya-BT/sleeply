// ==========================================
// SLEEPLY AUTOMATIC SLEEP TRACKING (APP ONLY)
// ==========================================
//
// This file does nothing in a normal browser. Inside the Sleeply Android
// app (a Capacitor WebView) it:
//
//   1. asks the native "SleeplyTracker" plugin whether the phone-activity
//      permission has been granted,
//   2. asks the plugin for sleep sessions it estimated since the last sync,
//   3. posts them to /api/sleep/sync/, and
//   4. tells the plugin which sessions were saved.
//
// It also keeps the status labels on the Sleep Tracking page up to date.

(function () {

    "use strict";

    var SYNC_URL = "/api/sleep/sync/";


    // ------------------------------------------
    // Helpers
    // ------------------------------------------

    function byId(id) {
        return document.getElementById(id);
    }

    function setText(id, text) {
        var element = byId(id);
        if (element) {
            element.textContent = text;
        }
    }

    function setTone(id, good) {
        var element = byId(id);
        if (!element) {
            return;
        }
        element.classList.remove("good", "warning");
        element.classList.add(good ? "good" : "warning");
    }

    function getCookie(name) {
        var parts = document.cookie ? document.cookie.split("; ") : [];
        for (var i = 0; i < parts.length; i++) {
            var pair = parts[i].split("=");
            if (pair[0] === name) {
                return decodeURIComponent(pair.slice(1).join("="));
            }
        }
        return "";
    }

    function isNativeApp() {
        return !!(
            window.Capacitor &&
            typeof window.Capacitor.isNativePlatform === "function" &&
            window.Capacitor.isNativePlatform()
        );
    }

    function getPlugin() {
        var cap = window.Capacitor;
        if (!cap) {
            return null;
        }
        if (cap.Plugins && cap.Plugins.SleeplyTracker) {
            return cap.Plugins.SleeplyTracker;
        }
        if (typeof cap.registerPlugin === "function") {
            return cap.registerPlugin("SleeplyTracker");
        }
        return null;
    }


    // ------------------------------------------
    // Status labels on the Sleep Tracking page
    // ------------------------------------------

    function showStatus(connected, permissionText, hintText, tonightText) {

        setText(
            "trackingTag",
            connected ? "● Connected" : "● Not connected"
        );

        setText(
            "sidebarStatus",
            connected ? "● Connected" : "● Not connected"
        );

        setTone("sidebarStatus", connected);

        setText("permStatus", permissionText);
        setTone("permStatus", connected);

        if (hintText) {
            setText("permHint", hintText);
        }

        if (tonightText) {
            setText("tonightLabel", tonightText);
        }
    }

    function showNotInApp() {

        showStatus(
            false,
            "App only",
            "Automatic tracking works in the Sleeply mobile app. " +
            "You can still add sleep by hand in Sleep Records.",
            "Install the Sleeply app to track sleep automatically"
        );

        var button = byId("enableTracking");
        if (button) {
            button.style.display = "none";
        }
    }


    // ------------------------------------------
    // Sync
    // ------------------------------------------

    function uploadSessions(sessions) {

        return fetch(SYNC_URL, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken")
            },
            body: JSON.stringify({ sessions: sessions })
        }).then(function (response) {

            if (!response.ok) {
                throw new Error("Sync failed (" + response.status + ")");
            }

            return response.json();
        });
    }

    function syncNow(plugin) {

        return plugin.scanSleep().then(function (result) {

            var sessions = (result && result.sessions) || [];

            if (sessions.length === 0) {
                return { created: 0, updated: 0 };
            }

            var payload = sessions.map(function (session) {
                return {
                    startMs: session.startMs,
                    endMs: session.endMs
                };
            });

            var latestEnd = 0;

            sessions.forEach(function (session) {
                if (session.endMs > latestEnd) {
                    latestEnd = session.endMs;
                }
            });

            return uploadSessions(payload).then(function (summary) {

                // Only forget the sessions once the server has them.
                return plugin.markSynced({ upToMs: latestEnd}).then(
                    function () {
                        return summary;
                    }
                );
            });
        });
    }

    function refreshPageOnce(summary) {

        var changed = summary && (summary.created > 0 || summary.updated > 0);
        var key = "sleeplyReloaded";

        if (!changed) {
            // Nothing new: clear the flag so a later night can refresh again.
            window.sessionStorage.removeItem(key);
            return;
        }

        // Reload once so the dashboard / insights show the new night.
        // The server only reports created/updated when something really
        // changed, so after the reload this function sees "unchanged",
        // clears the flag above and stops. The flag is a second guard
        // against any reload loop.
        if (window.sessionStorage.getItem(key) === "1") {
            return;
        }

        window.sessionStorage.setItem(key, "1");
        window.location.reload();
    }


    // ------------------------------------------
    // Main
    // ------------------------------------------

    function run() {

        if (!isNativeApp()) {
            showNotInApp();
            return;
        }

        var plugin = getPlugin();

        if (!plugin) {
            showStatus(
                false,
                "Unavailable",
                "The tracking component is missing from this app build."
            );
            return;
        }

        var button = byId("enableTracking");

        plugin.getStatus().then(function (status) {

            if (!status.usageAccessGranted) {

                showStatus(
                    false,
                    "Not enabled",
                    "Lets Sleeply see when your screen is off overnight " +
                    "(it never reads which apps you use)",
                    "Enable tracking to record tonight automatically"
                );

                if (button) {
                    button.style.display = "";
                    button.textContent = "Enable automatic tracking";
                    button.onclick = function () {
                        plugin.requestUsageAccess();
                    };
                }

                return null;
            }

            showStatus(
                true,
                "Enabled",
                "Sleeply can see when your phone is idle overnight.",
                "Tracking runs automatically. Open the app in the morning."
            );

            if (button) {
                button.style.display = "none";
            }

            return syncNow(plugin).then(function (summary) {

                setText("sidebarSync", "Checked just now");
                refreshPageOnce(summary);
            });

        }).catch(function (error) {

            console.error("Sleeply tracking error:", error);

            setText(
                "sidebarSync",
                "Could not sync. Will retry next time."
            );
        });
    }

    // Run on load, and again when the person returns from the system
    // settings screen after granting permission.
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", run);
    } else {
        run();
    }

    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") {
            run();
        }
    });

})();
