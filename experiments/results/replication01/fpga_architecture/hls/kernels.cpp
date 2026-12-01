#include "kernels.h"
static int maximum(int a,int b){return a>b?a:b;}
// Inputs share one layer and one halo-expanded tile. Output bit j names a candidate.
void tile_join(const RectRec a[32],const RectRec b[32],uint32_t out[32],
               int na,int nb,int ox,int oy,int side,int gap){
#pragma HLS INTERFACE ap_memory port=a
#pragma HLS INTERFACE ap_memory port=b
#pragma HLS INTERFACE ap_memory port=out
    RectRec right[32];
    load_right:for(int j=0;j<32;++j){
#pragma HLS PIPELINE II=1
        right[j]=b[j];
    }
    left:for(int i=0;i<32;++i){
        auto q=a[i];uint32_t mask=0;
        right_scan:for(int j=0;j<32;++j){
#pragma HLS PIPELINE II=1
            auto r=right[j];
            int x=maximum(q.x,r.x), y=maximum(q.y,r.y);
            int dx=maximum(0,maximum(q.x-r.u,r.x-q.u));
            int dy=maximum(0,maximum(q.y-r.v,r.y-q.v));
            if(i<na && j<nb && q.id<r.id && q.net!=r.net &&
               x>=ox && x<ox+side && y>=oy && y<oy+side && dx<=gap && dy<=gap)
                mask|=uint32_t(1)<<j;
        }
        out[i]=mask;
    }
}
// One first-word primitive. A run ending at the word boundary needs a follow-up.
void word_run(const uint64_t words[256],const uint8_t offsets[256],uint8_t lengths[256]){
#pragma HLS INTERFACE ap_memory port=words
#pragma HLS INTERFACE ap_memory port=offsets
#pragma HLS INTERFACE ap_memory port=lengths
    scan:for(int i=0;i<256;++i){
#pragma HLS PIPELINE II=1
        unsigned p=offsets[i]&63;
        uint64_t w=words[i];bool color=(w>>(63-p))&1;
        uint64_t changes=(color?~w:w)&(~uint64_t(0)>>p);
        lengths[i]=(changes?__builtin_clzll(changes):64)-p;
    }
}
