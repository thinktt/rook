/* Standalone synthetic control, no engine/fixture code. GNU C11, -O2 -g
 * -fPIE -pie -pthread. No CLI. Fixed affinity owner14/helpers6,4; fail closed
 * rather than silently falling back. JSONL stdout is cold phase metadata.
 * Sampler signal is SIGRTMIN+8, even in the unloaded comparison.
 */
#define _GNU_SOURCE
#include <stdatomic.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <signal.h>
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <poll.h>

static _Atomic int phase;
enum { IDLE, HELPERS, STOP };
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t condition=PTHREAD_COND_INITIALIZER;
static int started,ready,finished;
static pthread_t helpers[2];
static clockid_t helper_clock[2];
static uint64_t helper_total[2];
static int helper_tid[2];
static volatile uint64_t owner_sink;
static uint64_t owner_work_units;
static volatile uint64_t helper_sink[2];
static void fail(const char *what,int code) {
    fprintf(stderr,"OWNER_CONTROL_ERROR %s code=%d\n",what,code);exit(1);
}
static void lock_control(void) {
    int rc=pthread_mutex_lock(&mutex);if (rc) fail("mutex lock",rc);
}
static void unlock_control(void) {
    int rc=pthread_mutex_unlock(&mutex);if (rc) fail("mutex unlock",rc);
}
static void wake_control(void) {
    int rc=pthread_cond_broadcast(&condition);if (rc) fail("condition broadcast",rc);
}
static void wait_control(void) {
    int rc=pthread_cond_wait(&condition,&mutex);if (rc) fail("condition wait",rc);
}
static uint64_t now(clockid_t clock) {
    struct timespec t;
    if (clock_gettime(clock,&t)) fail("clock_gettime",errno);
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
}
static void placement(const char *role,int cpu) {
    cpu_set_t wanted,actual;
    CPU_ZERO(&wanted);CPU_SET(cpu,&wanted);
    int rc=pthread_setaffinity_np(pthread_self(),sizeof wanted,&wanted);
    if (rc) fail("setaffinity",rc);
    rc=pthread_getaffinity_np(pthread_self(),sizeof actual,&actual);
    if (rc || CPU_COUNT(&actual)!=1 || !CPU_ISSET(cpu,&actual) || sched_getcpu()!=cpu)
        fail("affinity admission",rc ? rc : EINVAL);
    printf("{\"type\":\"thread\",\"role\":\"%s\",\"pid\":%d,\"tid\":%d,\"cpu\":%d,\"affinity_count\":1}\n",
           role,getpid(),gettid(),sched_getcpu());fflush(stdout);
}
__attribute__((noinline)) uint64_t owner_busy_a(uint64_t x) {
    for (unsigned i=0;i<10000;i++) x=(x*UINT64_C(6364136223846793005)+1)^(x>>19);
    return x;
}
__attribute__((noinline)) uint64_t owner_busy_b(uint64_t x) {
    for (unsigned i=0;i<10000;i++) {x^=x<<13;x^=x>>7;x^=x<<17;}
    return x;
}
__attribute__((noinline)) uint64_t owner_busy_blocked(uint64_t x) {
    for (unsigned i=0;i<10000;i++) x=(x+(x>>11)+UINT64_C(0x9e3779b97f4a7c15))*33;
    return x;
}
__attribute__((noinline)) uint64_t owner_busy_unmasked(uint64_t x) {
    for (unsigned i=0;i<10000;i++) x=(x^(x>>23))*UINT64_C(0x2127599bf4325c37);
    return x;
}
__attribute__((noinline)) uint64_t owner_busy_recursive(uint64_t x,unsigned depth) {
    /* Work after the recursive call prevents tail-call removal; volatile local
     * forces real stack storage, though compiled frames still require review. */
    volatile uint64_t saved=x;
    if (!depth) return owner_busy_a(x);
    return owner_busy_recursive(x+depth,depth-1)^saved;
}
__attribute__((noinline)) uint64_t helper_busy(uint64_t x) {
    for (unsigned i=0;i<10000;i++) x=(x*33+17)^(x>>9);
    return x;
}
static void endpoint(const char *name,const char *event) {
    uint64_t mono=now(CLOCK_MONOTONIC),owner=now(CLOCK_THREAD_CPUTIME_ID);
    uint64_t h0=now(helper_clock[0]),h1=now(helper_clock[1]);
    printf("{\"type\":\"phase\",\"phase\":\"%s\",\"event\":\"%s\",\"mono_ns\":%"PRIu64
           ",\"owner_cpu_ns\":%"PRIu64",\"helper_cpu_ns\":[%"PRIu64",%"PRIu64"],"
           "\"owner_work_units\":%"PRIu64"}\n",
           name,event,mono,owner,h0,h1,owner_work_units);fflush(stdout);
}
static void busy(const char *name,uint64_t budget,uint64_t (*work)(uint64_t)) {
    endpoint(name,"begin");
    uint64_t end=now(CLOCK_THREAD_CPUTIME_ID)+budget,x=owner_sink+1;
    do {x=work(x);owner_work_units++;} while (now(CLOCK_THREAD_CPUTIME_ID)<end);
    owner_sink=x;endpoint(name,"end");
}
static uint64_t recursive_work(uint64_t x) {return owner_busy_recursive(x,48);}
static void *worker(void *argument) {
    unsigned side=(unsigned)(uintptr_t)argument;
    placement(side ? "helper1":"helper0",side ? 4:6);
    helper_tid[side]=gettid();
    lock_control();
    started++;wake_control();
    for (;;) {
        while (atomic_load_explicit(&phase,memory_order_acquire)==IDLE)
            wait_control();
        if (atomic_load(&phase)==STOP) break;
        ready++;wake_control();unlock_control();
        uint64_t x=side+1;
        while (atomic_load_explicit(&phase,memory_order_acquire)==HELPERS) x=helper_busy(x);
        helper_sink[side]=x;
        lock_control();finished++;wake_control();
    }
    unlock_control();
    helper_total[side]=now(CLOCK_THREAD_CPUTIME_ID);
    return NULL;
}
static void start_helpers(void) {
    lock_control();ready=finished=0;
    atomic_store_explicit(&phase,HELPERS,memory_order_release);
    wake_control();
    while (ready!=2) wait_control();
    unlock_control();
}
static void stop_helpers(void) {
    lock_control();atomic_store_explicit(&phase,IDLE,memory_order_release);
    while (finished!=2) wait_control();
    unlock_control();
}
static void sleep_until(uint64_t end) {
    struct timespec t={(time_t)(end/1000000000),(long)(end%1000000000)};
    int rc;
    while ((rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&t,NULL))==EINTR) {}
    if (rc) fail("clock_nanosleep",rc);
}
int main(int argc,char **argv) {
    (void)argv;if (argc!=1) fail("no CLI arguments supported",EINVAL);
    placement("owner",14);
    for (unsigned i=0;i<2;i++) {
        int rc=pthread_create(&helpers[i],NULL,worker,(void *)(uintptr_t)i);
        if (rc) fail("pthread_create",rc);
        rc=pthread_getcpuclockid(helpers[i],&helper_clock[i]);
        if (rc) fail("pthread_getcpuclockid",rc);
    }
    lock_control();
    while (started!=2) wait_control();
    unlock_control();
    busy("owner_a",UINT64_C(1000000000),owner_busy_a);
    start_helpers();
    endpoint("owner_sleep","begin");sleep_until(now(CLOCK_MONOTONIC)+UINT64_C(1000000000));
    endpoint("owner_sleep","end");
    stop_helpers();
    busy("owner_b",UINT64_C(1000000000),owner_busy_b);
    int sig=SIGRTMIN+8;
    sigset_t chosen,old;
    sigemptyset(&chosen);sigaddset(&chosen,sig);
    int rc=pthread_sigmask(SIG_BLOCK,&chosen,&old);
    if (rc || sigismember(&old,sig)) fail("blocked-phase mask admission",rc ? rc:EINVAL);
    busy("owner_blocked",UINT64_C(100000000),owner_busy_blocked);
    /* First deferred sample can occur inside mask restoration, not in the
     * following known work function. Its overrun belongs to missing PCs. */
    rc=pthread_sigmask(SIG_SETMASK,&old,NULL);
    if (rc) fail("unmask",rc);
    busy("owner_unmasked",UINT64_C(50000000),owner_busy_unmasked);
    busy("owner_recursive",UINT64_C(100000000),recursive_work);
    start_helpers();
    int pipes[2];if (pipe(pipes)) fail("pipe",errno);
    struct pollfd pfd={.fd=pipes[0],.events=POLLIN};
    endpoint("owner_io_wait","begin");
    uint64_t deadline=now(CLOCK_MONOTONIC)+UINT64_C(100000000);
    unsigned interruptions=0;
    for (;;) {
        uint64_t current=now(CLOCK_MONOTONIC);
        if (current>=deadline) break;
        int ms=(int)((deadline-current+999999)/1000000);
        int result=poll(&pfd,1,ms);
        if (result<0 && errno==EINTR) {interruptions++;continue;}
        if (result<0) fail("poll",errno);
        if (result!=0 || pfd.revents) fail("unexpected pipe readiness",EINVAL);
    }
    endpoint("owner_io_wait","end");
    printf("{\"type\":\"io\",\"poll_result\":0,\"interruptions\":%u}\n",interruptions);
    /* Force a genuine deferred profiler notification into a blocking interface.
     * ppoll atomically unblocks just the explicitly owned signal while waiting;
     * unlike an ordinary idle wait, this does not need owner CPU during wait. */
    rc=pthread_sigmask(SIG_BLOCK,&chosen,&old);
    if (rc || sigismember(&old,sig)) fail("pending-I/O mask admission",rc ? rc:EINVAL);
    busy("owner_pending_prepare",UINT64_C(50000000),owner_busy_blocked);
    sigset_t pending;
    if (sigpending(&pending)) fail("sigpending",errno);
    int pending_before=sigismember(&pending,sig);
    const char *sampler_mode=getenv("OWNER_SAMPLER_MODE");
    int expect_signal=sampler_mode && !strcmp(sampler_mode,"armed");
    if (pending_before!=expect_signal) fail("pending-I/O notification admission",EINVAL);
    endpoint("owner_pending_io","begin");
    deadline=now(CLOCK_MONOTONIC)+UINT64_C(100000000);interruptions=0;
    for (;;) {
        uint64_t current=now(CLOCK_MONOTONIC);
        if (current>=deadline) break;
        uint64_t left=deadline-current;
        struct timespec timeout={(time_t)(left/1000000000),(long)(left%1000000000)};
        pfd.revents=0;
        int result=ppoll(&pfd,1,&timeout,&old);
        if (result<0 && errno==EINTR) {interruptions++;continue;}
        if (result<0) fail("ppoll",errno);
        if (result!=0 || pfd.revents) fail("unexpected pending-I/O readiness",EINVAL);
    }
    endpoint("owner_pending_io","end");
    rc=pthread_sigmask(SIG_SETMASK,&old,NULL);
    if (rc) fail("pending-I/O restore mask",rc);
    if ((expect_signal && !interruptions) || (!expect_signal && interruptions))
        fail("pending-I/O EINTR admission",EINVAL);
    printf("{\"type\":\"pending_io\",\"pending_before\":%d,\"interruptions\":%u,"
           "\"expected_signal\":%s,\"poll_result\":0}\n",pending_before,interruptions,
           expect_signal ? "true":"false");
    stop_helpers();
    close(pipes[0]);close(pipes[1]);
    lock_control();atomic_store_explicit(&phase,STOP,memory_order_release);
    wake_control();unlock_control();
    for (unsigned i=0;i<2;i++) {
        rc=pthread_join(helpers[i],NULL);if (rc) fail("pthread_join",rc);
        printf("{\"type\":\"total\",\"role\":\"helper%u\",\"tid\":%d,\"cpu_ns\":%"PRIu64"}\n",
               i,helper_tid[i],helper_total[i]);
    }
    printf("{\"type\":\"total\",\"role\":\"owner\",\"tid\":%d,\"cpu_ns\":%"PRIu64"}\n",
           gettid(),now(CLOCK_THREAD_CPUTIME_ID));
    printf("{\"type\":\"complete\",\"ok\":true}\n");fflush(stdout);
    return 0;
}
