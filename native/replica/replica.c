/* Page hashes of the replica's memory and its picture in the page's format. Hashes: the same as page_hash in firmware/emerald-replica/fast.S. Project code. */
#include <stdint.h>
#include <string.h>
#define API __declspec(dllexport)
static uint32_t page_hash(const uint8_t*p,uint32_t bytes){
 uint32_t a=0,b=0;
 for(uint32_t g=0;g<bytes/32;g++){
  for(int i=0;i<8;i++,p+=4){uint32_t w;memcpy(&w,p,4);a=(a^w)*0x9e3779b1u;b=w+((b>>25)|(b<<7));}
  a^=a>>15;b+=b<<7;
 }
 return a^(b*0x9e3779b1u);
}
API void gbm_page_hashes(const uint8_t*state,const uint32_t*offset,const uint32_t*bytes,uint32_t n,uint32_t*out){
 for(uint32_t i=0;i<n;i++)out[i]=page_hash(state+offset[i],bytes[i]);
}
/* 240x160 RGB565 as mGBA gives it to BGR555 as the web page expects it. */
API void gbm_picture(const uint8_t*raw,uint32_t pitch,uint16_t*out){
 for(int y=0;y<160;y++){const uint16_t*p=(const uint16_t*)(raw+y*pitch);
  for(int x=0;x<240;x++){unsigned v=p[x];*out++=(uint16_t)((v>>11)|((v>>1)&0x3e0)|((v&31)<<10));}}
}
