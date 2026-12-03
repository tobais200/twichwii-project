/*
 * poll.c - TwitchWii v1.2: encuesta activa del canal (solo lectura).
 * Mientras el chat esta a la vista, un hilo de baja prioridad pide a gql.twitch.tv
 * user(login){viewablePoll{...}} (dato publico, sin sesion) cada 5 s si hay encuesta y
 * cada 15 s si no. Una sola conexion HTTPS reutilizada (sin handshake TLS por pedido).
 * Votar no es posible: la API publica de Twitch (Helix) no tiene un endpoint para que un
 * espectador vote y la mutacion de la web exige su token propio + integridad.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <unistd.h>
#include <gccore.h>
#include <ogc/lwp_watchdog.h>
#include <curl/curl.h>
#include "tv.h"
#include "dlog.h"

static lwp_t th = LWP_THREAD_NULL;
static volatile int run = 0, done = 1;
/* v1.3: con el chat oculto (pantalla completa) el hilo queda en pausa sin cerrar la conexion:
   antes + llamaba poll_stop() (hasta 1,5 s de espera en el hilo principal = tiron) y al volver
   poll_start() rehacia el handshake TLS. */
static volatile int paused = 0, wake = 0;
static mutex_t mtx; static int mtx_ok = 0;
static tpoll_t cur; static u64 cur_t = 0; static volatile int gen = 0;
static char login[48];

typedef struct { char *d; size_t n; } pbuf_t;
static size_t wr(char *p, size_t s, size_t m, void *u) {
    pbuf_t *b = u; size_t k = s * m;
    if (!run || b->n + k > 64 * 1024) return 0;
    char *nd = realloc(b->d, b->n + k + 1); if (!nd) return 0;
    b->d = nd; memcpy(b->d + b->n, p, k); b->n += k; b->d[b->n] = 0; return k;
}
static int prog(void *c, curl_off_t a, curl_off_t b, curl_off_t d, curl_off_t e) { (void)c; (void)a; (void)b; (void)d; (void)e; return run ? 0 : 1; }
static void gstr(const char *o, const char *k, char *out, int sz) { const char *v = o ? jget(o, k) : NULL; out[0] = 0; if (v && !jis_null(v)) jstr(v, out, sz); }

static void parse(const char *json) {
    tpoll_t p; memset(&p, 0, sizeof(p));
    const char *pl = json ? jpath(jws(json), "data.user.viewablePoll") : NULL;
    if (pl && !jis_null(pl)) {
        char st[24]; const char *e; gstr(pl, "status", st, sizeof(st));
        gstr(pl, "title", p.title, sizeof(p.title));
        p.remain_ms = (long)jnum(jget(pl, "remainingDurationMilliseconds"));
        p.total = (int)jnum(jpath(pl, "votes.total"));
        const char *ch = jget(pl, "choices");
        for (e = ch ? jarr_first(ch) : NULL; e && p.n < POLL_MAXC; e = jarr_next(e)) {
            gstr(e, "title", p.choice[p.n], sizeof(p.choice[0]));
            p.votes[p.n] = (int)jnum(jpath(e, "votes.total"));
            p.n++;
        }
        p.active = !strcmp(st, "ACTIVE") && p.remain_ms > 0 && p.n > 0;
    }
    LWP_MutexLock(mtx);
    if (memcmp(&p, &cur, sizeof(p))) gen++;
    cur = p; cur_t = gettime();
    LWP_MutexUnlock(mtx);
}

static void *body(void *a) {
    (void)a;
    static char eb[CURL_ERROR_SIZE], q[600];
    CURL *c = curl_easy_init();
    struct curl_slist *h = NULL;
    if (!c) { done = 1; return NULL; }
    sh_curl_common(c, eb);
    h = curl_slist_append(h, "Client-Id: kimne78kx3ncx6brgo4mv6wki5h1ko");
    h = curl_slist_append(h, "Content-Type: text/plain;charset=UTF-8");
    snprintf(q, sizeof(q), "{\"query\":\"query($l:String!){user(login:$l){viewablePoll{title status remainingDurationMilliseconds choices{title votes{total}} votes{total}}}}\",\"variables\":{\"l\":\"%s\"}}", login);
    curl_easy_setopt(c, CURLOPT_URL, "https://gql.twitch.tv/gql");
    curl_easy_setopt(c, CURLOPT_HTTPHEADER, h);
    curl_easy_setopt(c, CURLOPT_POSTFIELDS, q);
    curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, wr);
    curl_easy_setopt(c, CURLOPT_NOPROGRESS, 0L);
    curl_easy_setopt(c, CURLOPT_XFERINFOFUNCTION, prog);
    curl_easy_setopt(c, CURLOPT_TIMEOUT, 12L);
    curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(c, CURLOPT_BUFFERSIZE, 16L * 1024);
    int fails = 0;
    while (run) {
        while (run && paused) usleep(100000);
        if (!run) break;
        wake = 0;
        pbuf_t b = { NULL, 0 }; long code = 0;
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &b);
        CURLcode r = curl_easy_perform(c);
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
        if (run && r == CURLE_OK && code == 200 && b.d) { parse(b.d); fails = 0; }
        else if (run && ++fails == 3) dlog("encuesta: %d fallos (curl %d http %ld)", fails, (int)r, code);
        free(b.d);
        int wait = cur.active ? 5000 : 15000, k;
        if (fails >= 3) wait = 30000;
        for (k = 0; k < wait / 100 && run && !paused && !wake; k++) usleep(100000);
    }
    curl_slist_free_all(h);
    curl_easy_cleanup(c);
    done = 1;
    return NULL;
}

