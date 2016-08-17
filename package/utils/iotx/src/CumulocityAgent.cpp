#include "CumulocityAgent.hpp"
#include "ZwaveSensor.hpp"
#include <sstream>
#include <syslog.h>

using namespace std;

int cumulocitySend(ZwaveSensor zwavedata, ConfigHandler cf)
{
    
    int result = -1;
    
    cout << "cmd: " << zwavedata.cmd;
    cout << "\n";
    
    
    if (zwavedata.cmd.find("switch") != string::npos) {
        
        if(zwavedata.cmd.find("set/obj/house/hemma/") == string::npos)
            result = cumulocityHandleEvent(zwavedata, cf, "Switch");
    }
    
    if (zwavedata.cmd.find("power") != string::npos) {
        
        result = cumulocityHandleEvent(zwavedata, cf, "Power");
    }
    
    if (zwavedata.cmd.find("sensor_binary") != string::npos) {
        
        result = cumulocityHandleEvent(zwavedata, cf, "Binary");
    }
    
    if (zwavedata.cmd.find("luminance") != string::npos) {
        
        result = cumulocityHandleMeasurement(zwavedata, cf, "c8y_LightMeasurement");
    }
    
    if (zwavedata.cmd.find("air_temperature") != string::npos) {
        
        result = cumulocityHandleMeasurement(zwavedata,  cf, "c8y_TemperatureMeasurement");
    }
    
    
    if (zwavedata.cmd.find("alarm_water") != string::npos) {
        
        result = cumulocityHandleAlarm(zwavedata, cf, "alarm_water");
    }
    
    
    
    return result;
    
}

int cumulocityHandleMeasurement(ZwaveSensor zwavedata, ConfigHandler cf, string measurementType)
{
    
    Time t3;
    t3.setUNIXTimestamp(zwavedata.unixTimestamp);
    
    std::string name = zwavedata.cmd;
    std::string s = "obj/house/";
    
    std::string::size_type i = name.find(s);
    
    if (i != std::string::npos)
        name.erase(i, s.length());
    
    string msg = "{\"" +name +"\": {";
    
    if (measurementType.find("c8y_TemperatureMeasurement") != string::npos) {
        
        std::ostringstream strs;
        strs << zwavedata.value;;
        std::string str = strs.str();
        
        msg += "\"T\": { \"value\":"+str +", \"unit\": \"C\" }";
        msg += "},\"time\":\"";
        msg += t3.getISO8601Format();
        
        msg +="\",\"source\": {\"id\":\"" +cf.deviceID   +"\" }, \"type\": \"c8y_TemperatureMeasurement\"}";
    }
    
    
    if (measurementType.find("c8y_LightMeasurement") != string::npos) {
        
        std::ostringstream strs;
        strs << zwavedata.value;;
        std::string str = strs.str();
        
        msg += "\"e\": { \"value\":"+str +", \"unit\": \"lux\" }";
        msg += "},\"time\":\"";
        msg += t3.getISO8601Format();
        
        msg +="\",\"source\": {\"id\":\"" +cf.deviceID   +"\" }, \"type\": \"c8y_LightMeasurement\"}";
    }
    
    
    cout << "msg: ";
    cout << "\n";
    cout << msg;
    cout << "\n";
    
    
    return cumulocitySendMeasurement(msg, cf);
    
}


int cumulocityHandleEvent(ZwaveSensor zwavedata, ConfigHandler cf, string eventType)
{
    
    Time t3;
    t3.setUNIXTimestamp(zwavedata.unixTimestamp);
    
    string msg = "{ \"source\": { \"id\":\"" +cf.deviceID +"\" },";
    
    msg += "\"type\": \""+eventType  +"Event " +zwavedata.cmd +"\",\"text\":";
    //msg += "\"type\": \"Switch Event \",\"text\":";
    
    std::ostringstream strs;
    strs << zwavedata.value;;
    std::string str = strs.str();
    
    
    std::string t = zwavedata.cmd;
    std::string s = "obj/house/";
    
    std::string::size_type i = t.find(s);
    
    if (i != std::string::npos)
        t.erase(i, s.length());
    
    msg += "\""+eventType +": " +t +" value "+str;
    msg += "\",\"time\":\"";
    msg += t3.getISO8601Format();
    msg += "\"}";
    
    cout << "msg: ";
    cout << "\n";
    cout << msg;
    cout << "\n";
    
    return cumulocitySendEvent(msg, cf);
    
}


