/* Control-only Linux/glibc x86-64 preload experiment. No engine admission.
 * Disabled unless OWNER_SAMPLER_MODE is armed or disarmed. Both require a fresh
 * absolute OWNER_SAMPLER_OUTPUT. OWNER_SAMPLER_INTERVAL_US defaults to 10000
 * (1000..1000000). Build with GNU C11, -fPIC -shared -pthread -ldl -lrt and
 * -Wl,-z,now; inspect compiled handler calls/atomics before any execution.
 *
 * No alternate-stack or fault-handler changes. The handler consumes ordinary
 * stack: realistic recursive-stack admission is required before engine use.
 * Timestamp/PC describe delivery, not the precise expiration site. Overruns
 * are missing observations and must NEVER be assigned to the delivered PC.
 * Static storage and the installed handler deliberately survive teardown;
 * the owner blocks the signal before disarm/delete and never restores SIG_DFL.
 */
#define _GNU_SOURCE
#include <stdatomic.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
#include <pthread.h>
#include <time.h>
#include <sys/syscall.h>
#include <sys/ucontext.h>
#include <link.h>

#if !defined(__linux__) || !defined(__x86_64__) || !defined(__GLIBC__)
#error This isolated collector requires Linux x86-64 glibc.
#endif
#define CAPACITY 65536u
enum { E_SETUP=1, E_TIMER=2, E_SIGNAL=4, E_SAMPLE=8, E_MAP=16, E_TID=32,
       E_OUTPUT=64, E_ATOMIC=128 };
struct sample {
    _Atomic uint64_t tid, pc, mono_ns, overrun;
};
static struct sample samples[CAPACITY];
static _Atomic uint64_t delivered, recorded, overflow, unexpected, wrong_tid;
static _Atomic uint64_t clock_failures, overruns, negative_overrun;
static int output_fd=-1, enabled, armed, installed, timer_created, signal_number;
static int owner_tid, owner_pid, creator_tid, clock_owner_tid, recipient_tid;
static unsigned error_bits;
static uint64_t interval_ns, main_load_bias;
static uint64_t arm_cpu_before_ns,arm_cpu_after_ns,start_interval_ns,start_remaining_ns;
static int main_found, maps_start_errno, maps_final_errno, output_failed;
static timer_t timer_id;
static int cookie;
static const char *mode;
static struct {
    int handler_query_errno, mask_query_errno, clock_errno, install_errno;
    int timer_create_errno, timer_set_errno, timer_get_errno;
    int prior_handler_conflict, prior_mask_blocked;
} start;

