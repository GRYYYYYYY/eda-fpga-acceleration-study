#include "odb/db.h"
#include "odb/dbShape.h"
#include <fstream>
#include <tcl.h>
#include <vector>
static int dump(void*,Tcl_Interp*,int n,const char* args[]){
  if(n!=3)return TCL_ERROR;
  auto* db=odb::dbDatabase::getDatabase(std::stoul(args[1]));
  std::ofstream out(args[2]);
  for(auto* net:db->getChip()->getBlock()->getNets()){
    auto* wire=net->getWire();
    if(!wire)continue;
    odb::dbWireShapeItr iter;
    iter.begin(wire);
    odb::dbShape shape;
    while(iter.next(shape)){
      std::vector<odb::dbShape> parts;
      if(shape.isVia()) odb::dbShape::getViaBoxes(shape,parts);
      else parts.push_back(shape);
      for(auto& part:parts){
        auto layer=part.getTechLayer()->getName();
        if(layer!="mcon" && layer!="met1")continue;
        auto b=part.getBox();
        out<<layer<<' '<<b.xMin()<<' '<<b.yMin()<<' '<<b.xMax()<<' '<<b.yMax()<<'\n';
      }
    }
  }
  return out ? TCL_OK:TCL_ERROR;
}
extern "C" int Extract_Init(Tcl_Interp* i){ Tcl_CreateCommand(i,"export_layers",dump,nullptr,nullptr); return TCL_OK;}
