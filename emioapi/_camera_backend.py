from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np


@dataclass(frozen=True)
class CameraOptions:
    width: int
    height: int
    fps: int


@dataclass(frozen=True)
class CameraFrame:
    color: np.ndarray
    depth: np.ndarray | None = None
    intrinsics: Any = None
    native_data: Any = None


class CameraBackend(Protocol):
    camera_id: str | None

    @staticmethod
    def list_devices() -> list[str]: ...

    def open(self, options: CameraOptions) -> None: ...

    def read(self) -> CameraFrame | None: ...

    def close(self) -> None: ...


class DepthCameraBackend(CameraBackend, Protocol):
    intrinsics: Any

    def point_cloud(self, frame: CameraFrame) -> np.ndarray: ...

    def colorize_depth(self, frame: CameraFrame) -> np.ndarray: ...
