#include <iostream>
#include "Time.hpp"
#include <fstream>
#include <iostream>
#include "JSON.h"
#include <curl/curl.h>
#include <string>
#include "CumulocityAgent.hpp"
#include "ZWaveParser.hpp"
#include "ConfigHandler.hpp"
#include <syslog.h>

using namespace std;

//#define DEBUG_OSX

int inputDataFromMosquitto(ConfigHandler cf)
{
    
    FILE *in;
    
    char buff[512];
    
    
    
    //OS X
#ifdef DEBUG_OSX
    if(!(in = popen("/usr/local/bin/mosquitto_sub -v -h 192.168.2.1 -t \\#", "r"))){
        return 1;
    }
    
#else
    //OpenWRT
    if(!(in = popen("mosquitto_sub -v -t \\#", "r"))){
        return 1;
    }
#endif
    
    
    while(fgets(buff, sizeof(buff), in)!=NULL){
        
        string str(buff);
        
        ZwaveSensor zws = parseMosquittoMsg(str);
        
        if(zws.cmd.compare("") != 0 ){
            cumulocitySend(zws, cf);
            
            std::wstring w = zws.jsonMsg;
            
            std::string str( w.begin(), w.end() );
            
            //OS X
#ifdef DEBUG_OSX
            string pub = "/usr/local/bin/mosquitto_pub -h mqtt.rhod.in -u intenomqtt -P onetni -t \"" +cf.deviceID +"/"+zws.cmd +"\" -m '" +str +"'";
            
            cout << "---";
            cout << "pub:"  +pub;
            cout << "---";
#else
            string pub = "mosquitto_pub -h mqtt.rhod.in -u intenomqtt -P onetni -t \"" +cf.deviceID +"/"+zws.cmd +"\" -m '" +str +"'";
            cout << "---";
            cout << "pub:"  +pub;
            cout << "---";
            
            
#endif
            
            if(cf.mqttBroker.compare("true") == 0){
                system(pub.c_str());
                syslog(LOG_INFO, "%s", pub.c_str());
            }
        }
        
        //cout << buff;
    }
    pclose(in);
    
    return 0;
    
}



int main(int argc, const char * argv[]) {
    
    
    
    openlog("iotx", LOG_PID|LOG_CONS, LOG_USER);
    
    syslog(LOG_INFO, "iotx started");
    cout << "iotx started";
    
    
    
    ConfigHandler cf;
    
    //OS X
    
    
#ifdef DEBUG_OSX
    if(cf.initilizeConfig("/Users/sudi/Dropbox/cumulocity/etc/iotx/iotx.config") == 0)
        return inputDataFromMosquitto(cf);
    else
        return 1;
#else
    if(cf.initilizeConfig("/etc/iotx/iotx.config") == 0)
    {
        inputDataFromMosquitto(cf);
    }
    else
    {
        closelog();
        return 1;
    }
#endif
    
    
    return 0;
}





