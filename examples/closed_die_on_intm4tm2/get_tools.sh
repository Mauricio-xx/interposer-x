#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Fetch the six public repositories the test uses into tools/, each at the commit named here. Five are at
# release v2026.12.1. The KiCad plugin is newer: the plugin of that release does not run in KiCad 10.0.9.
set -eu
cd "$(dirname "$0")"
fetch() {  # <repository> <commit>
    git init --quiet "tools/$1"
    git -C "tools/$1" fetch --quiet --depth 1 "https://github.com/IHP-GmbH/$1.git" "$2"
    git -C "tools/$1" checkout --quiet --detach FETCH_HEAD
    echo "$1 $(git -C "tools/$1" rev-parse HEAD)"
}
fetch gds2kicad 27fafb334f3e0f0ccd4334ac5af2278c50d0b996
fetch OpenIntM4TM2 90c258ba5a57677aa1427a387f20b0633a1c5ce8
fetch IHP-Interconnect-IntM4TM2 e258d13ae04b58d8c808a2166a85f41945ba6592
fetch IHP-Open-ADK 30f7e13726298aed754b5862b40dca1cee4a5ada
fetch ADK-Tools 287bc58ba031608985ef21be001d29e5d2d0234c
fetch Chiplets-KiCad-Plugin 9bc781be84c4ec3efab1008625f31abeacb57813