/* Direct Linux syscall: no PLT/TLS/allocator or libc errno access. */
static inline int raw_tid(void) {
    long result;
    __asm__ volatile("syscall" : "=a"(result) : "a"((long)SYS_gettid)
                     : "rcx", "r11", "cc", "memory");
    return (int)result;
}
static uint64_t ns(struct timespec t) {
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
}
static uint64_t cold_cpu(int *failure) {
    struct timespec t;
    if (clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t)) {*failure=errno;return 0;}
    return ns(t);
}
static void handler(int signo, siginfo_t *info, void *context) {
    int saved_errno=errno;
    int tid=raw_tid();
    if (tid!=owner_tid) {
        atomic_fetch_add_explicit(&wrong_tid,1,memory_order_relaxed);
        errno=saved_errno;
        return;
    }
    if (signo!=signal_number || !info || info->si_code!=SI_TIMER ||
        info->si_value.sival_ptr!=&cookie || !context) {
        atomic_fetch_add_explicit(&unexpected,1,memory_order_relaxed);
        errno=saved_errno;
        return;
    }
    uint64_t index=atomic_fetch_add_explicit(&delivered,1,memory_order_relaxed);
    int over=info->si_overrun;
    if (over<0) atomic_fetch_add_explicit(&negative_overrun,1,memory_order_relaxed);
    else atomic_fetch_add_explicit(&overruns,(uint64_t)over,memory_order_relaxed);
    if (index>=CAPACITY) {
        atomic_fetch_add_explicit(&overflow,1,memory_order_relaxed);
        errno=saved_errno;
        return;
    }
    struct timespec now={0,0};
    if (clock_gettime(CLOCK_MONOTONIC,&now)!=0)
        atomic_fetch_add_explicit(&clock_failures,1,memory_order_relaxed);
    ucontext_t *uc=context;
    atomic_store_explicit(&samples[index].tid,(uint64_t)tid,memory_order_relaxed);
    atomic_store_explicit(&samples[index].pc,
                         (uint64_t)uc->uc_mcontext.gregs[REG_RIP],memory_order_relaxed);
    atomic_store_explicit(&samples[index].mono_ns,ns(now),memory_order_relaxed);
    atomic_store_explicit(&samples[index].overrun,
                         over<0 ? UINT64_MAX : (uint64_t)over,memory_order_relaxed);
    /* No live reader. Release also publishes the completed row if inspected. */
    atomic_store_explicit(&recorded,index+1,memory_order_release);
    errno=saved_errno;
}
static void emit(const char *s) {
    size_t n=strlen(s);
    while (n) {
        ssize_t done=write(output_fd,s,n);
        if (done<0 && errno==EINTR) continue;
        if (done<=0) {output_failed=1; return;}
        s+=done; n-=(size_t)done;
    }
}
/* Cold JSON escaping, never called by handler. */
static void escaped(const char *s) {
    emit("\"");
    for (;*s;s++) {
        unsigned char c=(unsigned char)*s;
        char b[7];
        if (c=='"' || c=='\\') {b[0]='\\'; b[1]=(char)c; b[2]=0; emit(b);}
        else if (c<32 || c>=127) {snprintf(b,sizeof b,"\\u%04x",c); emit(b);}
        else {b[0]=(char)c;b[1]=0;emit(b);}
    }
    emit("\"");
}
static int mapping_report(const char *stage) {
    FILE *f=fopen("/proc/self/maps","re");
    if (!f) return errno;
    char line[4096];
    unsigned lines=0;
    int failure=0;
    while (fgets(line,sizeof line,f)) {
        if (++lines>1024 || !strchr(line,'\n')) {failure=EOVERFLOW;break;}
        line[strcspn(line,"\n")]=0;
        emit("{\"type\":\"map\",\"stage\":");escaped(stage);
        emit(",\"line\":");escaped(line);emit("}\n");
    }
    if (ferror(f)) failure=errno ? errno : EIO;
    fclose(f);
    return failure;
}
static int main_object(struct dl_phdr_info *p,size_t size,void *unused) {
    (void)size;(void)unused;
    if (!p->dlpi_name || !p->dlpi_name[0]) {
        main_load_bias=(uint64_t)p->dlpi_addr; main_found=1; return 1;
    }
    return 0;
}
static int storage_ready(void) {
    _Atomic uint64_t *counters[]={&delivered,&recorded,&overflow,&unexpected,
        &wrong_tid,&clock_failures,&overruns,&negative_overrun};
    for (unsigned i=0;i<sizeof counters/sizeof counters[0];i++) {
        atomic_init(counters[i],0);
        if (!atomic_is_lock_free(counters[i])) return 0;
    }
    /* Touch all pages and establish every handler atomic before arming. */
    for (unsigned i=0;i<CAPACITY;i++) {
        atomic_init(&samples[i].tid,0); atomic_init(&samples[i].pc,0);
        atomic_init(&samples[i].mono_ns,0);atomic_init(&samples[i].overrun,0);
        if (!atomic_is_lock_free(&samples[i].tid) ||
            !atomic_is_lock_free(&samples[i].pc) ||
            !atomic_is_lock_free(&samples[i].mono_ns) ||
            !atomic_is_lock_free(&samples[i].overrun)) return 0;
    }
    return 1;
}
__attribute__((constructor)) static void initialize(void) {
    int saved_errno=errno;
    mode=getenv("OWNER_SAMPLER_MODE");
    if (!mode || !*mode || !strcmp(mode,"disabled")) {errno=saved_errno;return;}
    if (strcmp(mode,"armed") && strcmp(mode,"disarmed")) {
        dprintf(2,"OWNER_SAMPLER_ERROR invalid mode\n");errno=saved_errno;return;
    }
    /* Do not retain getenv storage that application setenv could invalidate. */
    armed=!strcmp(mode,"armed"); mode=armed ? "armed" : "disarmed";
    const char *path=getenv("OWNER_SAMPLER_OUTPUT");
    if (!path || path[0]!='/' || strlen(path)>4000) {
        dprintf(2,"OWNER_SAMPLER_ERROR fresh absolute output required\n");
        errno=saved_errno;return;
    }
    output_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if (output_fd<0) {
        dprintf(2,"OWNER_SAMPLER_ERROR output open errno=%d\n",errno);
        errno=saved_errno;return;
    }
    enabled=1;owner_pid=getpid();owner_tid=raw_tid();
    creator_tid=clock_owner_tid=recipient_tid=owner_tid;
    if (owner_tid!=owner_pid) error_bits|=E_TID;
    interval_ns=UINT64_C(10000000);
    const char *period=getenv("OWNER_SAMPLER_INTERVAL_US");
    if (period) {
        char *end; errno=0; unsigned long long us=strtoull(period,&end,10);
        if (!*period || *end || errno || us<1000 || us>1000000)
            error_bits|=E_SETUP;
        else interval_ns=(uint64_t)us*1000;
    }
    signal_number=SIGRTMIN+8;
    if (signal_number>SIGRTMAX || signal_number==SIGPROF) error_bits|=E_SIGNAL;
    if (!storage_ready()) error_bits|=E_ATOMIC;
    /* Resolve clock/errno paths before asynchronous entry. */
    struct timespec warm;
    if (clock_gettime(CLOCK_MONOTONIC,&warm) ||
        clock_gettime(CLOCK_THREAD_CPUTIME_ID,&warm)) {
        start.clock_errno=errno;error_bits|=E_SETUP;
    }
    struct sigaction previous;
    sigset_t mask;
    if (sigaction(signal_number,NULL,&previous)) {
        start.handler_query_errno=errno;error_bits|=E_SIGNAL;
    } else if (previous.sa_handler!=SIG_DFL) {
        start.prior_handler_conflict=1;error_bits|=E_SIGNAL;
    }
    int rc=pthread_sigmask(SIG_SETMASK,NULL,&mask);
    if (rc) {start.mask_query_errno=rc;error_bits|=E_SIGNAL;}
    else if (sigismember(&mask,signal_number)!=0) {
        start.prior_mask_blocked=1;error_bits|=E_SIGNAL;
    }
    dl_iterate_phdr(main_object,NULL);
    if (!main_found) error_bits|=E_MAP;
    /* Disarmed mode installs the same handler/prefaults storage, but no timer. */
    if (!error_bits) {
        struct sigaction action={0};
        action.sa_sigaction=handler;action.sa_flags=SA_SIGINFO|SA_RESTART;
        sigemptyset(&action.sa_mask);
        if (sigaction(signal_number,&action,NULL)) {
            start.install_errno=errno;error_bits|=E_SIGNAL;
        } else installed=1;
    }
    if (!error_bits && armed) {
        struct sigevent event={0};
        event.sigev_notify=SIGEV_THREAD_ID; event.sigev_signo=signal_number;
        event.sigev_value.sival_ptr=&cookie;event._sigev_un._tid=recipient_tid;
        if (timer_create(CLOCK_THREAD_CPUTIME_ID,&event,&timer_id)) {
            start.timer_create_errno=errno;error_bits|=E_TIMER;
        } else {
            timer_created=1;
            struct itimerspec spec={0},actual;
            spec.it_value.tv_sec=spec.it_interval.tv_sec=(time_t)(interval_ns/1000000000);
            spec.it_value.tv_nsec=spec.it_interval.tv_nsec=(long)(interval_ns%1000000000);
            arm_cpu_before_ns=cold_cpu(&start.clock_errno);
            if (timer_settime(timer_id,0,&spec,NULL)) {
                start.timer_set_errno=errno;error_bits|=E_TIMER;
            }
            arm_cpu_after_ns=cold_cpu(&start.clock_errno);
            if (start.clock_errno) error_bits|=E_SETUP;
            if (timer_gettime(timer_id,&actual)) {
                start.timer_get_errno=errno;error_bits|=E_TIMER;
            } else {
                start_interval_ns=ns(actual.it_interval);start_remaining_ns=ns(actual.it_value);
                if (start_interval_ns!=interval_ns) error_bits|=E_TIMER;
            }
        }
    }
    char line[1600];
    snprintf(line,sizeof line,
      "{\"type\":\"startup\",\"version\":1,\"mode\":\"%s\",\"pid\":%d,"
      "\"owner_tid\":%d,\"creator_tid\":%d,\"clock_owner_tid\":%d,\"recipient_tid\":%d,"
      "\"signal\":%d,\"interval_ns\":%"PRIu64",\"capacity\":%u,\"main_load_bias\":%"PRIu64","
      "\"error_bits\":%u,\"handler_query_errno\":%d,\"mask_query_errno\":%d,\"clock_errno\":%d,"
      "\"install_errno\":%d,\"timer_create_errno\":%d,\"timer_set_errno\":%d,\"timer_get_errno\":%d,"
      "\"prior_handler_conflict\":%d,\"prior_mask_blocked\":%d,"
      "\"arm_cpu_before_ns\":%"PRIu64",\"arm_cpu_after_ns\":%"PRIu64","
      "\"timer_interval_ns\":%"PRIu64",\"timer_remaining_ns\":%"PRIu64"}\n",
      mode,owner_pid,owner_tid,creator_tid,clock_owner_tid,recipient_tid,signal_number,
      interval_ns,CAPACITY,main_load_bias,error_bits,start.handler_query_errno,
      start.mask_query_errno,start.clock_errno,start.install_errno,start.timer_create_errno,
      start.timer_set_errno,start.timer_get_errno,start.prior_handler_conflict,start.prior_mask_blocked,
      arm_cpu_before_ns,arm_cpu_after_ns,start_interval_ns,start_remaining_ns);
    emit(line);
    maps_start_errno=mapping_report("startup");
    if (maps_start_errno) error_bits|=E_MAP;
    errno=saved_errno;
}
__attribute__((destructor)) static void finish(void) {
    int saved_errno=errno;
    if (!enabled) {errno=saved_errno;return;}
    int terminal_tid=raw_tid(),handler_errno=0,mask_errno=0,pending_errno=0;
    int block_errno=0,disarm_errno=0,delete_errno=0,get_errno=0;
    int cpu_errno=0;
    int replaced=0,mask_blocked=-1,pending_before=-1,pending_after=-1;
    uint64_t actual_interval=0,remaining=0,disarm_cpu_before_ns=0,disarm_cpu_after_ns=0;
    struct sigaction current;
    sigset_t mask,pending,block;
    if (sigaction(signal_number,NULL,&current)) handler_errno=errno;
    else if (installed) {
        if (!(current.sa_flags&SA_SIGINFO) || current.sa_sigaction!=handler ||
            !(current.sa_flags&SA_RESTART) || (current.sa_flags&(SA_NODEFER|SA_ONSTACK)))
            replaced=1;
        for (int s=1;s<=SIGRTMAX;s++)
            if (sigismember(&current.sa_mask,s)>0) replaced=1;
    }
    mask_errno=pthread_sigmask(SIG_SETMASK,NULL,&mask);
    if (!mask_errno) mask_blocked=sigismember(&mask,signal_number);
    if (sigpending(&pending)) pending_errno=errno;
    else pending_before=sigismember(&pending,signal_number);
    sigemptyset(&block);sigaddset(&block,signal_number);
    block_errno=pthread_sigmask(SIG_BLOCK,&block,NULL);
    if (timer_created) {
        struct itimerspec current_timer,zero={0};
        if (timer_gettime(timer_id,&current_timer)) get_errno=errno;
        else {actual_interval=ns(current_timer.it_interval);remaining=ns(current_timer.it_value);}
        disarm_cpu_before_ns=cold_cpu(&cpu_errno);
        if (timer_settime(timer_id,0,&zero,NULL)) disarm_errno=errno;
        disarm_cpu_after_ns=cold_cpu(&cpu_errno);
        if (timer_delete(timer_id)) delete_errno=errno;
    }
    if (sigpending(&pending)) {if (!pending_errno) pending_errno=errno;}
    else pending_after=sigismember(&pending,signal_number);
    if (terminal_tid!=owner_tid) error_bits|=E_TID;
    if (handler_errno || mask_errno || pending_errno || block_errno || replaced ||
        mask_blocked!=0) error_bits|=E_SIGNAL;
    if (cpu_errno || get_errno || disarm_errno || delete_errno ||
        (timer_created && actual_interval!=interval_ns)) error_bits|=E_TIMER;
    /* Do not race a possible owner handler if another thread initiated exit,
     * or if blocking failed. Such a report is invalid and has no sample dump. */
    int quiescent=terminal_tid==owner_tid && !block_errno;
    uint64_t count=quiescent ? atomic_load_explicit(&recorded,memory_order_acquire) : 0;
    char line[2000];
    for (uint64_t i=0;i<count;i++) {
        snprintf(line,sizeof line,"{\"type\":\"sample\",\"seq\":%"PRIu64",\"tid\":%"PRIu64
          ",\"pc\":%"PRIu64",\"mono_ns\":%"PRIu64",\"overrun\":%"PRIu64"}\n",i,
          atomic_load(&samples[i].tid),atomic_load(&samples[i].pc),
          atomic_load(&samples[i].mono_ns),atomic_load(&samples[i].overrun));
        emit(line);
    }
    maps_final_errno=mapping_report("final");
    if (maps_final_errno) error_bits|=E_MAP;
    uint64_t d=atomic_load(&delivered),r=atomic_load(&recorded),o=atomic_load(&overflow);
    uint64_t u=atomic_load(&unexpected),w=atomic_load(&wrong_tid),c=atomic_load(&clock_failures);
    uint64_t ov=atomic_load(&overruns),neg=atomic_load(&negative_overrun);
    if (o || u || w || c || neg || d!=r+o || (armed && !d) || (!armed && d)) error_bits|=E_SAMPLE;
    if (output_failed) error_bits|=E_OUTPUT;
    snprintf(line,sizeof line,
      "{\"type\":\"final\",\"structural_ok\":%s,\"clean\":%s,\"error_bits\":%u,"
      "\"delivered\":%"PRIu64",\"recorded\":%"PRIu64",\"overflow\":%"PRIu64","
      "\"unexpected\":%"PRIu64",\"wrong_tid\":%"PRIu64",\"clock_failures\":%"PRIu64","
      "\"overruns\":%"PRIu64",\"negative_overrun\":%"PRIu64",\"handler_replaced\":%d,"
      "\"mask_query_errno\":%d,\"final_mask_blocked\":%d,\"handler_query_errno\":%d,"
      "\"pending_query_errno\":%d,\"timer_get_errno\":%d,\"timer_interval_ns\":%"PRIu64","
      "\"timer_remaining_ns\":%"PRIu64",\"block_errno\":%d,\"disarm_errno\":%d,\"delete_errno\":%d,"
      "\"pending_before\":%d,\"pending_after\":%d,\"terminal_tid\":%d,\"dumped\":%"PRIu64","
      "\"maps_start_errno\":%d,\"maps_final_errno\":%d,\"clock_errno\":%d,"
      "\"disarm_cpu_before_ns\":%"PRIu64",\"disarm_cpu_after_ns\":%"PRIu64"}\n",
      error_bits ? "false":"true",(!error_bits && !ov && !pending_before && !pending_after) ? "true":"false",error_bits,
      d,r,o,u,w,c,ov,neg,replaced,mask_errno,mask_blocked,handler_errno,pending_errno,
      get_errno,actual_interval,remaining,block_errno,disarm_errno,delete_errno,
      pending_before,pending_after,terminal_tid,count,maps_start_errno,maps_final_errno,cpu_errno,
      disarm_cpu_before_ns,disarm_cpu_after_ns);
    emit(line);
    if (fsync(output_fd)) output_failed=1;
    if (close(output_fd)) output_failed=1;
    if (output_failed) dprintf(2,"OWNER_SAMPLER_ERROR output write/fsync/close failed\n");
    /* Do not unblock signal, restore disposition, or free any handler state. */
    errno=saved_errno;
}