int cumulocitySendEvent(string content, ConfigHandler cf)
{
    
    CURL *curl;
    CURLcode res;
    struct curl_slist *list = NULL;
    
    string auth ="Authorization: Basic " +cf.basicAuth +"=";
    list = curl_slist_append(list, auth.c_str());
    list = curl_slist_append(list, "Accept: application/vnd.com.nsn.cumulocity.event+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Content-Type: application/vnd.com.nsn.cumulocity.event+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Cache-Control: no-cache");
    
    //cout << "\n" << (long)strlen(content.c_str());
    
    
    curl = curl_easy_init();
    if(curl) {
        
        //
        /* ask libcurl to show us the verbose output */
        //curl_easy_setopt(curl, CURLOPT_VERBOSE, 1L);
        //curl_easy_setopt(curl, CURLOPT_PROXY, "localhost:8888");
        
        
        string url = "http://" +cf.cumulocityDomain +".cumulocity.com/event/events";

        
        curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
        
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, list);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, content.c_str());
        
        /* if we don't provide POSTFIELDSIZE, libcurl will strlen() by
         itself */
        curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, content.length());
        
        /* Perform the request, res will get the return code */
        res = curl_easy_perform(curl);
        /* Check for errors */
        if(res != CURLE_OK){
            fprintf(stderr, "curl_easy_perform() failed: %s\n",
                    curl_easy_strerror(res));
            
            return -1;
        }
        /* always cleanup */
        curl_easy_cleanup(curl);
        curl_slist_free_all(list); /* free the list again */
    }
    
    
    return 0;
}


int cumulocitySendMeasurement(string content, ConfigHandler cf)
{
    
    CURL *curl;
    CURLcode res;
    struct curl_slist *list = NULL;
    
    string auth ="Authorization: Basic " +cf.basicAuth +"=";
    list = curl_slist_append(list, auth.c_str());
    list = curl_slist_append(list, "Accept: application/vnd.com.nsn.cumulocity.measurement+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Content-Type: application/vnd.com.nsn.cumulocity.measurement+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Cache-Control: no-cache");
    
    //cout << "\n" << (long)strlen(content.c_str());
    
    
    curl = curl_easy_init();
    if(curl) {
        
        //Debugging on MAC with Charles
        
        /* ask libcurl to show us the verbose output */
        //curl_easy_setopt(curl, CURLOPT_VERBOSE, 1L);
        //curl_easy_setopt(curl, CURLOPT_PROXY, "localhost:8888");
        
        
        string url = "http://" +cf.cumulocityDomain +".cumulocity.com/measurement/measurements";
        
        
        curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
        
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, list);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, content.c_str());
        
        /* if we don't provide POSTFIELDSIZE, libcurl will strlen() by
         itself */
        curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, content.length());
        
        /* Perform the request, res will get the return code */
        res = curl_easy_perform(curl);
        /* Check for errors */
        if(res != CURLE_OK){
            fprintf(stderr, "curl_easy_perform() failed: %s\n",
                    curl_easy_strerror(res));
            
            return -1;
        }
        /* always cleanup */
        curl_easy_cleanup(curl);
        curl_slist_free_all(list); /* free the list again */
    }
    
    
    return 0;
}



int cumulocityHandleAlarm(ZwaveSensor zwavedata, ConfigHandler cf, string alarmType)
{
    
    Time t3;
    t3.setUNIXTimestamp(zwavedata.unixTimestamp);
    
    
    std::string t = zwavedata.cmd;
    std::string s = "obj/house/";
    
    std::string::size_type i = t.find(s);
    
    if (i != std::string::npos)
        t.erase(i, s.length());
    
    
    
    string msg = "{ \"source\": { \"id\":\"" +cf.deviceID +"\" },";
    
    msg += "\"type\": \""+alarmType  + "\",\"text\": \" "+t +"\",";
    
    msg += "\"severity\": \"MAJOR\",";
    msg += "\"status\": \"ACTIVE\",";
    
    msg += "\"time\":\"";
    msg += t3.getISO8601Format();
    msg += "\"}";
    
    cout << "msg: ";
    cout << "\n";
    cout << msg;
    cout << "\n";
    
    return cumulocitySendAlarm(msg, cf);
    
}


