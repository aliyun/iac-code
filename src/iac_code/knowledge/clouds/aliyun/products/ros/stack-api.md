# ROS SDK 接入点与地域

[资源地域与 ROS 部署地](https://help.aliyun.com/zh/ros/product-overview/regions-and-ros-regions)分开选择。资源栈建在新加坡时，请求传 `RegionId=ap-southeast-1`。不要把地域 ID 拼进 ROS 域名。SDK 默认解析符合部署地和网络要求时可直接使用。

需显式设置 Endpoint 时按 [ROS 接入地址](https://help.aliyun.com/zh/ros/developer-reference/integration-overview)核对。中国部署地的公网地址是 `ros.aliyuncs.com`，专有网络（VPC）地址是 `ros.vpc-proxy.aliyuncs.com`。即使资源在新加坡也适用。

仅当 ROS 部署地为新加坡时，公网用 `ros-intl.aliyuncs.com`，VPC 用 `ros-intl.vpc-proxy.aliyuncs.com`。只知道资源地域时先说明部署地假设。
