#!/bin/bash

cat >.config <<EOF
CONFIG_DEVEL=y
CONFIG_TARGET_VERSION="4.0\"

CONFIG_TARGET_iopsys_brcm63xx_mips=y
CONFIG_TARGET_iopsys_brcm63xx_mips_dg301=y
CONFIG_TARGET_iopsys_brcm63xx_mips_dg301_inteno=y

# Build system options
CONFIG_CCACHE=y
CONFIG_BUILD_LOG=y

EOF


make genconfig


