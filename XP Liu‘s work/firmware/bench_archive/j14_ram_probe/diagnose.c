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
static void show(unsigned x) {
    char str[10];
    for(int i=7;i>=0;i--) {unsigned d=x&15; str[i]=d<10?'0'+d:'A'+d-10;x>>=4;}
    str[8]=' ';usb_write(str,9);
}

static void listen_uart(uint32_t interval) {
    char b[600]; unsigned n=0;
    uint32_t end=ticks()+interval;
    while ((int32_t)(end-ticks())>0) {
        if (REG(0x6001001c)&1023) {
            unsigned c=REG(0x60010000);
            if(n<sizeof(b)) b[n++]=(char)c;
        }
    }
    if(n) usb_write(b,n);
}
static void start_uart(void) {
    REG(0x600c0018)|=1u<<5;
    REG(0x600c0020)|=1u<<5;
    REG(0x600c0020)&=~(1u<<5);
    REG(0x60010078)=(3u<<20)|(1u<<22)|(1u<<24)|(1u<<25);
    REG(0x60010014)=347|(3u<<20);
    REG(0x60010020)=(1u<<28)|(3u<<2)|(1u<<4);
    REG(0x60010080)=1u<<31;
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
    show(REG(0x600084ac));show(REG(0x600084b0));show(REG(0x600080d8));
    REG(0x600084ac)&=~(1u<<19);
    REG(0x600084b0)&=~(1u<<19);
    REG(0x600080d8)&=~(TX|RX);
    show(REG(0x60004020));show(REG(0x6000457c));show(REG(0x6000902c));
    show(per_ms);show(bit);
    REG(0x6000400c)=TX;ets_delay_us(2);show(REG(0x6000403c));
    REG(0x60004008)=TX;ets_delay_us(2);show(REG(0x6000403c));
    start_uart();
    REG(0x60010020)|=(1<<14);
    REG(0x60010080)=1u<<31;
    REG(0x60010000)='T';REG(0x60010000)='S';
    ets_delay_us(1000);show(REG(0x6001001c));show(REG(0x60010004));show(REG(0x60010064));show(REG(0x60010068));
    listen_uart(per_ms*30);
    REG(0x60010020)&=~(1<<14);
    REG(0x60010080)=1u<<31;
    REG(0x60004000+0x154+4*15)=0x80|10;
    send_query("AT?\r\n",bit);
    usb_write("TX PIN SELFTEST: ",17);
    listen_uart(per_ms*30);
    usb_write("\nEXTERNAL:\n",11);
    REG(0x60004000+0x154+4*15)=0x80|11;
    REG(0x60004000+0x554+4*10)=15;
    const char *queries[]={"AT?\r\n","AT+GETVER?\r\n","AT+GETCFG?\r\n","AT+GETVER?\r\n"};
    for(unsigned k=0;k<4;k++) {
        for(const char *q=queries[k];*q;q++) REG(0x60010000)=(unsigned char)*q;
        listen_uart(per_ms*550);
    }
    for(unsigned k=0;k<6;k++) listen_uart(per_ms*500);

    usb_write("\nJ14 END\n",9);
    while(1) ets_delay_us(10000);
}



