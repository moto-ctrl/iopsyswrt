#include "Time.hpp"
#include <iostream>
#include <iomanip>
#include <ctime>
#include "Time.hpp"
#include <syslog.h>

using namespace std;


Time::Time(const int h, const int m, const int s): hour(h), minute(m),second(s){}

void Time::setTime(const int h, const int m, const int s)
{
    hour = h;
    minute = m;
    second = s;
}

void Time::setUNIXTimestamp(const long unixTimestamp)
{
    uts = unixTimestamp;
    
}


long Time:: getUNIXTimestamp()
{
    return uts;
}

string Time::getISO8601Format()
{
    string str;
    long unixTimestamp = getUNIXTimestamp();
    
    const time_t rawtime = (const time_t)unixTimestamp;
    
    struct tm * dt;
    char timestr[30];
    char buffer [30];
    
    dt = localtime(&rawtime);
    
    // use any strftime format spec here
    //2016-06-09T14:40:00.123+02:00
    strftime(timestr, sizeof(timestr), "%Y-%m-%dT%H:%M:%S.000+02:00", dt);
    
    sprintf(buffer,"%s", timestr);
    std::string stdBuffer(buffer);
    return stdBuffer;
    
}

void Time::print() const
{
    
    cout << setw(2) << setfill('0') << hour << ":"
    << setw(2) << setfill('0') << minute << ":"
    << setw(2) << setfill('0') << second << "\n";
}

bool Time::equals(const Time &otherTime)
{
    if(hour == otherTime.hour
       && minute == otherTime.minute
       && second == otherTime.second)
        return true;
    else
        return false;
}