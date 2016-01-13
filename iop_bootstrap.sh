#!/bin/bash

replace_parent()
{
    new_commit=$(git cat-file commit "$1" | sed -e "2i parent $2" |  git hash-object -t commit -w --stdin)
    git replace "$1" "$new_commit"
}


setup_remotes()
{
    echo "setup OpenWRT tracking branch"
    git remote add attitude_adjustment git://git.openwrt.org/12.09/openwrt.git
    git remote add barrier_breaker	   git://git.openwrt.org/14.07/openwrt.git
    git remote add chaos_calmer	   git://git.openwrt.org/15.05/openwrt.git
    git remote add trunk		   git://git.openwrt.org/openwrt.git

    git remote update
}

replace_parent_commits()
{
    # attitude adjustment
    replace_parent 5c105d9f3fd086aff195d3849dcf847d6b0bd927 6cbbbeda8d738345a638578835f761dca65dfb18

    # barrier breaker
    replace_parent e345c9a2776ec9591febe232a4f1b7d77ad67b57 d303b27af5dd2ba4166316211cf065865f94a4c0

    # chaos calmer
    replace_parent 0b2e2546ec93da6f699f29d9a5706661b35fce77 28239659a10cf96da8a929c7bcddd3775d110ed1
}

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


setup_remotes
replace_parent_commits
get_feeds

