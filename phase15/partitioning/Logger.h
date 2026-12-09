#pragma once
#include <bits/stdc++.h>
namespace utl {
constexpr int PAR=0;
struct Logger {
    template<class... T> void info(T&&...) {}
    template<class... T> void warn(T&&...) {}
    template<class... T> void report(T&&...) {}
    template<class... T> void setDebugLevel(T&&...) {}
    template<class... T> bool debugCheck(T&&...) {return false;}
    template<class... T> void error(int,int,const char* what,T&&...) {throw std::runtime_error(what);}
};
}
#define debugPrint(...) do {} while(false);
