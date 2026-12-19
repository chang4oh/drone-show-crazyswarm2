# Shared rendering selection for Gazebo and RViz. Preserve WSLg display settings.
export SHOW_RENDERER="${SHOW_RENDERER:-software}"
if [[ "$SHOW_RENDERER" == software ]]; then
    unset GALLIUM_DRIVER MESA_LOADER_DRIVER_OVERRIDE LIBGL_ALWAYS_INDIRECT
    export LIBGL_ALWAYS_SOFTWARE=1
else
    unset LIBGL_ALWAYS_SOFTWARE
    if [[ -d /mnt/wslg ]]; then
        # Driver selection is a request, not evidence of GPU acceleration.
        export MESA_LOADER_DRIVER_OVERRIDE="${MESA_LOADER_DRIVER_OVERRIDE:-d3d12}"
        export MESA_D3D12_DEFAULT_ADAPTER_NAME="${DRONE_GPU_ADAPTER:-NVIDIA}"
    fi
fi
