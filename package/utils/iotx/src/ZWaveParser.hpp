#ifndef ZWaveParser_hpp
#define ZWaveParser_hpp

#include <stdio.h>
#include "ZwaveSensor.hpp"
#include <string>
#include <stdio.h>
#include <iostream>
#include "Time.hpp"
#include <fstream>
#include <iostream>
#include "JSON.h"

using namespace std;


ZwaveSensor parseMosquittoMsg(string mosquittoData);


#endif /* ZWaveParser_hpp */
