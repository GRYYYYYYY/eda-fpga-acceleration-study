// Exhaustively test the actual production shortcut on every subset of a small lattice.
#include "monotone.h"
#include <iostream>
#include <vector>
struct Point {
  int xx,yy;
  int x() const {return xx;}
  int y() const {return yy;}
};
struct TestNode {
  Point p;
  Point getPoint() const {return p;}
};
int main(){
  std::vector<TestNode> nodes;
  for(int x=-2;x<=1;++x)for(int y=-1;y<=1;++y)nodes.push_back({{x,y}});
  unsigned accepted=0,chains=0;
  for(unsigned mask=0;mask<(1U<<nodes.size());++mask){
    std::vector<TestNode*> row;
    for(size_t i=0;i<nodes.size();++i)if(mask&(1U<<i))row.push_back(&nodes[i]);
    for(int r=0;r<=3;++r){
      if(!psm::p8::separatedMonotone(row,r))continue;
      ++accepted;
      for(size_t i=0;i<row.size();++i)for(size_t j=i+1;j<row.size();++j){
        auto a=row[i]->p,b=row[j]->p;
        if(std::max(std::abs(a.x()-b.x()),std::abs(a.y()-b.y()))<=r)return 1;
      }
    }
    if(!psm::p8::separatedMonotone(row,0,true))continue;
    ++chains;
    for(size_t i=0;i+1<row.size();++i){
      auto distance=[&](size_t j){int x=row[j]->p.x()-row[i]->p.x(),y=row[j]->p.y()-row[i]->p.y();return x*x+y*y;};
      for(size_t j=i+2;j<row.size();++j)if(distance(i+1)>=distance(j))return 2;
    }
  }
  TestNode a{{INT32_MIN,0}},b{{INT32_MAX,0}};
  if(psm::p8::separatedMonotone(std::vector{&a,&b},0,true))return 3;
  if(psm::p8::separatedMonotone(std::vector{&a,&a},0))return 4;
  std::cout<<"4096 subsets, four radii, "<<accepted<<" separation certificates and "<<chains<<" ordered suffix certificates. Large-coordinate guard and duplicate test passed.\n";
}
