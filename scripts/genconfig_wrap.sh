#!/bin/bash

function genconfig {
    ./scripts/gen_config.py "$@"
}
register_command "genconfig" "Generate configuration for board and customer"
