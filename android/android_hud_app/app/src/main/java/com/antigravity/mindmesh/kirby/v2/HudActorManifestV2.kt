package com.antigravity.mindmesh.kirby.v2

/**
 * Swappable Actor & Swarm Registry (v2) for Android HUD.
 * Keeps original KirbyStateModel.kt untouched.
 */
data class HudActorManifestV2(
    val id: String,
    val displayName: String,
    val role: String,
    val nodeBinding: String,
    val primaryColorHex: String,
    val states: List<String>
)

object HudActorRegistryV2 {
    val manifests: Map<String, HudActorManifestV2> = mapOf(
        "kirby" to HudActorManifestV2(
            id = "kirby",
            displayName = "Kirby (Node-B Orchestrator)",
            role = "orchestrator",
            nodeBinding = "Node-B",
            primaryColorHex = "#ff7eb6",
            states = listOf("IDLE", "SPIT_STAR", "FLOAT", "ALERT", "SLEEP")
        ),
        "bugdroid_core" to HudActorManifestV2(
            id = "bugdroid_core",
            displayName = "Bugdroid (Node-A Android Peer)",
            role = "android_peer",
            nodeBinding = "Node-A",
            primaryColorHex = "#3ddc84",
            states = listOf("IDLE", "ANTENNA_PING", "SCAN_SWEEP", "MASK_ACTIVE", "THERMAL_THROTTLE")
        ),
        "bugdroid_worker_swarm" to HudActorManifestV2(
            id = "bugdroid_worker_swarm",
            displayName = "Bugdroid Worker Swarm (Species)",
            role = "worker_swarm",
            nodeBinding = "Mesh",
            primaryColorHex = "#3ddc84",
            states = listOf("SWARM_IDLE", "SWARM_SYNC", "SWARM_SCAN", "SWARM_ALERT")
        ),
        "tac_companion" to HudActorManifestV2(
            id = "tac_companion",
            displayName = "Tac Companion (Sleight Scout)",
            role = "companion_scout",
            nodeBinding = "Node-A",
            primaryColorHex = "#a855f7",
            states = listOf("IDLE", "STEAL_CURSOR", "PEEK", "PURR", "SLEEP")
        ),
        "car_fox" to HudActorManifestV2(
            id = "car_fox",
            displayName = "CarFox (VIN & Telemetry Inspector)",
            role = "telemetry_inspector",
            nodeBinding = "Node-B",
            primaryColorHex = "#ff8c24",
            states = listOf("IDLE", "SHOW_CAR_FACTS", "CLIPBOARD_CHECK", "TURBO_LAP", "SLEEP")
        ),
        "mynt_fox" to HudActorManifestV2(
            id = "mynt_fox",
            displayName = "Mynt Fox (5G Signal & Savings Scout)",
            role = "signal_scout",
            nodeBinding = "Node-A",
            primaryColorHex = "#50c896",
            states = listOf("IDLE", "MINT_SIGNAL_PING", "THRIFT_DASH", "CHILL_ROAM", "SLEEP")
        )
    )

    @Volatile
    var activeActorId: String = "kirby"
        private set

    fun switchActor(actorId: String): Boolean {
        if (!manifests.containsKey(actorId)) return false
        activeActorId = actorId
        return true
    }
}
