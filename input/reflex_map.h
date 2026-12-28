#ifndef VON_REFLEX_MAP_H
#define VON_REFLEX_MAP_H
#include "twinstick_state.h"

/* Project OT HardwareProfiles, RP2040 XInput mode. Only F7 can identify
 * the attached stick. Neither the adapter nor its slot identifies it. */
enum { REFLEX_DC=9, REFLEX_SATURN=10 };
typedef struct { uint32_t since; int held, consumed, confirming; } ReflexStart;

static inline uint32_t reflex_controls(ReflexStart *key, unsigned kind,
        unsigned buttons, unsigned lt, unsigned rt, uint32_t now) {
    /* Right lever U/D/L/R, weapons L/R, dash L/R. Saturn uses analog
     * trigger bytes for the two zero entries. */
    static const unsigned dc[]={0x100,0x200,0x40,0x80,0x4000,0x1000,0x8000,0x2000};
    static const unsigned sat[]={0x8000,0x2000,0x4000,0x100,0,0x1000,0,0x200};
    const unsigned *map=kind==REFLEX_DC?dc:sat;
    uint32_t out=buttons&15;
    for (unsigned i=0;i<8;i++)
        if (buttons&map[i]) out|=1u<<(4+i);
    if (kind==REFLEX_DC) {
        if (buttons&0x20) out|=VON_PAUSE;
    } else {
        if (lt>64) out|=VON_LEFT_TRIGGER;
        if (rt>64) out|=VON_LEFT_TOP;
    }
    /* Defer confirmation until release so a hold cannot also skip or
     * accept. Keep Pause asserted for the pump's edge detector. */
    if (buttons&0x10) {
        if (!key->held) *key=(ReflexStart){.since=now};
        key->held=1;
        if (kind==REFLEX_DC) {
            if (buttons&0x400) key->consumed=1;
        } else if (now-key->since>=1200) {
            key->consumed=1;
            out|=VON_PAUSE;
        }
    } else {
        if (key->held && !key->consumed && !(kind==REFLEX_DC && (buttons&0x400)))
            *key=(ReflexStart){.since=now,.confirming=1};
        /* Both the simulation tick and paused message pump sample this
         * state. Neither should consume the release before the other. */
        if (key->confirming && now-key->since<80) out|=VON_START;
        else *key=(ReflexStart){0};
    }
    return out;
}
#endif
