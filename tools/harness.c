#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/core/serialize.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/sio.h>
#include <mgba/internal/arm/arm.h>
#include <mgba-util/vfs.h>
#include <mgba-util/memory.h>
#include <mgba-util/audio-buffer.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void quiet(struct mLogger* l, int c, enum mLogLevel level, const char* fmt, va_list args) {
    if (level == mLOG_FATAL || level == mLOG_ERROR) { vfprintf(stderr, fmt, args); fputc('\n', stderr); }
}

/* GameCube side of the JOY Bus link (used by the e-Reader+ "tsuushin" download). */
static struct GBASIODriver joyPort;
static void joyStep(struct mCore* core, unsigned steps) { while (steps--) core->step(core); }
static int joyCommand(struct mCore* core, int cmd, uint8_t* data) {
    joyPort.p=&((struct GBA*)core->board)->sio;
    return GBASIOJOYSendCommand(&joyPort,cmd,data);
}
static uint32_t joyRead(struct mCore* core, unsigned steps, uint8_t* stat) {
    uint8_t d[5]={0}; joyCommand(core,JOY_TRANS,d); joyStep(core,steps);
    if (stat) *stat=d[4];
    return d[0]|(d[1]<<8)|(d[2]<<16)|((uint32_t)d[3]<<24);
}
static uint8_t joyWrite(struct mCore* core, unsigned steps, uint32_t v) {
    uint8_t d[5]={v,v>>8,v>>16,v>>24,0}; joyCommand(core,JOY_RECV,d); joyStep(core,steps); return d[0];
}
/* Upload a file with the e-Reader+ firmware protocol (IRQ handler at 0803A844). */
static int joySend(struct mCore* core, const unsigned char* buf, size_t size, unsigned steps) {
    uint8_t d[5]={0}, stat=0;
    joyCommand(core,JOY_RESET,d); joyStep(core,steps);
    uint32_t magic=joyRead(core,steps,&stat);
    printf("joy magic=%08x stat=%02x\n",magic,stat);
    if (magic!=0x4a415350) return 0;           /* "PSAJ" */
    joyWrite(core,steps,magic);
    joyCommand(core,JOY_POLL,d); joyStep(core,steps);
    if (d[2]!=0x30) { printf("joy no data phase stat=%02x\n",d[2]); return 0; }
    size_t padded=(size+3)&~(size_t)3;         /* Pikmin 2 sends (len+3)&~3 */
    joyWrite(core,steps,(uint32_t)padded);
    uint32_t echo=joyRead(core,steps,&stat);
    if (echo!=padded) { printf("joy bad length echo %08x\n",echo); return 0; }
    for (size_t i=0;i<padded;i+=4) {
        uint32_t w=0;                              /* padding bytes are zero */
        for (int b=0;b<4;b++) if (i+b<size) w|=(uint32_t)buf[i+b]<<(8*b);
        joyWrite(core,steps,w);
    }
    return 1;
}
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#define HARNESS_EXPORT EMSCRIPTEN_KEEPALIVE
#else
#define HARNESS_EXPORT
#endif

static struct mCore* core;
static mColor* pixels;
static struct mLogger logger = {.log=quiet};

/* Load a ROM; 0 on success. Native: argv[1]. WebAssembly: a path in MEMFS. */
HARNESS_EXPORT int harness_open(const char* rom) {
    if (core) { core->deinit(core); core=NULL; }
    mLogSetDefaultLogger(&logger);
    core=mCoreFind(rom);
    if (!core || !core->init(core)) return 3;
    mCoreInitConfig(core, NULL);
    mCoreConfigSetDefaultValue(&core->config,"idleOptimization","ignore");
    mCoreConfigSetDefaultIntValue(&core->config,"volume",256);
    mCoreLoadConfig(core);
    if (!pixels) pixels=calloc(240*160,sizeof(mColor));
    core->setVideoBuffer(core,pixels,240);
    if (!mCoreLoadFile(core,rom)) return 4;
    core->reset(core);
    return 0;
}

