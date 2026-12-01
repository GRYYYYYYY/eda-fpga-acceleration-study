#pragma once
#include <stdint.h>
struct RectRec {int x,y,u,v,net,id;};
void tile_join(const RectRec a[32],const RectRec b[32],uint32_t out[32],
               int na,int nb,int ox,int oy,int side,int gap);
void word_run(const uint64_t words[256],const uint8_t offsets[256],uint8_t lengths[256]);
