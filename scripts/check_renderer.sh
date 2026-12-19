# Sourced after session_env. CPU rendering is the default; GPU remains opt-in.
mode="${SHOW_RENDERER:-software}"
unset GALLIUM_DRIVER LIBGL_ALWAYS_INDIRECT
case "$mode" in
 software)
    unset MESA_LOADER_DRIVER_OVERRIDE
    export LIBGL_ALWAYS_SOFTWARE=1
    echo 'SOFTWARE rendering: CPU load may be high.'
    ;;
 gpu|auto)
    unset LIBGL_ALWAYS_SOFTWARE
    if ! command -v glxinfo >/dev/null; then
        echo 'Install mesa-utils to verify rendering: sudo apt install mesa-utils'; return 1
    fi
    if ! renderer_output=$(glxinfo -B 2>&1); then
        echo "$renderer_output"; echo 'Graphics context failed. No simulation started.'; return 1
    fi
    echo "$renderer_output" | grep -E 'Device:|Accelerated:|OpenGL renderer'
    if echo "$renderer_output" | grep -Eiq 'llvmpipe|softpipe|Accelerated: no'; then
        if [[ "$mode" == gpu ]]; then
            echo 'GPU mode blocked: OpenGL is still software-rendered.'
            echo 'No Gazebo processes started. To explicitly accept CPU rendering: SHOW_RENDERER=software bash run-gazebo-only.sh'
            return 1
        fi
        echo 'WARNING: auto mode detected software rendering.'
    fi
    ;;
 *) echo 'SHOW_RENDERER must be gpu, auto, or software'; return 1;;
esac
