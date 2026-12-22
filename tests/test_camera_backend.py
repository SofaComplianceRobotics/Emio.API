from unittest.mock import Mock, call, patch
from types import SimpleNamespace

import numpy as np
import pytest

from emioapi._camera_backend import CameraFrame, CameraOptions
from emioapi._depthcamera import DEFAULT_CAMERA_PARAMS, DepthCamera
from emioapi._realsense_backend import RealSenseBackend
from emioapi.emiocamera import EmioCamera
import emioapi.multiprocessemiocamera as multiprocessemiocamera


class FakeDepthBackend:
    camera_id = "fake-camera"
    intrinsics = object()

    def __init__(self):
        self.open_options = None
        self.opened_camera_id = None
        self.closed = False
        self.frame = CameraFrame(
            color=np.zeros((2, 2, 3), dtype=np.uint8),
            depth=np.ones((2, 2), dtype=np.uint16),
            intrinsics=self.intrinsics,
        )

    @staticmethod
    def list_devices():
        return ["fake-camera"]

    def open(self, options: CameraOptions):
        self.open_options = options
        self.opened_camera_id = self.camera_id

    def read(self):
        return self.frame

    def point_cloud(self, frame):
        return np.empty((0, 3))

    def colorize_depth(self, frame):
        return np.zeros((2, 2, 3), dtype=np.uint8)

    def close(self):
        self.closed = True


def test_depth_camera_delegates_capture_lifecycle_to_backend():
    backend = FakeDepthBackend()
    camera = DepthCamera(parameter=DEFAULT_CAMERA_PARAMS.copy(), backend=backend)
    position_estimator = Mock(initialized=True)

    with patch("emioapi._depthcamera.PositionEstimation", return_value=position_estimator):
        camera.open("requested-camera")

    assert backend.open_options == CameraOptions(width=640, height=480, fps=30)
    assert backend.opened_camera_id == "requested-camera"
    assert camera.camera_serial == "requested-camera"
    assert camera.get_frame()
    assert camera.frame is backend.frame.color
    assert camera.depth_frame is backend.frame.depth

    camera.close()
    assert backend.closed


def test_depth_processing_rejects_frames_without_depth():
    camera = DepthCamera(parameter=DEFAULT_CAMERA_PARAMS.copy(), backend=FakeDepthBackend())
    camera.frame = np.zeros((2, 2, 3), dtype=np.uint8)
    camera.depth_frame = None

    with pytest.raises(RuntimeError, match="does not provide depth frames"):
        camera.process_frame()


def test_emiocamera_passes_selected_serial_to_depth_camera():
    depth_camera = Mock(camera_serial="requested-camera")
    with patch("emioapi.emiocamera.DepthCamera", return_value=depth_camera):
        camera = EmioCamera()

    assert camera.open("requested-camera")
    depth_camera.open.assert_called_once_with("requested-camera")


def test_multiprocess_camera_keeps_constructor_serial(monkeypatch):
    class FakeManager:
        def list(self):
            return []

        def dict(self):
            return {}

    manager = FakeManager()
    monkeypatch.setattr(multiprocessemiocamera.multiprocessing, "Manager", lambda: manager)
    monkeypatch.setattr(multiprocessemiocamera.multiprocessing, "Lock", lambda: object())
    monkeypatch.setattr(
        multiprocessemiocamera.multiprocessing,
        "Value",
        lambda typecode, value: SimpleNamespace(value=value),
    )
    monkeypatch.setattr(multiprocessemiocamera.atexit, "register", lambda callback: None)

    camera = multiprocessemiocamera.MultiprocessEmioCamera(camera_serial="requested-camera")

    assert camera.camera_serial == "requested-camera"


def test_realsense_backend_handles_open_read_close_and_reopen():
    device = Mock()
    device.get_info.return_value = "camera-123"
    resolved = Mock()
    resolved.get_device.return_value = device
    config = Mock()
    config.resolve.return_value = resolved
    depth_intrinsics = object()
    profile = Mock()
    profile.get_stream.return_value.as_video_stream_profile.return_value.get_intrinsics.return_value = depth_intrinsics
    pipeline = Mock()
    pipeline.start.return_value = profile

    depth_data = np.ones((2, 2), dtype=np.uint16)
    color_data = np.zeros((2, 2, 3), dtype=np.uint8)
    depth_frame = Mock()
    depth_frame.get_data.return_value = depth_data
    color_frame = Mock()
    color_frame.get_data.return_value = color_data
    frames = Mock()
    frames.get_depth_frame.return_value = depth_frame
    frames.get_color_frame.return_value = color_frame
    pipeline.wait_for_frames.return_value = frames

    vertices = np.array([[1, 2, 3]], dtype=np.float32)
    points = Mock()
    points.get_vertices.return_value = vertices
    pointcloud = Mock()
    pointcloud.calculate.return_value = points
    colorized_depth = np.zeros((2, 2, 3), dtype=np.uint8)
    colorized = Mock()
    colorized.get_data.return_value = colorized_depth
    colorizer = Mock()
    colorizer.colorize.return_value = colorized

    rs = SimpleNamespace(
        pipeline=Mock(side_effect=[pipeline, pipeline]),
        config=Mock(return_value=config),
        pipeline_wrapper=Mock(),
        pointcloud=Mock(return_value=pointcloud),
        colorizer=Mock(return_value=colorizer),
        stream=SimpleNamespace(depth="depth", color="color"),
        format=SimpleNamespace(z16="z16", bgr8="bgr8"),
        option=SimpleNamespace(depth_units="depth_units"),
        camera_info=SimpleNamespace(serial_number="serial_number"),
        context=Mock(return_value=SimpleNamespace(devices=[device])),
    )

    with patch.dict("sys.modules", {"pyrealsense2": rs}):
        backend = RealSenseBackend("camera-123")
        assert backend.list_devices() == ["camera-123"]
        stale_pipeline = Mock()
        stale_pipeline.stop.side_effect = RuntimeError("device disconnected")
        backend._pipeline = stale_pipeline
        backend._pointcloud = Mock()
        with pytest.raises(RuntimeError, match="device disconnected"):
            backend.close()
        assert backend._pipeline is None
        assert backend._pointcloud is None

        backend.open(CameraOptions(width=640, height=480, fps=30))
        backend.open(CameraOptions(width=640, height=480, fps=30))
        assert pipeline.stop.call_count == 1
        frame = backend.read()
        np.testing.assert_array_equal(frame.color, color_data)
        np.testing.assert_array_equal(frame.depth, depth_data)
        assert frame.intrinsics is depth_intrinsics
        np.testing.assert_array_equal(backend.point_cloud(frame), vertices)
        np.testing.assert_array_equal(backend.colorize_depth(frame), colorized_depth)
        backend.close()

    config.enable_device.assert_has_calls([call("camera-123"), call("camera-123")])
    config.enable_stream.assert_has_calls([
        call("depth", 640, 480, "z16", 30),
        call("color", 640, 480, "bgr8", 30),
        call("depth", 640, 480, "z16", 30),
        call("color", 640, 480, "bgr8", 30),
    ])
    pointcloud.calculate.assert_called_once_with(depth_frame)
    colorizer.colorize.assert_called_once_with(depth_frame)
    assert pipeline.stop.call_count == 2
