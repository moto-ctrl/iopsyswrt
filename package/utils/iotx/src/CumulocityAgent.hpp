#ifndef CumulocityAgent_hpp
#define CumulocityAgent_hpp

#include <stdio.h>
#include <iostream>
#include <string>
#include <curl/curl.h>
#include "ZwaveSensor.hpp"
#include "Time.hpp"
#include <string>
#include "ConfigHandler.hpp"

using namespace std;


int cumulocitySend(ZwaveSensor zwavedata, ConfigHandler cf);

int cumulocityHandleEvent(ZwaveSensor zwavedata, ConfigHandler cf, string eventType);
int cumulocitySendEvent(string content, ConfigHandler cf);

int cumulocityHandleAlarm(ZwaveSensor zwavedata, ConfigHandler cf, string eventType);
int cumulocitySendAlarm(string content, ConfigHandler cf);

int cumulocityHandleMeasurement(ZwaveSensor zwavedata,   ConfigHandler cf,string measurementType);
int cumulocitySendMeasurement(string content,  ConfigHandler cf);

#endif /* CumulocityAgent_hpp */
