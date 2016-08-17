#ifndef ZwaveSensor_hpp
#define ZwaveSensor_hpp

#include <stdio.h>
#include <string>

struct ZwaveSensor
{
    std::string cmd;
    double value;
    long unixTimestamp;
    std::wstring type;
    std::wstring scale;
    std::wstring jsonMsg;
    
    ZwaveSensor(std::string c, double v, long uTs, std::wstring t,std::wstring s,std::wstring j)
    {
        cmd = c;
        value = v;
        unixTimestamp= uTs;
        type = t;
        scale = s;
        jsonMsg = j;
        
    }

};


#endif /* ZwaveSensor_hpp */
