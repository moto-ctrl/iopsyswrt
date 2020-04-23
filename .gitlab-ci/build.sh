#!/bin/bash



# parameters

# action : string, (normal build if empty, special action only otherwise)
# BUILD_PARALLEL : boolean 1/0/'', build as many cores as possible if true
# customer : string, customer to configure
# MAKEVERBOSE : boolean 1/0/'', build verbosely if true
# MODEL : string, board to build
# NOCOMPILE : boolean 1/0/'', stop build right after configure stage if true
# SOFTWARE_UPLOAD_PATH : string, where to upload the software

echo "Parameter action set to [${action}]"
echo "Parameter customer set to [${customer}]"
echo "Parameter MODEL set to [${MODEL}]"
echo "Parameter SOFTWARE_UPLOAD_PATH set to [${SOFTWARE_UPLOAD_PATH}]"


# variables

declare -a broadcom_boards
broadcom_boards=( \
        "dg400" "eg400" "sdx810_rg" "dg400prime" "f104w" \
        "cg300"  "eg300"  "dg301"  "dg301al"  "vg50" \
        "eg200"  "dg200"  "dg200al" \
        "dg150" \
        "dg150v2" \
#        "dg150alv2" \
)

declare -a mediatek_boards
mediatek_boards=( "ex400" "sdx810_ap" )

declare -a intel_boards
#intel_boards=( "easy350"  "easy550"  "speedport_smart3"  "norrland" )

declare -a all_boards
all_boards+=( "${broadcom_boards[@]}" "${mediatek_boards[@]}" "${intel_boards[@]}" )


# functions

function runverbose {
    echo
    echo "*"
    echo "***"
    echo "***** ==> Executing $@"
    echo "***"
    echo "*"
    echo
    $@
    local RC=$?
    echo
    echo "*** ==> $@ (RC=${RC})"
    echo
    return ${RC} # propagates return value
}


function build-board {
    local board=$1
    local customer=$2
    local RC=99

    echo "Building board ${board}"
    echo "Configuring for board ${board} and customer [${customer}]"
    runverbose ./iop genconfig -c ${board}
    RC=$?
    [[ ${RC} -ne 0 ]] && return ${RC}

    if [ $NOCOMPILE -eq 1 ]
    then
        echo "Not compiling by request via \$NOCOMPILE flag"
        return 0
    fi

    runverbose make package/feeds/broadcom/bcmkernel/clean
    RC=$?
    [[ ${RC} -ne 0 ]] && return ${RC}

    runverbose make -j1 download V=s
    RC=$?
    [[ ${RC} -ne 0 ]] && return ${RC}

    runverbose make -j1 tools/install ${make_opts}
    RC=$?
    if [ ${RC} -ne 0 ]
    then
        echo "re-running single-threaded verbose with -j1 V=s"
        runverbose make -j1 tools/install V=s
        [[ ${RC} -ne 0 ]] && return ${RC}
    fi

    runverbose make -j${NB_PROC} toolchain/install
    RC=$?
    if [ ${RC} -ne 0 ]
    then
        echo "re-running single-threaded verbose with -j1 V=s"
        runverbose make -j1 toolchain/install V=s
        RC=$?
        [[ ${RC} -ne 0 ]] && return ${RC}
    fi

    runverbose make -j${NB_PROC} ${make_opts}
    RC=$?
    if [ ${RC} -ne 0 ]
    then
        echo "re-running single-threaded verbose with -j1 V=s"
        runverbose make -j1 V=s
        RC=$?
        [[ ${RC} -ne 0 ]] && return ${RC}
    fi

    target=$(sed -n 's/^CONFIG_TARGET_BOARD="\(.*\)"/\1/p' .config)
    echo "target=${target}"

    subtarget=$(sed -n 's/^CONFIG_TARGET_SUBTARGET="\(.*\)"/\1/p' .config)
    echo "subtarget=${subtarget}"

    iopsys_version=$(grep CONFIG_TARGET_VERSION= .config | cut -d '=' -f2 | tr -d '"' | head -c 1)
    echo "iopsys_version=${iopsys_version}"

    access_level=$(git remote -v | grep -q http && echo public || echo private)
    echo "access_level=${access_level}"

}

function auto_feeds_conf {

    echo "Function auto_feeds_conf starting"
    exit 0
}

function build {
    if [ -z ${MAKEVERBOSE} ]
    then
        MAKEVERBOSE=""
    fi

    if [ -z ${MODEL} ]
    then
        MODEL=""
    fi

    if [ ${MAKEVERBOSE} -eq 1 ]
    then
        make_opt="V=s"
    else
        make_opt=""
    fi

    if [ ${BUILD_PARALLEL} == "1" ]
    then
        NB_PROC=$(nproc)
        echo "Build type is parallel (${NB_PROC} threads) where possible"
    else
        NB_PROC=1
        echo "Build type is single thread"
    fi

    echo "We are user $(id) in $(pwd)"

    echo "Enabled boards are: ${all_boards[@]}"

    brcm_last_profile=$(sed -n 's/^CONFIG_BCM_KERNEL_PROFILE="\(.*\)"/\1/p' .config)
    last_arch=$(sed -n 's/^CONFIG_ARCH="\(.*\)"/\1/p' .config)

    # prepare environment for building
    runverbose ./iop bootstrap
    RC=$?
    [[ ${RC} -ne 0 ]] && exit ${RC}

    runverbose ./iop feeds_update
    RC=$?
    [[ ${RC} -ne 0 ]] && exit ${RC}

    if [ ! -z ${MODEL} ]
    then
        echo "Building single board ${MODEL}"
        build-board ${MODEL} ${customer}
        RC=$?
        [[ ${RC} -ne 0 ]] && exit ${RC}
    else
        echo "Building all boards ${all_boards[@]}"
        for board in "${all_boards[@]}"
        do
            build_board_cmd="build-board ${board} ${customer}"
            echo "Executing $build-board-cmd"
            $build_board_cmd
            RC=$?
            [[ ${RC} -ne 0 ]] && exit ${RC}
        done
    fi

    echo "*** All done!"
    exit 0
}

function run_auto_feeds_conf {
    runverbose ./iop bootstrap
    RC=$?
    [[ ${RC} -ne 0 ]] && exit ${RC}

    runverbose ./iop auto_feeds_conf
    RC=$?
    [[ ${RC} -ne 0 ]] && exit ${RC}

}

# main part
case "${action}" in
    ""|"build")
        build
        ;;
    "auto_feeds_conf")
        run_auto_feeds_conf
        ;;
    *)
        echo "Unknow action ${action}"
        exit 1
        ;;
esac

