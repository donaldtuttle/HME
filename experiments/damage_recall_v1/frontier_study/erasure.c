/* Systematic Cauchy erasure code. Each 16-byte cell contains eight
 * little-endian GF(2^16) symbols. Payloads are always opaque bytes.
 * Inputs have fixed lengths as checked by erasure.py. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { K = 15795, P = 846, N = K+P, ORDER = 65535, WIDTH = 8 };
typedef struct { uint32_t l[WIDTH]; } LogCell;
typedef struct { uint16_t v[WIDTH]; } Cell;

static uint32_t lg[65536];
static uint16_t inverse_lg[65536], power[3*ORDER];

/* Run once at library load. Generator 2 modulo x^16 + x^12 + x^3 + x + 1.
 * Two copies implement addition of logarithms modulo 65535 without a branch.
 * The last block is zero so log(0) + log(a) also gives a zero product. */
int cauchy_init(void) {
    uint32_t x=1;
    for (int e=0; e<ORDER; ++e) {
        if (e && x==1) return -1;
        power[e]=power[e+ORDER]=(uint16_t)x;
        lg[x]=(uint32_t)e;
        inverse_lg[x]=e ? (uint16_t)(ORDER-e) : 0;
        x <<= 1;
        if (x & 65536) x ^= 0x1100b;
    }
    lg[0]=2*ORDER;
    return x==1 ? 0 : -1;
}

static inline Cell readcell(const uint8_t *b) {
    Cell result;
    for (int t=0;t<WIDTH;t++) result.v[t]=(uint16_t)(b[2*t] | ((uint16_t)b[2*t+1]<<8));
    return result;
}

static inline void writecell(uint8_t *b, Cell c) {
    for (int t=0;t<WIDTH;t++) {
        b[2*t]=(uint8_t)c.v[t];
        b[2*t+1]=(uint8_t)(c.v[t]>>8);
    }
}

static inline LogCell tolog(Cell c) {
    LogCell result;
    for (int t=0;t<WIDTH;t++) result.l[t]=lg[c.v[t]];
    return result;
}

static inline Cell scale(Cell c, int log_factor) {
    for (int t=0;t<WIDTH;t++) c.v[t]=power[log_factor+lg[c.v[t]]];
    return c;
}

/* Compute sum_j src[j]/(x XOR y[j]) in eight parallel field lanes. */
static Cell transform(int x, const LogCell *restrict src, const uint16_t *restrict y, int n) {
    uint32_t a=0,b=0,c=0,d=0,e=0,f=0,g=0,h=0;
    for (int j=0;j<n;j++) {
        const uint16_t *p=power+inverse_lg[x ^ y[j]];
        const uint32_t *l=src[j].l;
        a^=p[l[0]]; b^=p[l[1]]; c^=p[l[2]]; d^=p[l[3]];
        e^=p[l[4]]; f^=p[l[5]]; g^=p[l[6]]; h^=p[l[7]];
    }
    Cell result={{a,b,c,d,e,f,g,h}};
    return result;
}

/* Encode the first K cells of an N-cell buffer in place. */
int cauchy_encode(uint8_t *code) {
    LogCell *data=malloc(K*sizeof *data);
    uint16_t y[K];
    if (!data) return -2;
    for (int j=0;j<K;j++) {
        y[j]=(uint16_t)j;
        data[j]=tolog(readcell(code+16*j));
    }
    for (int i=K;i<N;i++) writecell(code+16*i,transform(i,data,y,K));
    free(data);
    return 0;
}

/* Log of prod_h (u + other[h]) / prod_{k: own[k]!=u} (u + own[k]).
 * Addition and subtraction are both XOR. Arguments are distinct coordinates. */
static int log_weight(int u, const uint16_t *own, const uint16_t *other, int q) {
    int exponent=0;
    for (int k=0;k<q;k++) {
        exponent+=(int)lg[u^other[k]];
        if (own[k]!=u) exponent-=(int)lg[u^own[k]];
    }
    exponent%=ORDER;
    return exponent<0 ? exponent+ORDER : exponent;
}

/* bad contains one indicator per cell, supplied by the erasure channel.
 * Only data are recovered. Missing input values are never inspected. */
int cauchy_recover(const uint8_t *code, const uint8_t *bad, uint8_t *dst) {
    uint16_t missing[P], parity[P], known[K];
    int q=0,k=0,r=0,total=0;
    for (int j=0;j<N;j++) if (bad[j]) ++total;
    if (total>P) return -1;
    for (int j=0;j<K;j++) {
        if (bad[j]) missing[q++]=(uint16_t)j;
        else {
            known[k++]=(uint16_t)j;
            memcpy(dst+16*j,code+16*j,16);
        }
    }
    if (q==0) return 0;
    for (int j=K;j<N && r<q;j++) if (!bad[j]) parity[r++]=(uint16_t)j;
    if (r!=q) return -1;
    LogCell *data=malloc(k*sizeof *data);
    if (!data) return -2;
    for (int j=0;j<k;j++) data[j]=tolog(readcell(code+16*known[j]));
    LogCell residual[P];
    for (int i=0;i<q;i++) {
        int x=parity[i];
        Cell p=readcell(code+16*x);
        Cell c=transform(x,data,known,k);
        for (int t=0;t<WIDTH;t++) c.v[t]^=p.v[t];
        residual[i]=tolog(scale(c,log_weight(x,parity,missing,q)));
    }
    free(data);
    /* The inverse has the transposed Cauchy form with one diagonal scaling
     * on each side. The first scaling is already in residual[]. */
    for (int j=0;j<q;j++) {
        int y=missing[j];
        Cell c=transform(y,residual,parity,q);
        writecell(dst+16*y,scale(c,log_weight(y,missing,parity,q)));
    }
    return 0;
}