/* Run one script line; 0 = ok, -1 = quit, >0 = error code (as before). */
HARNESS_EXPORT int harness_command(const char* line) {
        char cmd[64],path[4000];
        unsigned n=0,keys=0,addr=0,value=0;
        if (sscanf(line,"%63s",cmd)!=1) return 0;
        if (!strcmp(cmd,"battery")) {
            sscanf(line,"%*s %3999[^\n]",path);
            struct VFile* f=VFileOpen(path,O_RDWR|O_CREAT);
            if (!f || !core->loadSave(core,f)) return 13;
        } else if (!strcmp(cmd,"joy")) {
            char sub[16]={0}; uint8_t d[5]={0};
            sscanf(line,"%*s %15s %x",sub,&value);
            if (!strcmp(sub,"reset")) { joyCommand(core,JOY_RESET,d); printf("joy reset %02x%02x stat=%02x\n",d[0],d[1],d[2]); }
            else if (!strcmp(sub,"poll")) { joyCommand(core,JOY_POLL,d); printf("joy poll %02x%02x stat=%02x\n",d[0],d[1],d[2]); }
            else if (!strcmp(sub,"read")) { uint8_t st; uint32_t v=joyRead(core,0,&st); printf("joy read %08x stat=%02x\n",v,st); }
            else if (!strcmp(sub,"write")) { printf("joy write stat=%02x\n",joyWrite(core,0,value)); }
            else return 14;
        } else if (!strcmp(cmd,"joysend")) {
            unsigned steps=2000;
            sscanf(line,"%*s %3999s %u",path,&steps);
            FILE* f=fopen(path,"rb"); if(!f)return 15;
            static unsigned char data[1<<20]; size_t sz=fread(data,1,sizeof(data),f); fclose(f);
            printf("joysend %s\n",joySend(core,data,sz,steps)?"ok":"failed");
        } else if (!strcmp(cmd,"read16")) {
            sscanf(line,"%*s %x",&addr);
            printf("read16 %08x=%04x\n",addr,core->busRead16(core,addr));
        } else if (!strcmp(cmd,"read32")) {
            sscanf(line,"%*s %x",&addr);
            printf("read32 %08x=%08x\n",addr,core->busRead32(core,addr));
        } else if (!strcmp(cmd,"dump")) {
            unsigned length=0;
            sscanf(line,"%*s %x %x %3999s",&addr,&length,path);
            FILE* f=fopen(path,"wb"); if(!f)return 16;
            for(unsigned i=0;i<length;i++) fputc(core->rawRead8(core,addr+i,-1),f);
            fclose(f);
        } else if (!strcmp(cmd,"read8")) {
            sscanf(line,"%*s %x",&addr);
            printf("read8 %08x=%02x\n",addr,core->busRead8(core,addr));
        } else if (!strcmp(cmd,"load")) {
            sscanf(line,"%*s %3999[^\n]",path);
            struct VFile* f=VFileOpen(path,O_RDONLY);
            if (!f || !mCoreLoadStateNamed(core,f,0)) return 5;
            f->close(f);
        } else if (!strcmp(cmd,"save")) {
            sscanf(line,"%*s %3999[^\n]",path);
            struct VFile* f=VFileOpen(path,O_RDWR|O_CREAT|O_TRUNC);
            if (!f || !mCoreSaveStateNamed(core,f,0)) return 6;
            f->close(f);
        } else if (!strcmp(cmd,"scan")) {
            sscanf(line,"%*s %3999[^\n]",path);
            FILE* f=fopen(path,"rb"); if(!f)return 7;
            unsigned char data[65536]; size_t sz=fread(data,1,sizeof(data),f); fclose(f);
            struct GBACartEReader* ereader=&((struct GBA*)core->board)->memory.ereader;
            /* mGBA's scanline reader reads up to ~120 bytes past dots[] on the last
             * rows. Native mmap page padding makes those zeros; WebAssembly's heap
             * would not. Allocate explicit zero padding so every build agrees. */
            if (!ereader->dots) ereader->dots=anonymousMemoryMap(EREADER_DOTCODE_SIZE+0x1000);
            GBACartEReaderScan(ereader,data,sz);
        } else if (!strcmp(cmd,"run")) {
            sscanf(line,"%*s %u %x",&n,&keys); core->setKeys(core,keys);
            for(unsigned i=0;i<n;++i) core->runFrame(core);
        } else if (!strcmp(cmd,"audio") || !strcmp(cmd,"audio_switch")) {
            unsigned switch_frame=~0u, switch_keys=0;
            if (!strcmp(cmd,"audio_switch"))
                sscanf(line,"%*s %u %u %x %3999[^\n]",&n,&switch_frame,&switch_keys,path);
            else sscanf(line,"%*s %u %3999[^\n]",&n,path);
            FILE* f=fopen(path,"wb"); if(!f)return 10;
            core->setKeys(core,0);
            struct mAudioBuffer* buffer=core->getAudioBuffer(core);
            mAudioBufferClear(buffer);
            for(unsigned i=0;i<n;++i) {
                core->setKeys(core,i>=switch_frame && i-switch_frame<4 ? switch_keys : 0);
                core->runFrame(core);
                int16_t samples[4096];
                size_t count=mAudioBufferRead(buffer,samples,2048);
                fwrite(samples,sizeof(int16_t)*2,count,f);
            }
            fclose(f);
            printf("audio_sample_rate=%u\n",core->audioSampleRate(core));
        } else if (!strcmp(cmd,"until")) {
            sscanf(line,"%*s %x %u",&addr,&n);
            struct ARMCore* cpu=core->cpu;
            while(n-- && (unsigned)cpu->gprs[15]!=addr) core->step(core);
            printf("until pc=%08x remaining=%u\n",cpu->gprs[15],n);
        } else if (!strcmp(cmd,"write")) {
            sscanf(line,"%*s %x %x",&addr,&value); core->busWrite32(core,addr,value);
        } else if (!strcmp(cmd,"write8")) {
            sscanf(line,"%*s %x %x",&addr,&value); core->busWrite8(core,addr,value);
        } else if (!strcmp(cmd,"hash")) {
            uint32_t hash=2166136261u;
            for(int i=0;i<240*160;i++) { hash^=pixels[i];hash*=16777619u; }
            printf("hash=%08x\n",hash);
        } else if (!strcmp(cmd,"fuzz")) {
            unsigned length=0,frames=0;
            sscanf(line,"%*s %3999s %x %x %u",path,&addr,&length,&frames);
            FILE* f=fopen(path,"rb"); if(!f)return 11;
            size_t stateSize=core->stateSize(core);
            void* state=malloc(stateSize);
            if(!state || fread(state,1,stateSize,f)!=stateSize)return 12;
            fclose(f);
            core->loadState(core,state);
            for(unsigned j=0;j<frames;j++)core->runFrame(core);
            uint32_t baseline=2166136261u;
            for(int j=0;j<240*160;j++){baseline^=pixels[j];baseline*=16777619u;}
            printf("fuzz_baseline=%08x\n",baseline);
            for(unsigned i=0;i<length;i++) {
                core->loadState(core,state);
                if(core->busRead8(core,addr+i)!=0)continue;
                core->busWrite8(core,addr+i,1);
                for(unsigned j=0;j<frames;j++)core->runFrame(core);
                uint32_t hash=2166136261u;
                for(int j=0;j<240*160;j++){hash^=pixels[j];hash*=16777619u;}
                if(hash!=baseline)printf("fuzz_change=%08x:%08x\n",addr+i,hash);
            }
            free(state);
        } else if (!strcmp(cmd,"shot")) {
            sscanf(line,"%*s %3999[^\n]",path);
            FILE* f=fopen(path,"wb"); if(!f)return 8;
            fprintf(f,"P6\n240 160\n255\n");
            for(int i=0;i<240*160;i++) { unsigned char rgb[3]={pixels[i]&255,(pixels[i]>>8)&255,(pixels[i]>>16)&255}; fwrite(rgb,1,3,f); }
            fclose(f);
        } else if (!strcmp(cmd,"status")) {
            struct ARMCore* cpu=core->cpu;
            printf("pc=%08x cpsr=%08x frame=%u\n",cpu->gprs[15],cpu->cpsr.packed,core->frameCounter(core));
        } else if (!strcmp(cmd,"reset")) core->reset(core);
        else if (!strcmp(cmd,"quit")) return -1;
        else { fprintf(stderr,"Unknown command: %s\n",line);return 9; }
        fflush(stdout);
        return 0;
}

#ifndef __EMSCRIPTEN__
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    int r=harness_open(argv[1]);
    if (r) return r;
    char line[4096];
    while (fgets(line,sizeof(line),stdin)) {
        r=harness_command(line);
        if (r<0) break;
        if (r) return r;
    }
    core->deinit(core);free(pixels);return 0;
}
#endif
