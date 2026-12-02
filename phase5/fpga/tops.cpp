// Codes encode a row rank and an endpoint update (-1/+1) or point query.
void incidence_sweep(const int codes[4096], unsigned char flags[4096], int n, bool reset) {
#pragma HLS INTERFACE ap_memory port=codes
#pragma HLS INTERFACE ap_memory port=flags
    static int fine[512][16];
#pragma HLS ARRAY_PARTITION variable=fine complete dim=2
    static int coarse[513];
    if(reset) {
    for(int b=0;b<512;b++) {
#pragma HLS PIPELINE II=1
        for(int j=0;j<16;j++) fine[b][j]=0;
        coarse[b]=0;
    }
    coarse[512]=0;
    }
    int output=0;
    for(int k=0;k<n;k++) {
        int code=codes[k], rank=code>>2, block=rank>>4;
        int delta=(code&3)-1;
        if(delta) {
            fine[block][rank&15]+=delta;
            for(int i=block+1;i<=512;i+=i&-i) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=10
                coarse[i]+=delta;
            }
        } else {
            int count=0;
            for(int j=0;j<16;j++) {
#pragma HLS UNROLL
                if(j<=(rank&15)) count+=fine[block][j];
            }
            for(int i=block;i;i-=i&-i) {
#pragma HLS LOOP_TRIPCOUNT min=0 max=9
                count+=coarse[i];
            }
            flags[output++]=count>=2;
        }
    }
}

void rail_screen(const double dv[4096],const double magnitude[4096],const double ratio[4096],
                 const double margin[4096],unsigned char accepted[4096],int n) {
#pragma HLS INTERFACE ap_memory port=dv
#pragma HLS INTERFACE ap_memory port=magnitude
#pragma HLS INTERFACE ap_memory port=ratio
#pragma HLS INTERFACE ap_memory port=margin
#pragma HLS INTERFACE ap_memory port=accepted
    for(int i=0;i<n;i++) {
#pragma HLS PIPELINE II=1
        accepted[i]=dv[i]*magnitude[i]<margin[i]*ratio[i];
    }
}
