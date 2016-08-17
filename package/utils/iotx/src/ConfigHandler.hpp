#ifndef ConfigHandler_hpp
#define ConfigHandler_hpp

#include <stdio.h>
#include <string>

class ConfigHandler
{
        
public:
 
    int initilizeConfig(std::string path);
    std::string deviceID;
    std::string basicAuth;
    std::string cumulocityDomain;
    std::string mqttBroker;
};



#endif /* ConfigHandler_hpp */
