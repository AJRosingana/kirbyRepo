# DD-10: Kirby Decision, Emoji & Chat Matrices (`eventHandler` / `actionHandler`)

## 1. Overview
This design doc defines the structured **Decision Matrix**, **Emoji/Mood Matrix**, **Chat/Speech Matrix**, and the **`eventHandler` / `actionHandler`** contracts for `KirbyNativeOverlayService.kt` and `KirbyStateModel.kt` in `android/android_hud_app`.

---

## 2. Decision Matrix (`BehaviorState` & Routing)

| Condition / Signal | Priority | Target `BehaviorState` | Routing / Scale Rule |
| :--- | :---: | :--- | :--- |
| `DD-07` Stall (`> 500 ms`) or Compute `> 90%` | P0 | `FAILSAFE_TRANSPARENT` | Force `InputMode.TRANSPARENT` + `alpha = 0.0f` |
| `isScarceMode == true` | P1 | `SCARCE_CHIME` | Suppress idle laps; touch-passthrough chime-ins only |
| User Dragged Away (`dragDist > 60px`) | P2 | `AVOIDANCE_ROUTE` | Record `(avoidX, avoidY)` for 30s (`260px` radius); route from drop point |
| Sprint Tick (`WARP_DASH`) | P3 | `WARP_DASH` | Alternate horizontal (side-to-side) and vertical (top-to-bottom) sprints |
| Normal Roam | P4 | `RANDOM_ROAM` / `EXTERIOR_LAPS` | Resting scale `0.68f`, sinusoidal float |

---

## 3. Emoji & Mood Matrix (`KirbyMood` → Visual + Shader + Haptic)

| `KirbyMood` | Emoji / Sprite | AGSL Shader (`PixXLShaderEngine`) | Haptic (`PixXLHapticEngine`) |
| :--- | :---: | :--- | :--- |
| `HAPPY_DANCE` | 🌸✨ | `warp_star_aura.agsl` | `affirmClick()` |
| `WARP_SPRINT` | ⭐💨 | `hypernova_inhale.agsl` | `detentTick()` |
| `CHILL_FLOAT` | ❄️🫧 | `freeze_glacial_chill.agsl` | `dockSnap()` |
| `ALERT_SENTINEL` | 🛡️⚡ | `warp_star_aura.agsl` (amber) | `doubleClick()` |
| `SCARCE_SLEEP` | 💤🌙 | `clearEffects()` | None (silent) |

---

## 4. Chat & Speech Bubble Matrix

| Trigger Event | Cooldown | Bubble Style | Sample Line |
| :--- | :---: | :--- | :--- |
| `ON_DRAG_LAND` | 2.2s | `FLAG_NOT_TOUCHABLE` flying arc | `"Poyo landing! 🌸"` |
| `ON_WARP_SPRINT` | 8s | Trailing bubble | `"Warp Star sprint! ⭐"` |
| `ON_VISITOR_ARRIVE` | 3s | Flying curved bubble | `"Visitor: <name> (<origin>)!"` |
| `ON_THERMAL_WARN` | 30s | Sentinel alert | `"Warmth check: <temp>°C ❄️"` |
| `ON_SCARCE_CHIME` | 15s | Minimal passthrough | `"Poyo! (Scarce Mode)"` |

---

## 5. `eventHandler` & `actionHandler` Contracts

### `eventHandler(eventName: String, payload: JSONObject): EventResponse`
1. **Normalize**: Map `eventName` (`VISITOR_ARRIVE`, `BATTERY_LOW`, `THERMAL_HIGH`, `USER_TAP`, `SPRINT_TICK`) to a `KirbyMood` and `ActionCard` ID.
2. **Gate**: Check `isScarceMode` and per-event cooldowns.
3. **Dispatch**: Emit `EventResponse(eventName, primaryCardId, speech, haptic, sound)` and trigger `actionHandler`.

### `actionHandler(card: ActionCard)`
1. **Validate**: Check `costAP` and `cooldown` against `KirbyStateModel`.
2. **Execute**:
   - Apply `auraColor` / shader via `PixXLShaderEngine`.
   - Trigger `hapticProfile` via `PixXLHapticEngine`.
   - Spawn `speech` bubble (always `FLAG_NOT_TOUCHABLE | FLAG_NOT_FOCUSABLE`).
3. **Telemetry**: Log card execution for mastery/leveling (`masteryLevel`).

---

## 6. Implementation & Verification Checklist (`/goal`)
- [ ] Add `KirbyMood`, `DecisionRule`, and `ChatTemplate` tables to `KirbyStateModel.kt`.
- [ ] Implement `eventHandler` and `actionHandler` in `KirbyNativeOverlayService.kt` (or a dedicated `KirbyMatrixEngine.kt`).
- [ ] Wire `KirbyVisitorAccessPointService.kt` events into `eventHandler`.
- [ ] Build with `gradle assembleDebug --offline` and verify zero regressions.