static lwp_t zombie = LWP_THREAD_NULL; static volatile int *zdone = NULL;
/* Nunca bloquea el hilo principal mas de ~1,5 s: un hilo trabado en connect() queda "zombi" y se
   junta despues (mismo criterio que el chat). */
void poll_stop(void) {
    if (th != LWP_THREAD_NULL) {
        int k;
        run = 0;
        for (k = 0; k < 150 && !done; k++) usleep(10000);
        if (done) LWP_JoinThread(th, NULL);
        else { zombie = th; zdone = &done; dlog("encuesta: hilo trabado, no se lo espera"); }
        th = LWP_THREAD_NULL;
    }
    if (mtx_ok) { LWP_MutexLock(mtx); if (cur.active) gen++; memset(&cur, 0, sizeof(cur)); LWP_MutexUnlock(mtx); }
}
void poll_start(const char *l) {
    int i;
    poll_stop();
    if (zombie != LWP_THREAD_NULL) { if (!*zdone) return; LWP_JoinThread(zombie, NULL); zombie = LWP_THREAD_NULL; }
    if (!mtx_ok) { LWP_MutexInit(&mtx, false); mtx_ok = 1; }
    for (i = 0; l[i] && i < 47; i++) if (!isalnum((unsigned char)l[i]) && l[i] != '_') return;
    if (!i) return;
    snprintf(login, sizeof(login), "%.*s", i, l);
    memset(&cur, 0, sizeof(cur));
    run = 1; done = 0; paused = 0; wake = 0;
    if (LWP_CreateThread(&th, body, NULL, NULL, 64 * 1024, 30) < 0) { run = 0; done = 1; th = LWP_THREAD_NULL; }
}
int poll_get(tpoll_t *p) {
#ifdef POLL_DEMO
    {   /* SOLO para capturas de prueba (nunca en una version publicada): encuesta de ejemplo */
        static u64 dt0; static const char *const ch[5] = { "Elden Ring", "Minecraft", "GTA VI", "Charlar con el chat", "Fortnite" };
        static const int vv[5] = { 412, 268, 655, 97, 140 };
        int i; if (!dt0) dt0 = gettime();
        memset(p, 0, sizeof(*p));
        snprintf(p->title, sizeof(p->title), "%s", "\xc2\xbfQu\xc3\xa9 jugamos despu\xc3\xa9s? (demo)");
        p->n = 5; for (i = 0; i < 5; i++) { snprintf(p->choice[i], sizeof(p->choice[0]), "%s", ch[i]); p->votes[i] = vv[i]; p->total += vv[i]; }
        long el = (long)ticks_to_millisecs(gettime() - dt0) % 120000;
        p->remain_ms = 125000 - el; p->active = 1;
        return 1;
    }
#endif
    if (!mtx_ok) { memset(p, 0, sizeof(*p)); return 0; }
    LWP_MutexLock(mtx); *p = cur; u64 t = cur_t; LWP_MutexUnlock(mtx);
    if (p->active) { p->remain_ms -= (long)ticks_to_millisecs(gettime() - t); if (p->remain_ms <= 0) p->active = 0; }
    return p->active;
}
int poll_gen(void) { return gen; }
int poll_running(void) { return th != LWP_THREAD_NULL; }
/* v1.3: no bloquea nunca. Al reanudar pide la encuesta enseguida (wake). */
void poll_pause(int p) {
    if (p == paused) return;
    paused = p ? 1 : 0;
    if (!paused) wake = 1;
    dlog("encuesta: %s", paused ? "en pausa (chat oculto)" : "reanudada");
}
