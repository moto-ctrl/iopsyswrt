#ifndef Time_hpp
#define Time_hpp

#include <stdio.h>
#include <string>

class Time
{
    private :
    int hour;
    int minute;
    int second;
    long uts;
    
    public:
    //with default value
    Time(const int h= 0, const int m = 0, int s = 0);
    void setTime( const int h, const int m, const int s);
    void print() const;
    bool equals(const Time&);
    void setUNIXTimestamp(const long unixTimestamp);
    long getUNIXTimestamp();
    std::string getISO8601Format();
    
};



#endif /* Time_hpp */
