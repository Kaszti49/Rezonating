---
type: inbox
created: 2026-12-25
---
# Offline alert instead of a built-in UPS

Kaszti's idea (told by Viktor, 2026-12-25): a UPS in Rezon for when the power goes. Viktor doesn't want one built in. **Parked for later by Viktor; Kaszti hasn't seen this yet.** Nothing in the product changes.

**Why not inside the device**
- The notification and the call go over Wi-Fi. If the router loses power too, a running Rezon still can't raise the alarm.
- It would reopen the approved revision B board and put a switching converter near the geophone input (inferred, not measured).
- A lithium cell that is charged day and night brings extra safety and shipping rules (not researched).
- [[D-034 Rezon is one product with one geophone]] and [[D-035 Rezon board parts]] (both proposed) say no battery.

**The idea to keep:** Rezon checks in with the online service about once a minute. When it goes quiet, the service sends "Rezon is offline" to the phone. That covers a power cut, a dead router, a pulled plug and a crash, with no new hardware. It says that the protection is gone; it does not detect falls during the cut.

**For cover during a power cut:** an ordinary external UPS for the router and Rezon's charger.

**To decide when it comes back:** how long the silence lasts before the alert, who gets it, and how to avoid alerts for short Wi-Fi drops.
