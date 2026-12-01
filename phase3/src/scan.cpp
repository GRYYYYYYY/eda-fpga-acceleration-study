// Rectangular material sweep. Output maximal visible fragments in a query rectangle.
#include <Python.h>
#include <algorithm>
#include <array>
#include <map>
#include <set>
#include <tuple>
#include <vector>

using Interval = std::pair<long,long>;
using Label = std::tuple<int,long,long>;
using Event = std::tuple<long,int,Interval>;

static PyObject* scan(PyObject*, PyObject* args) {
    PyObject* shapes;
    int axis, distance;
    long begin, end, low, high;
    if (!PyArg_ParseTuple(args, "Oiillll", &shapes,&axis,&distance,&begin,&end,&low,&high)) return nullptr;
    PyObject* seq = PySequence_Fast(shapes, "expected rectangle list");
    if (!seq) return nullptr;
    std::vector<Event> events;
    for (Py_ssize_t i=0; i<PySequence_Fast_GET_SIZE(seq); ++i) {
        auto* box=PySequence_Fast_GET_ITEM(seq,i);
        long x,y,u,v;
        if (!PyArg_ParseTuple(box,"llll",&x,&y,&u,&v)) { Py_DECREF(seq); return nullptr; }
        if (axis) {std::swap(x,y); std::swap(u,v);}
        x=std::max(begin,x); u=std::min(end,u);
        if (x>=u || y>=v || v<low-1 || y>high+distance+1) continue;
        events.emplace_back(x,1,Interval(y,v));
        events.emplace_back(u,-1,Interval(y,v));
    }
    Py_DECREF(seq);
    std::sort(events.begin(),events.end());
    std::multiset<Interval> active;
    std::map<Label,std::vector<Interval>> output;
    long pairs=0, evaluations=0, normal_edges=0;
    for(size_t i=0; i<events.size();) {
        long x=std::get<0>(events[i]);
        do {
            const auto &[coord,sign,key]=events[i++];
            if(sign>0) active.insert(key);
            else active.erase(active.find(key));
        } while (i<events.size() && std::get<0>(events[i])==x);
        if (i==events.size()) break;
        long next=std::get<0>(events[i]);
        auto interval=[&](int kind,long a,long b) {
            ++pairs;
            if(a<low || a>=high) return;
            ++evaluations;
            if(b-a>=distance) return;
            auto &runs=output[{kind,a,b}];
            if(!runs.empty() && runs.back().second==x) runs.back().second=next;
            else runs.emplace_back(x,next);
        };
        bool first=true;
        long a=0,b=0;
        for (auto [l,h]:active) {
            normal_edges+=2;
            if(first){a=l;b=h;first=false;}
            else if(l<=b) b=std::max(b,h);
            else {interval(0,a,b); interval(1,b,l); a=l; b=h;}
        }
        if(!first) interval(0,a,b);
    }
    PyObject *frags=PyList_New(0);
    for(const auto &[key,runs]:output) {
        auto [kind,a,b]=key;
        for(auto [l,h]:runs) {
            auto *item=Py_BuildValue("(iillll)",axis,kind,a,b,l,h);
            PyList_Append(frags,item); Py_DECREF(item);
        }
    }
    return Py_BuildValue("(Nlll)",frags,(long)events.size()+normal_edges,pairs,evaluations);
}
static PyMethodDef methods[]={{"scan",scan,METH_VARARGS,"Evaluate one directed scan."},{nullptr,nullptr,0,nullptr}};
static PyModuleDef module={PyModuleDef_HEAD_INIT,"p3scan",nullptr,-1,methods};
PyMODINIT_FUNC PyInit_p3scan(){return PyModule_Create(&module);}
