/* Wario Land 2 Dual: RetroAchievements, softcore only (ra.c), from 0.14. rajni.c gives it to Java (Native.ra*);
 * tests/ra runs it on the PC against mock servers. Secret of Mana Dual 0.34's ra.h (Dual Playbook 13) for the GBC. */
#ifndef WL2_RA_H
#define WL2_RA_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Our own events, past rc_client's (RC_CLIENT_EVENT_*, 1-19). */
#define WL2_RA_EV_LOGIN 100   /* id: 0 or rc_client's error; title: the user's name or the error */
#define WL2_RA_EV_LOAD  101   /* id: 0 or the error; points: game id; title: the game or the error;
                                 description: "unlocked/total"; badge: the game's icon name */

typedef struct {
    unsigned id;
    const char *url;          /* valid until wl2_ra_reply(id, ...) */
    const char *post;         /* NULL for a GET */
    const char *content_type; /* NULL: application/x-www-form-urlencoded */
} wl2_ra_request_t;

int wl2_ra_init(void);                       /* the client, softcore. 1 = ready */
void wl2_ra_set_host(const char *host);      /* NULL or "": RetroAchievements.org (the tests' mock only) */
void wl2_ra_login(const char *user, const char *secret, int is_token);
void wl2_ra_logout(void);
void wl2_ra_load_game(const char *rom_path); /* hashes the ROM (rcheevos' own GBC hash: the file's MD5), then its set */
void wl2_ra_unload_game(void);
void wl2_ra_live(int live);                  /* 1: a game is loaded (gb_load); 0 before gb_unload */
void wl2_ra_reset(void);                     /* the game reset, or a new game without a state: counts start again */
void wl2_ra_idle(void);                      /* while paused: pings and retries */

/* Once after every gb_run() of the app's frame loop, on the emulation thread (fast-forward frames too). */
void wl2_ra_frame(void);

/* Progress beside a save state: the host keeps these bytes with the state and gives them back when it loads it
 * (none: every achievement's progress starts again, as for a state from before RA). 0 size: nothing to keep. */
size_t wl2_ra_progress_size(void);
int wl2_ra_progress_save(uint8_t *buf, size_t n);         /* 1 = OK */
int wl2_ra_progress_load(const uint8_t *buf, size_t n);   /* buf NULL: none; 1 = OK */
/* gbjni.c's state files: "<state>.ra" beside each state (.tmp + rename; none: an old one removed). */
void wl2_ra_state_saved(const char *state_path);
void wl2_ra_state_loaded(const char *state_path);

/* The network: the host takes each request, does it, and answers it. */
int wl2_ra_next_request(wl2_ra_request_t *out, int wait_ms);   /* 1 = a request in out */
void wl2_ra_reply(unsigned id, int http_status, const char *body, size_t len);
int wl2_ra_pending(void);                    /* requests not yet answered */

/* Events for the host's messages: "type\x1fid\x1fpoints\x1ftitle\x1fdescription\x1fframe\x1fbadge". 0 = none
 * waiting. badge: the achievement's badge name on RA; for the set's load the game's icon name; else "". RA's own
 * "Warning: Unknown Emulator" entry gives no event. */
int wl2_ra_poll_event(char *out, size_t size);

size_t wl2_ra_user(char *out, size_t size);   /* "user\x1ftoken\x1fsoftcore score" or "" */
size_t wl2_ra_game(char *out, size_t size);   /* "game id\x1ftitle\x1funlocked\x1ftotal\x1fhash" or "" */
/* The ACHIEVEMENTS page: the set's whole list, grouped as rc_client groups it for a player. malloc'd, the caller
 * frees; NULL when no set is loaded. Records split by \x1e, fields by \x1f (control characters become spaces):
 *   the set:  "title\x1funlocked\x1ftotal\x1fpoints unlocked\x1fpoints in all\x1funsupported\x1ficon"
 *   then one per achievement, in the list's order:
 *             "bucket\x1fid\x1fpoints\x1ftitle\x1fdescription\x1fprogress\x1fpercent\x1funlock time\x1ftype\x1frarity\x1fbadge"
 *   bucket: RC_CLIENT_ACHIEVEMENT_BUCKET_*; progress: "12/600" for a counted one, else ""; percent: 0-100;
 *   unlock time: Unix seconds, 0 = locked; type: RC_CLIENT_ACHIEVEMENT_TYPE_* (1 missable, 2 progression, 3 win);
 *   rarity: the share of RA's players who have it (softcore), 0 if the server didn't say. RA's warning entry is left
 *   out of the list and every count. */
char *wl2_ra_list(size_t *len);
size_t wl2_ra_user_agent_clause(char *out, size_t size);   /* "rcheevos/12.3" */
void wl2_ra_frame_clock(int on);             /* tests: rc_client's clock counts frames (60 a second) */

#ifdef __cplusplus
}
#endif
#endif
