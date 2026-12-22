import sys
import time

import numpy as np

from emioapi._camera_backend import CameraFrame, CameraOptions
from emioapi._logging_config import emiologger


class RealSenseBackend:
    def __init__(self, camera_id: str | None = None):
        self.camera_id = camera_id
        self.intrinsics = None
        self._rs = None
        self._pipeline = None
        self._pointcloud = None

    @staticmethod
    def list_devices() -> list[str]:
        import pyrealsense2 as rs

        context = rs.context()
        return [device.get_info(rs.camera_info.serial_number) for device in context.devices]

    def open(self, options: CameraOptions) -> None:
        if self._pipeline is not None:
            self.close()

        import pyrealsense2 as rs

        self._rs = rs
        pipeline = rs.pipeline()
        config = rs.config()

        try:
            if self.camera_id is not None:
                config.enable_device(self.camera_id)

            wrapper = rs.pipeline_wrapper(pipeline)
            resolved = config.resolve(wrapper)
            device = resolved.get_device()

            config.enable_stream(rs.stream.depth, options.width, options.height, rs.format.z16, options.fps)
            config.enable_stream(rs.stream.color, options.width, options.height, rs.format.bgr8, options.fps)
            device.first_depth_sensor().set_option(rs.option.depth_units, 0.001)

            if sys.platform == "darwin":
                time.sleep(0.5)

            profile = pipeline.start(config)
            self._pipeline = pipeline
            self._pointcloud = rs.pointcloud()
            self.intrinsics = profile.get_stream(rs.stream.depth).as_video_stream_profile().get_intrinsics()
            self.camera_id = device.get_info(rs.camera_info.serial_number)
        except Exception:
            if self._pipeline is not None:
                try:
                    self.close()
                except Exception:
                    emiologger.exception("Failed to stop RealSense pipeline after open failure")
            raise

    def read(self) -> CameraFrame | None:
        if self._pipeline is None:
            raise RuntimeError("Camera backend is not open")

        frames = self._pipeline.wait_for_frames()
        depth = frames.get_depth_frame()
        color = frames.get_color_frame()
        if not depth or not color:
            return None

        return CameraFrame(
            color=np.asanyarray(color.get_data()),
            depth=np.asanyarray(depth.get_data()),
            intrinsics=self.intrinsics,
            native_data=depth,
        )

    def point_cloud(self, frame: CameraFrame) -> np.ndarray:
        points = self._pointcloud.calculate(frame.native_data)
        return np.asanyarray(points.get_vertices()).view(np.float32).reshape(-1, 3)

    def colorize_depth(self, frame: CameraFrame) -> np.ndarray:
        return np.asanyarray(self._rs.colorizer().colorize(frame.native_data).get_data())

    def close(self) -> None:
        pipeline = self._pipeline
        if pipeline is not None:
            try:
                pipeline.stop()
            finally:
                self._pipeline = None
                self._pointcloud = None
