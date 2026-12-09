# 核对 NLB 字段范围与 schema

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

写入数值型字段前、模板校验报取值非法时，或公开文档与实际部署环境表现不一致时，用本页确定以哪个来源为准。

## 查询顺序与工具选择

1. 公开 ROS 资源文档：确认字段是否存在、语义和默认值。
2. ROS `GetResourceType` 回读目标环境的 schema：确认必填性与数值范围，同一字段的范围可能与公开属性表不同。
3. NLB API 文档：确认与协议相关的能力差异，例如监听与服务器组的协议组合。

元数据工具返回“临时不可用”时，短暂等待后重试同一调用一次；仍失败则按临时失败处理，改用公开文档取值并标明未完成 schema 回读，不要据此判定该 API 不受支持，也不要推断缺失的约束。

## 数值范围差异

| 属性 | 公开 ROS 属性表 | ROS `GetResourceType` 回读（2026-12-06 核实） | NLB API |
| --- | --- | --- | --- |
| `Listener.IdleTimeout` | 1–60 秒 | 1–900 秒 | TCP/TCPSSL 为 10–900 秒，UDP 为 10–90 秒 |
| `ServerGroup.HealthCheckConfig.HealthCheckInterval` | 5–50 秒，默认 10 秒 | 1–50 秒 | TCP/HTTP 检查为 1–50 秒 |

表中每个范围只对应其标注的来源，不能把任一范围当作通用部署保证。按目标 ROS 环境与所用协议取值；需要同时满足三处文档时，连接空闲超时用 10–60 秒，TCP/HTTP 健康检查间隔用 5–50 秒。

对应资源定义：[ROS NLB Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener) · [ROS NLB ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)。

## 其他来源差异

- 全端口监听：NLB API 与回读的 ROS schema 允许 `ListenerPort: 0` 并配置 `StartPort`、`EndPort`；公开 ROS 属性表的 `ListenerPort` 范围从 1 开始。使用全端口前先核对目标部署环境。
- 服务器组协议：NLB API 文档列出 TCP、UDP 监听可选的 `TCP_UDP` 组，回读的 ROS 服务器组 `Protocol` 枚举为 `TCP`、`UDP`、`TCPSSL`。使用 API 扩展能力前先核对目标 ROS schema。

## 证据不足时

查官方定义而不是推断：[ROS NLB 实例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer) · [ROS NLB 服务器组](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup) · [ROS NLB 监听](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener) · [CreateListener](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createlistener) · [CreateServerGroup](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createservergroup)

字段语义与配置决策见 [配置 NLB 监听与后端](knowledge://clouds/aliyun/products/slb/nlb-listener-and-backend.md)。
