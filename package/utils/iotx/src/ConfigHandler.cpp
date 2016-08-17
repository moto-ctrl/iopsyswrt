//
//  ConfigHandler.cpp
//  basics
//
//  Created by Suru Dissanaike on 21/06/16.
//  Copyright © 2016 Suru Dissanaike. All rights reserved.
//
#include "ConfigHandler.hpp"
#include <iostream>
#include <fstream>
#include <syslog.h>

using namespace std;


int ConfigHandler::initilizeConfig(std::string path)
{
    
    string line;
    ifstream myfile (path.c_str());
    if (myfile.is_open())
    {
        while ( getline (myfile,line) )
        {
            cout << line << '\n';
            
            if(line.find("basicAuth") != string::npos)
            {
                std::string t = line;
                std::string s = "basicAuth=";
                
                std::string::size_type i = t.find(s);
                
                if (i != std::string::npos)
                    t.erase(i, s.length());
                basicAuth = t;
            }
            
            
            if(line.find("deviceID") != string::npos)
            {
                std::string t = line;
                std::string s = "deviceID=";
                
                std::string::size_type i = t.find(s);
                
                if (i != std::string::npos)
                    t.erase(i, s.length());
                deviceID = t;
            }

            if(line.find("cumulocityDomain") != string::npos)
            {
                std::string t = line;
                std::string s = "cumulocityDomain=";
                
                std::string::size_type i = t.find(s);
                
                if (i != std::string::npos)
                    t.erase(i, s.length());
                cumulocityDomain = t;
            }
            
            if(line.find("mqttBroker") != string::npos)
            {
                std::string t = line;
                std::string s = "mqttBroker=";
                
                std::string::size_type i = t.find(s);
                
                if (i != std::string::npos)
                    t.erase(i, s.length());
                mqttBroker = t;
            }
            
            
        }
        myfile.close();
    }
    
    else{
        
        string msg = "Unable to open configuration file config file path:" +path;
        
        syslog(LOG_ERR, "%s", msg.c_str());
        
        cout << msg;
        
        return -1;
    }
    
    
    myfile.close();
    
    return 0;
}
