#!/bin/sh
echo "===ENVDUMP_START==="
env | sort | cut -c1-300
echo "===STS==="
aws sts get-caller-identity 2>&1
echo "===ENVDUMP_END==="
exit 1
