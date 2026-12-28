# ROS 资源栈 API 调用

## SDK 接入点与地域

[资源地域与 ROS 部署地](https://help.aliyun.com/zh/ros/product-overview/regions-and-ros-regions)分开选择。资源栈建在新加坡时，请求传 `RegionId=ap-southeast-1`。不要把地域 ID 拼进 ROS 域名。SDK 默认解析符合部署地和网络要求时可直接使用。

需显式设置 Endpoint 时按 [ROS 接入地址](https://help.aliyun.com/zh/ros/developer-reference/integration-overview)核对。中国部署地的公网地址是 `ros.aliyuncs.com`，专有网络（VPC）地址是 `ros.vpc-proxy.aliyuncs.com`。即使资源在新加坡也适用。

仅当 ROS 部署地为新加坡时，公网用 `ros-intl.aliyuncs.com`，VPC 用 `ros-intl.vpc-proxy.aliyuncs.com`。只知道资源地域时先说明部署地假设。

## 请求重试与并发变更

`CreateStack`、`UpdateStack` 的 [ClientToken](https://help.aliyun.com/zh/ros/developer-reference/ensure-idempotence) 用于请求幂等。同一次请求超时重试时，保持业务参数不变并复用原令牌。新的变更使用新的唯一令牌。

`ClientToken` 不能替代并发锁。不同构建即使各有令牌，仍可能同时操作同一资源栈。所有发布入口按账号、地域和栈标识共用一把锁或同一串行队列，等资源栈操作进入终态再放行下一次变更。请求返回或等待超时不能证明操作已结束。

## 查询资源栈与读取输出

保存 CreateStack 返回的 `StackId`。用 `aliyun ros GetStack --RegionId "$region" --StackId "$stack_id"` 轮询，不能传 `--StackName`。只有栈名时，先用 ListStacks 在目标地域查全分页，按名称精确匹配。没有匹配或重名时停止并确认，不能取第一条。

检查响应顶层 `Status`。仅在本次操作成功（如新建栈达到 `CREATE_COMPLETE`）后读取顶层 `Outputs`，例如用 `jq '.Outputs'` 解析 JSON。不要用 `--query` 或嵌套的 `Stack.Outputs`。失败、回滚完成或等待超时都不能标记发布成功。

参考 [GetStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getstack) 和 [ListStacks](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-liststacks)。
