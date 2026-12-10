# 配置 NLB 监听、TLS 与客户端地址

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时创建与依赖

- `ALIYUN::NLB::Listener` 把实例的协议与端口关联到服务器组；单组转发必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 与 `ServerGroupId`，完整必填集合以目标官方 schema 为准。
- `LoadBalancerId` 与 `ServerGroupId` 可引用同栈资源（用 `Fn::GetAtt` 取对应 ID），也可传入已有实例或服务器组 ID；引用目标必须真实存在，且协议、VPC 和端口计划一致。不要使用 ALB 的 `DefaultActions` 或 `ForwardGroupConfig` 结构。
- 监听输出常用 `ListenerId` 与 `ListenerPort`，`Ref` 监听资源返回其 ID。排查转发问题时先核对监听 ID、实例 ID、服务器组 ID 与后端健康状态，再查看协议与地址策略。

## 端口与协议

- 普通单端口 `ListenerPort` 为 1–65535。全端口监听在 NLB API 与回读的 ROS schema 中允许 `ListenerPort: 0`，并配置 `StartPort` 与 `EndPort`；公开 ROS 属性表从 1 开始，使用全端口前先核对目标部署环境。
- `ListenerProtocol` 取 `TCP`、`UDP` 或 `TCPSSL`；与服务器组协议的配对规则见 [配置 NLB 服务器组与健康检查](knowledge://clouds/aliyun/products/slb/nlb-server-group-and-health-check.md)。

## TLS 终止与客户端地址

- `TCPSSL` 在监听侧终止 TLS，后端为明文 TCP 时选 `Protocol: TCP` 的服务器组，并将该组 `PreserveClientIpEnabled` 设为 `false`（[获取客户端 IP 地址](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)）。不要因监听为 TCPSSL 就把服务器组协议写成 TCPSSL。
- 证书用 `CertificateIds` 字符串列表提供一个服务器证书，列表项可引用外部证书 ID 参数；不要套用 ALB 的 `Certificates` 对象列表。
- 需要向后端传递源地址时可开启 `ProxyProtocolEnabled`，但后端必须支持 Proxy Protocol，否则协议头会被当作业务数据解析失败；不支持时不要开启。`Enable` 与 `ProxyProtocolEnabled` 为布尔属性。

## 超时与多服务器组

- `IdleTimeout` 的记录来源不同：公开 ROS 属性表为 1–60 秒，ROS `GetResourceType` 回读为 1–900 秒，NLB API 对 TCP/TCPSSL 为 10–900 秒、UDP 为 10–90 秒。分别标注来源，不要把任一范围当作通用部署保证；需覆盖三处记录时可先取交集 10–60 秒，再按目标 schema 核验。
- 长连接、文件传输或空闲等待较长的业务应显式设置 `IdleTimeout`，避免依赖隐含默认值导致连接被提前回收；过大会拖慢异常连接回收，过小会误断正常连接。
- 单 `ServerGroupId` 是常用单目标写法；较新运行时支持 `ServerGroupTuples` 多服务器组，各项包含 `ServerGroupId` 与 `Weight`。是否可用以目标版本 schema 为准，不能据此断言 NLB 不支持多组。多组转发适合蓝绿发布、灰度或异构后端；权重改变流量比例，但健康检查失败仍会摘除后端。

## 易错边界

- 监听依赖 LoadBalancer 与 ServerGroup：同栈创建时引用本模板已声明资源，复用时通过参数传入已有实例或服务器组 ID。
- `ServerGroupId` 与 `ServerGroupTuples` 是两种转发写法，按目标 schema 选择，不要同时写出互相冲突的单组与多组结构。
- 不要把 ALB 的 `Certificates`、`DefaultActions` 或 `ForwardGroupConfig` 结构复制到 NLB。

官方参考：[ROS NLB Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener) · [中文版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener) · [NLB CreateListener API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createlistener) · [获取客户端 IP 地址](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
