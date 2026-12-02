// SPDX-License-Identifier: BSD-3-Clause
#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <iterator>

namespace psm::p8 {
inline bool certificates() {
  static const bool enabled=std::getenv("P8_CERT")!=nullptr;
  return enabled;
}
struct CertificateCounts {
  size_t cleanup=0, skipped=0, connect=0, chain=0;
};
inline thread_local CertificateCounts count;

// In a coordinatewise monotone row each later point is at least as far along
// each oriented axis. Adjacent separation certifies the entire suffix.
template<class Row>
bool separatedMonotone(const Row& row, int radius, bool check_distance_precision=false) {
  auto it=row.begin();
  if(it==row.end())return true;
  auto first=(*it)->getPoint(), prev=first;
  int y_sign=0;
  for(++it;it!=row.end();++it){
    const auto point=(*it)->getPoint();
    const int64_t dx=int64_t(point.x())-prev.x();
    const int64_t dy=int64_t(point.y())-prev.y();
    const int sign=(dy>0)-(dy<0);
    if(dx<0 || (sign && y_sign && y_sign!=sign) ||
       std::max(dx,std::abs(dy))<=radius)return false;
    if(sign)y_sign=sign;
    prev=point;
  }
  // Integer squared distances then fit exactly in binary64.
  constexpr int64_t bound=int64_t(1)<<25;
  return !check_distance_precision ||
    (int64_t(prev.x())-first.x()<bound && std::abs(int64_t(prev.y())-first.y())<bound);
}
struct CertificateScope {
  CertificateCounts previous=count;
  CertificateScope(){count={};}
  ~CertificateScope(){
    if(certificates() && std::getenv("P8_AUDIT"))
      std::fprintf(stderr,"P8_CERT_ROWS %zu %zu %zu %zu\n",count.cleanup,count.skipped,count.connect,count.chain);
    count=previous;
  }
};
}
