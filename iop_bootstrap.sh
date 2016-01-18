#!/bin/bash

get_feeds()
{
    ./scripts/feeds update
    ./scripts/feeds install -a 
    ./scripts/feeds uninstall asterisk18
    ./scripts/feeds install -f -p juci -a
    ./scripts/feeds install -f -p intenoprivate
    ./scripts/feeds install -f -p intenotargets
    ./scripts/feeds install -p intenotargets iopsys-brcm63xx-mips
    ./scripts/feeds install -p intenotargets iopsys-brcm63xx-arm
}

get_feeds

