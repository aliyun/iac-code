"""Override ROS routing in one CI runtime, without replacing API responses."""

from __future__ import annotations

import re
from typing import Any


def validate_ros_endpoint(endpoint: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?", endpoint):
        raise ValueError("--ros-endpoint must be a hostname without scheme, port, path or credentials")
    return endpoint.lower()


class RosEndpointResolver:
    def __init__(self, delegate: Any, endpoint: str, requests: list[dict[str, str]]) -> None:
        self._delegate = delegate
        self._endpoint = validate_ros_endpoint(endpoint)
        self._requests = requests

    def __getattr__(self, name: str) -> Any:
        return getattr(self._delegate, name)

    async def resolve(self, contract: Any, region_id: str, credential: Any, **kwargs: Any) -> Any:
        is_ros = contract.product.casefold() == "ros"
        if is_ros:
            kwargs["explicit_endpoint"] = self._endpoint
        resolution = await self._delegate.resolve(contract, region_id, credential, **kwargs)
        if is_ros:
            if resolution.wire_endpoint != self._endpoint:
                raise ValueError("ROS routing did not select the requested endpoint")
            self._requests.append({"product": "ROS", "region_id": region_id, "endpoint": resolution.wire_endpoint})
        return resolution
