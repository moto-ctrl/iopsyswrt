#include "ZWaveParser.hpp"
#include <syslog.h>


using namespace std;


ZwaveSensor parseMosquittoMsg(string mosquittoData)
{
    
    
    
    JSONObject root;
    
    //cout << "<<-- Parsing message: -->> \n";
    
    string line;
    string cmd;
    string jsonMsg;
    wstring jsonMsgWString;
    long timestamp = 0;
    double dataValue = 0;
    wstring type;
    wstring scale;
    
    line = mosquittoData;
    
    
    std::string::size_type i = line.find("{");
    
    if (i != std::string::npos){
        
        cmd = line.substr(0,i);
        jsonMsg = line;
        jsonMsg.erase(0,i);
        
    }
    
    std::wstring wsTmp(jsonMsg.begin(), jsonMsg.end());
    
    jsonMsgWString = wsTmp;
    
    
    //we put everything in syslog
    string smessage = "--*zwave*--" +cmd +jsonMsg.c_str()+"--*zwave*--";
    syslog(LOG_INFO, "%s", smessage.c_str());
    
    
    // we are only interested in the "hemma" object
    if (cmd.find("obj/house/hemma/") != std::string::npos)
    {
        //cout << '\n';
        //cout << cmd << '\n';
        //cout << jsonMsg << '\n';
        //cout << '\n';
        
        // Parse it, print if the test is good/bad
        if(jsonMsg != "")
        {
            JSONValue *value = JSON::Parse(jsonMsg.c_str());
            
            // Retrieve the main object
            
            if (value->IsObject() == false)
            {
                cout << "The root element is not an object, did you change the example?\r\n";
            }
            else
            {
                root = value->AsObject();
                
                // Retrieving a string
                if (root.find(L"timestamp") != root.end())
                {
                    timestamp =root[L"timestamp"]->AsNumber();
                    //cout << "timestamp:\r\n";
                    //cout << "------------\r\n";
                    //cout << timestamp;
                    //cout << "\r\n\r\n";
                }
                
                if (root.find(L"value") != root.end())
                {
                    
                    if(root[L"value"]->IsBool())
                    {
                        if(root[L"value"]->AsBool() == false)
                            dataValue = 0;
                        else
                            dataValue = 1;
                    }
                    
                    else
                        dataValue = root[L"value"]->AsNumber();
                    //cout << "value:\r\n";
                    //cout << "------------\r\n";
                    //cout << dataValue;
                    //cout << "\r\n\r\n";
                    
                }
                
                if (root.find(L"type") != root.end())
                {
                    if( root[L"type"]->IsString() == true)
                    {
                        
                        type = root[L"type"]->AsString();
                        
                        //cout << "type:\r\n";
                        //cout << "------------\r\n";
                        //wcout << type;
                        //cout << "\r\n\r\n";
                    }
                }
                
                if (root.find(L"scale") != root.end())
                {
                    
                    
                    if( root[L"scale"]->IsString() == true)
                    {
                        
                        scale =root[L"scale"]->AsString();
                        
                        //cout << "scale:\r\n";
                        //cout << "------------\r\n";
                        //wcout << scale;
                        //cout << "\r\n\r\n";
                    }
                }
            }
            
            // Clean up
            delete value;
            
        }
        
        
        ZwaveSensor zws(cmd, dataValue,timestamp,type,scale,jsonMsgWString);
        
        return zws;
        
    }
    
    ZwaveSensor zws("", 0,0,type,scale,jsonMsgWString);
    
    return zws;
}