int cumulocitySendAlarm(string content, ConfigHandler cf)
{
    
    CURL *curl;
    CURLcode res;
    struct curl_slist *list = NULL;
    
    string auth ="Authorization: Basic " +cf.basicAuth +"=";
    list = curl_slist_append(list, auth.c_str());
    list = curl_slist_append(list, "Accept: application/vnd.com.nsn.cumulocity.alarm+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Content-Type: application/vnd.com.nsn.cumulocity.alarm+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Cache-Control: no-cache");
    
    
    curl = curl_easy_init();
    if(curl) {
        
        //
        /* ask libcurl to show us the verbose output */
        //curl_easy_setopt(curl, CURLOPT_VERBOSE, 1L);
        //curl_easy_setopt(curl, CURLOPT_PROXY, "localhost:8888");
        
        string url = "http://" +cf.cumulocityDomain +".cumulocity.com/alarm/alarms";
        
        curl_easy_setopt(curl, CURLOPT_URL, url.c_str());
        
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, list);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, content.c_str());
        
        /* if we don't provide POSTFIELDSIZE, libcurl will strlen() by
         itself */
        curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, content.length());
        
        /* Perform the request, res will get the return code */
        res = curl_easy_perform(curl);
        /* Check for errors */
        if(res != CURLE_OK){
            fprintf(stderr, "curl_easy_perform() failed: %s\n",
                    curl_easy_strerror(res));
            
            return -1;
        }
        /* always cleanup */
        curl_easy_cleanup(curl);
        curl_slist_free_all(list); /* free the list again */
    }
    
    
    return 0;
}

void curlExample(){
    
    CURL *curl;
    CURLcode res;
    struct curl_slist *list = NULL;
    
    list = curl_slist_append(list, "Authorization: Basic c3VydS5kaXNzYW5haWtlQGhpbWluZHMuY29tOkFwZWxzaW41NTU=");
    list = curl_slist_append(list, "Accept: application/vnd.com.nsn.cumulocity.measurement+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Content-Type: application/vnd.com.nsn.cumulocity.measurement+json; charset=UTF-8; ver=0.9");
    list = curl_slist_append(list, "Cache-Control: no-cache");
    
    string content = "{\"c8y_TemperatureMeasurement\":{\"T\":{\"value\":20.23,\"unit\":\"C\"}},\"time\":\"2016-06-09T16:30:00.123+02:00\",\"source\":{\"id\":\"10322\"},\"type\":\"c8y_PTCMeasurement\"}";
    
    
    cout << "\n";
    cout << "\n";
    
    cout << content;
    cout << "\n";
    
    //cout << "\n" << (long)strlen(content.c_str());
    
    
    curl = curl_easy_init();
    if(curl) {
        
        //
        /* ask libcurl to show us the verbose output */
        //curl_easy_setopt(curl, CURLOPT_VERBOSE, 1L);
        //curl_easy_setopt(curl, CURLOPT_PROXY, "localhost:8888");
        
        
        
        curl_easy_setopt(curl, CURLOPT_URL, "https://himinds.cumulocity.com/measurement/measurements/");
        
        curl_easy_setopt(curl, CURLOPT_HTTPHEADER, list);
        curl_easy_setopt(curl, CURLOPT_POSTFIELDS, content.c_str());
        
        /* if we don't provide POSTFIELDSIZE, libcurl will strlen() by
         itself */
        curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, content.length());
        
        /* Perform the request, res will get the return code */
        res = curl_easy_perform(curl);
        /* Check for errors */
        if(res != CURLE_OK)
            fprintf(stderr, "curl_easy_perform() failed: %s\n",
                    curl_easy_strerror(res));
        
        /* always cleanup */
        curl_easy_cleanup(curl);
        curl_slist_free_all(list); /* free the list again */
    }
}




