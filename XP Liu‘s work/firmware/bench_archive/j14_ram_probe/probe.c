#include <stdint.h>
#define REG(a) (*(volatile uint32_t *)(a))
#define TX (1u << 10)
#define RX (1u << 11)
extern void ets_delay_us(unsigned);
static inline uint32_t ticks(void) { uint32_t n; __asm__ volatile("rsr.ccount %0":"=a"(n)); return n; }
static inline void wait_tick(uint32_t target) { while ((int32_t)(ticks()-target)<0) {} }
static void usb_write(const char *p, unsigned n) {
    while(n) {
        unsigned block=n>60?60:n;
        while (!(REG(0x60038004)&2)) {}
        for(unsigned i=0;i<block;i++) REG(0x60038000)=(uint8_t)*p++;
        REG(0x60038004)=1;
        n-=block;
    }
}
static void send_query(const char *p,unsigned bit) {
    while(*p) {
        unsigned word=((uint8_t)*p++ << 1) | (1u<<9);
        uint32_t target=ticks();
        for(unsigned i=0;i<10;i++,word>>=1) {
            if(word&1) REG(0x60004008)=TX; else REG(0x6000400c)=TX;
            target+=bit; wait_tick(target);
        }
    }
}
static void capture(uint32_t duration,unsigned bit) {
    char buf[700];
    unsigned count=0;
    uint32_t end=ticks()+duration;
    while((int32_t)(end-ticks())>0) {
        if(REG(0x6000403c)&RX) continue;
        uint32_t t=ticks()+bit/2;
        wait_tick(t);
        if(REG(0x6000403c)&RX) continue;
        unsigned ch=0;
        for(unsigned i=0;i<8;i++) {
            t+=bit; wait_tick(t);
            if(REG(0x6000403c)&RX) ch|=1u<<i;
        }
        t+=bit; wait_tick(t);
        if((REG(0x6000403c)&RX) && count<sizeof(buf)) buf[count++]=ch;
    }
    if(count) usb_write(buf,count);
}
void probe(void) {
    ets_delay_us(200000);
    REG(0x60004008)=TX;
    REG(0x6000902c)=(1<<12)|(2<<10)|(1<<9);
    REG(0x60009030)=(1<<12)|(2<<10)|(1<<9)|(1<<8);
    REG(0x60004000+0x554+4*10)=256|(1<<10);
    REG(0x60004024)=TX;
    uint32_t before=ticks();
    ets_delay_us(1000);
    uint32_t per_ms=ticks()-before;
    unsigned bit=(per_ms*10+576)/1152;
    usb_write("J14 READY\n",10);
    const char *queries[]={"AT?\r\n","AT+GETVER?\r\n","AT+GETCFG?\r\n","AT+GETVER?\r\n"};
    for(unsigned k=0;k<4;k++) {
        send_query(queries[k],bit);
        capture(per_ms*520,bit);
    }
    for(unsigned k=0;k<6;k++) capture(per_ms*500,bit);
    usb_write("\nJ14 END\n",9);
    while(1) ets_delay_us(10000);
}
